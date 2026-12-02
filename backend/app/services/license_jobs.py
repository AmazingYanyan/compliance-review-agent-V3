"""Queue worker for one OCR attempt."""

from datetime import UTC, datetime
import json
import logging
from uuid import UUID

import httpx
from sqlalchemy import select, update
from sqlalchemy.orm import undefer

from app.core.config import settings
from app.db.license_models import LicenseTask
from app.db.session import AsyncSessionLocal
from app.services.license_ocr import OcrError, extract_values, parse_result, submit_png, wait_for_result
from app.services.system_configuration import OCR_ORIENTATION, OCR_TIMEOUT, load_configuration, value_for

logger = logging.getLogger(__name__)


async def run_license_job(task_id: str, attempt: int) -> None:
    identity = UUID(task_id)
    async with AsyncSessionLocal.begin() as session:
        task = await session.scalar(
            select(LicenseTask).options(undefer(LicenseTask.source_png))
            .where(LicenseTask.id == identity).with_for_update()
        )
        if not task or task.attempt != attempt or task.status != "queued":
            return
        config = (await load_configuration(session)).overrides
        timeout = value_for(config, OCR_TIMEOUT)
        auto_orientation = value_for(config, OCR_ORIENTATION)
        task.ocr_timeout_seconds = timeout
        task.status = "processing"
        task.started_at = datetime.now(UTC)
        source = task.source_png
        job_id = task.provider_job_id

    async def save_progress(**values):
        async with AsyncSessionLocal.begin() as session:
            await session.execute(
                update(LicenseTask)
                .where(
                    LicenseTask.id == identity,
                    LicenseTask.attempt == attempt,
                    LicenseTask.status == "processing",
                )
                .values(**values)
            )

    try:
        if not settings.paddle_ocr_token.get_secret_value():
            raise OcrError("OCR 服务尚未配置，配置后可重新识别。")
        async with httpx.AsyncClient(timeout=25) as client:
            if not job_id:
                job_id = await submit_png(client, source, auto_orientation=auto_orientation)
                await save_progress(provider_job_id=job_id)
            try:
                raw = await wait_for_result(client, job_id, timeout_seconds=timeout)
            except OcrError:
                # A terminal upstream status requires a fresh provider job on retry.
                await save_progress(provider_job_id=None)
                raise
        await save_progress(ocr_raw=raw)
        try:
            values = extract_values(parse_result(raw))
        except OcrError:
            await save_progress(provider_job_id=None)
            raise
        except (json.JSONDecodeError, KeyError, TypeError, AttributeError) as exc:
            await save_progress(provider_job_id=None)
            raise OcrError("OCR 返回的字段数据无法解析，可以重新识别。") from exc
        await save_progress(status="ready", ocr_values=values, error_message=None)
    except OcrError as exc:
        await save_progress(status="failed", error_message=str(exc))
    except TimeoutError:
        await save_progress(status="failed", error_message="识别等待超时，重试会继续查询已有识别任务。")
    except httpx.HTTPStatusError as exc:
        message = {
            401: "OCR 服务鉴权失败，请检查服务配置后重试。",
            403: "OCR 服务拒绝了本次请求，请检查服务权限后重试。",
            429: "OCR 服务繁忙或额度不足，请稍后重试。",
        }.get(exc.response.status_code, "OCR 服务暂不可用，请稍后重试。")
        await save_progress(status="failed", error_message=message)
    except Exception as exc:
        logger.warning("License OCR failed: %s (%s)", identity, type(exc).__name__)
        await save_progress(status="failed", error_message="未能读取 OCR 结果，可以重试。")
