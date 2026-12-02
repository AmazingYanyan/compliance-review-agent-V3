"""PaddleOCR image jobs and deterministic extraction of business license fields."""

import asyncio
from datetime import date
from html import unescape
import json
import logging
import re
import unicodedata
from urllib.parse import quote

import httpx

from app.core.config import settings

FIELDS = {
    "companyName": ("企业名称", "名称"),
    "creditCode": ("统一社会信用代码",),
    "entityType": ("主体类型", "类型"),
    "representative": ("法定代表人", "负责人", "经营者", "执行事务合伙人"),
    "address": ("主要经营场所", "经营场所", "住所"),
    "establishedOn": ("成立日期",),
}
_FIELD_KEYS = {label: key for key, labels in FIELDS.items() for label in labels}
_OTHER_LABELS = ("经营范围", "登记机关", "注册资本", "营业期限", "发照日期", "营业执照")
_LABEL = re.compile(
    "|".join("[ \\t]*".join(label) for label in sorted((*_FIELD_KEYS, *_OTHER_LABELS), key=len, reverse=True))
)
_CREDIT_CODE = re.compile(r"[0-9A-HJ-NP-RTUW-Y]{18}")
# HTTPX's INFO records include signed result URLs. Keep those out of worker logs.
logging.getLogger("httpx").setLevel(logging.WARNING)


class OcrError(Exception):
    """A user-safe OCR failure."""


def normalize_value(field: str, value: str) -> str | None:
    value = value.strip()
    if not value or len(value) > 500:
        return None
    if field == "creditCode":
        code = re.sub(r"\s+", "", unicodedata.normalize("NFKC", value)).upper()
        return code if _CREDIT_CODE.fullmatch(code) else None
    if field == "establishedOn":
        normalized = unicodedata.normalize("NFKC", value).replace(" ", "")
        match = re.fullmatch(r"(\d{4})[年./-](\d{1,2})[月./-](\d{1,2})日?", normalized)
        if not match:
            return None
        try:
            return date(*map(int, match.groups())).isoformat()
        except ValueError:
            return None
    return value


def _page_blocks(page: dict) -> list[str]:
    blocks = page.get("prunedResult", {}).get("parsing_res_list", [])
    texts = [
        block["block_content"]
        for block in blocks
        if block.get("block_label") in {"text", "table", "paragraph"}
        and isinstance(block.get("block_content"), str)
    ]
    if texts:
        return texts
    return [page.get("markdown", {}).get("text", "")]


def extract_values(page: dict) -> dict[str, str | None]:
    values: dict[str, set[str]] = {key: set() for key in FIELDS}
    for block in _page_blocks(page):
        clean = unescape(re.sub(r"<[^>]*>", " ", block))
        matches = list(_LABEL.finditer(clean))
        for i, match in enumerate(matches):
            field = _FIELD_KEYS.get(re.sub(r"\s+", "", match[0]))
            if field is None:
                continue
            end = matches[i + 1].start() if i + 1 < len(matches) else len(clean)
            segment = re.sub(r"\s+", " ", clean[match.end():end]).strip(" :：*#|\t")
            normalized = normalize_value(field, segment)
            if normalized:
                values[field].add(normalized)
    return {key: next(iter(items)) if len(items) == 1 else None for key, items in values.items()}


def parse_result(raw: str) -> dict:
    pages = []
    for line in raw.splitlines():
        if line.strip():
            pages.extend(json.loads(line)["result"]["layoutParsingResults"])
    if len(pages) != 1:
        raise OcrError("识别结果未返回一页，请确认上传的是单张营业执照。")
    return pages[0]


async def submit_png(client: httpx.AsyncClient, source: bytes, *, auto_orientation: bool) -> str:
    response = await client.post(
        settings.paddle_ocr_url,
        headers={"Authorization": f"Bearer {settings.paddle_ocr_token.get_secret_value()}"},
        data={
            "model": "PaddleOCR-VL-1.6",
            "optionalPayload": json.dumps({"useDocOrientationClassify": auto_orientation, "visualize": False}),
        },
        files={"file": ("license.png", source, "image/png")},
    )
    response.raise_for_status()
    job_id = response.json()["data"]["jobId"]
    if not isinstance(job_id, str) or not job_id:
        raise OcrError("OCR 服务未返回任务编号。")
    return job_id


async def wait_for_result(client: httpx.AsyncClient, job_id: str, *, timeout_seconds: int) -> str:
    headers = {"Authorization": f"Bearer {settings.paddle_ocr_token.get_secret_value()}"}
    async with asyncio.timeout(timeout_seconds):
        while True:
            response = await client.get(f"{settings.paddle_ocr_url.rstrip('/')}/{quote(job_id, safe='')}", headers=headers)
            response.raise_for_status()
            result = response.json()["data"]
            match result["state"]:
                case "done":
                    # The result URL is signed. Never forward the provider token to that host.
                    url = httpx.URL(result["resultUrl"]["jsonUrl"])
                    if url.scheme != "https" or not url.host:
                        raise OcrError("OCR 服务返回了无效的结果地址。")
                    async with client.stream("GET", url) as download:
                        if download.status_code in (401, 403, 404, 410):
                            raise OcrError("OCR 结果地址已失效，可以重新识别。")
                        download.raise_for_status()
                        payload = bytearray()
                        async for chunk in download.aiter_bytes():
                            payload.extend(chunk)
                            if len(payload) > 25 * 1024 * 1024:
                                raise OcrError("OCR 返回结果过大，请换一张清晰的营业执照图片。")
                    return payload.decode("utf-8")
                case "failed":
                    raise OcrError("OCR 服务未能识别这张图片，可以重试。")
                case "pending" | "running":
                    await asyncio.sleep(2)
                case _:
                    raise OcrError("OCR 服务返回了未知状态，可以重试。")
