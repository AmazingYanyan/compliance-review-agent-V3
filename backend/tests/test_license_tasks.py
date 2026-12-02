"""Regression coverage for the uploaded license, OCR worker and reviewed records."""

import json
from pathlib import Path
from uuid import UUID, uuid4

import httpx
import pytest
from pydantic import SecretStr
from sqlalchemy import select, text

from app.core.config import settings
from app.db.license_models import LicenseReviewEvent, LicenseTask
from app.db.session import AsyncSessionLocal
from app.services import license_jobs, license_ocr

PNG = Path(__file__).resolve().parents[2] / "frontend/public/samples/license-scan.png"
PATH = "/api/v1/license-tasks"
QUERY = {"subject": "借款人", "business": "一般授信-简单"}


async def authenticate(client, prefix):
    details = {"email": f"{prefix}@example.com", "password": "Demo@12345"}
    assert (await client.post("/api/v1/auth/register", json={**details, "displayName": prefix})).status_code == 201
    response = await client.post("/api/v1/auth/login", json=details)
    return {"Authorization": f"Bearer {response.json()['data']['accessToken']}"}


@pytest.mark.parametrize("legacy", [False, True])
async def test_retry_recovers_failed_or_unclaimed_queue_attempt(client, legacy):
    owner = await authenticate(client, "queue-owner")
    other = await authenticate(client, "queue-other")
    task_id = uuid4()
    url = f"{PATH}/{task_id}"
    response = await client.put(
        url, params=QUERY, headers={**owner, "Content-Type": "image/png"}, content=PNG.read_bytes()
    )
    assert response.status_code == 200
    assert (await client.post(f"{url}/retry", headers=owner)).status_code == 409

    async with AsyncSessionLocal.begin() as session:
        job_id = await session.scalar(select(LicenseTask.queue_job_id).where(LicenseTask.id == task_id))
        assert job_id is not None
        if legacy:
            await session.execute(text("UPDATE license_tasks SET queue_job_id = NULL WHERE id = :id"), {"id": task_id})
        await session.execute(text("UPDATE procrastinate_jobs SET status = 'failed' WHERE id = :id"), {"id": job_id})

    assert (await client.post(f"{url}/retry", headers=other)).status_code == 404
    failed = (await client.get(url, headers=owner)).json()["data"]
    assert failed["status"] == "failed" and failed["error"]
    listed = (await client.get(PATH, headers=owner)).json()["data"]
    assert listed[0]["status"] == "failed"
    retried = (await client.post(f"{url}/retry", headers=owner)).json()["data"]
    assert retried["status"] == "queued" and retried["error"] is None
    assert (await client.post(f"{url}/retry", headers=owner)).status_code == 409

    async with AsyncSessionLocal.begin() as session:
        task = await session.get(LicenseTask, task_id)
        assert task.attempt == 2 and task.queue_job_id != job_id
        await session.execute(text(
            "UPDATE license_tasks SET queued_at = NOW() - interval '301 seconds' WHERE id = :id"
        ), {"id": task_id})
    assert (await client.get(PATH, headers=owner)).json()["data"][0]["status"] == "failed"
    assert (await client.post(f"{url}/retry", headers=owner)).json()["data"]["status"] == "queued"


def result_jsonl():
    text_blocks = [
        "名称 远河示例有限责任公司",
        "统一社会信用代码：91110108MA01A1B2C3",
        "类 型 有限责任公司",
        "负 责 人 张某",
        "住 所 北京市示例区 10 号\n经营范围 技术服务",
        "成立日期 2020年01月02日",
    ]
    return json.dumps({"result": {"layoutParsingResults": [{
        "prunedResult": {"parsing_res_list": [
            {"block_label": "text", "block_content": line} for line in text_blocks
        ]}
    }]}}, ensure_ascii=False)


async def test_license_review_round_trip(client, monkeypatch):
    owner = await authenticate(client, "owner")
    other = await authenticate(client, "other")
    uid = uuid4()
    url = f"{PATH}/{uid}"
    source = PNG.read_bytes()
    png_headers = {**owner, "Content-Type": "image/png"}
    assert (await client.put(url, params=QUERY, headers=png_headers, content=b"invalid")).status_code == 422
    uploaded = await client.put(url, params=QUERY, headers=png_headers, content=source)
    assert uploaded.status_code == 200, uploaded.text
    assert uploaded.json()["data"]["status"] == "queued"
    assert (await client.put(url, params=QUERY, headers=png_headers, content=source)).status_code == 200
    assert (await client.put(url, params=QUERY, headers={**other, "Content-Type": "image/png"}, content=source)).status_code == 404
    assert (await client.get(url + "/image", headers=other)).status_code == 404
    cached = await client.get(url + "/image", headers=owner)
    assert cached.content == source and cached.headers["cache-control"] == "private, no-store"
    async with AsyncSessionLocal() as session:
        jobs = await session.scalar(text("SELECT COUNT(*) FROM procrastinate_jobs WHERE task_name = 'recognize_business_license'"))
        assert jobs == 1

    provider_requests = []
    def provider(request):
        provider_requests.append(request)
        if request.method == "POST":
            assert request.headers["authorization"] == "Bearer test-token"
            assert b'model' in request.content and b'license.png' in request.content
            return httpx.Response(200, json={"data": {"jobId": "test-job"}})
        if request.url.path.endswith("test-job"):
            return httpx.Response(200, json={"data": {"state": "done", "resultUrl": {"jsonUrl": "https://result.example/test.jsonl"}}})
        assert "authorization" not in request.headers
        return httpx.Response(200, text=result_jsonl())

    monkeypatch.setattr(settings, "paddle_ocr_token", SecretStr(""))
    await license_jobs.run_license_job(str(uid), 1)
    failed = (await client.get(url, headers=owner)).json()["data"]
    assert failed["status"] == "failed"
    assert (await client.post(url + "/retry", headers=other)).status_code == 404
    assert (await client.post(url + "/retry", headers=owner)).json()["data"]["status"] == "queued"

    monkeypatch.setattr(settings, "paddle_ocr_token", SecretStr("test-token"))
    original_client = httpx.AsyncClient
    monkeypatch.setattr(license_jobs.httpx, "AsyncClient", lambda **kw: original_client(
        transport=httpx.MockTransport(provider), **kw
    ))
    await license_jobs.run_license_job(str(uid), 1)  # stale attempt cannot contact OCR
    assert not provider_requests
    await license_jobs.run_license_job(str(uid), 2)
    await license_jobs.run_license_job(str(uid), 2)
    assert len(provider_requests) == 3
    task = (await client.get(url, headers=owner)).json()["data"]
    assert task["status"] == "ready"
    assert task["ocrValues"]["establishedOn"] == "2020-01-02"
    assert task["ocrValues"]["address"] == "北京市示例区 10 号"
    assert all(task["ocrValues"].values())

    pending = await client.post(url + "/complete", headers=owner, json={"revision": 0})
    assert pending.status_code == 422
    unsigned = await client.put(url + "/fields/creditCode", headers=owner, json={
        "revision": 0, "action": "reject", "value": "invalid",
    })
    assert unsigned.status_code == 422
    invalid = await client.put(url + "/fields/creditCode", headers=owner, json={
        "revision": 0, "action": "reject", "value": "invalid", "reason": "误识别",
    })
    assert invalid.status_code == 422

    revision = 0
    for action, count in (("accept", 1), ("undo", 0), ("reject", 1), ("undo", 0)):
        result = await client.put(url + "/fields/companyName", headers=owner, json={
            "revision": revision, "action": action,
        })
        assert result.status_code == 200, result.text
        revision += 1
        saved = (await client.get(url, headers=owner)).json()["data"]
        assert saved["revision"] == revision and saved["reviewedCount"] == count
        assert saved["ocrValues"]["companyName"] == task["ocrValues"]["companyName"]
        assert saved["companyName"] == task["companyName"]
        if action == "undo":
            assert "companyName" not in saved["decisions"]
        elif action == "reject":
            assert saved["decisions"]["companyName"] == {"action": "reject", "value": None, "reason": None}

    for field in license_ocr.FIELDS:
        action = {"action": "accept"}
        if field == "representative":
            correction = {"action": "reject", "value": "李某", "reason": "识别值与原件不一致"}
            premature = await client.put(f"{url}/fields/{field}", headers=owner, json={"revision": revision, **correction})
            assert premature.status_code == 422
            assert "请先拒绝" in premature.json()["msg"]
            rejected = await client.put(f"{url}/fields/{field}", headers=owner, json={"revision": revision, "action": "reject"})
            assert rejected.status_code == 200, rejected.text
            revision += 1
            action = {"action": "reject", "value": "李某", "reason": "识别值与原件不一致"}
        if field == "address":
            action = {"action": "reject"}
        result = await client.put(f"{url}/fields/{field}", headers=owner, json={"revision": revision, **action})
        assert result.status_code == 200, result.text
        revision += 1
    assert (await client.put(url + "/fields/creditCode", headers=owner, json={
        "revision": 0, "action": "accept",
    })).status_code == 409

    completed = await client.post(url + "/complete", headers=owner, json={"revision": revision})
    assert completed.status_code == 200, completed.text
    assert (await client.post(url + "/complete", headers=owner, json={"revision": revision})).status_code == 200
    assert completed.json()["data"]["reviewedCount"] == 6
    assert completed.json()["data"]["status"] == "completed"
    assert (await client.put(url + "/fields/companyName", headers=owner, json={
        "revision": revision + 1, "action": "undo",
    })).status_code == 409
    assert (await client.get(PATH, headers=other)).json()["data"] == []
    assert (await client.get(PATH, headers=owner)).json()["data"][0]["status"] == "completed"
    async with AsyncSessionLocal() as session:
        record = await session.get(LicenseTask, UUID(str(uid)))
        await session.refresh(record, ["ocr_raw"])
        assert record.ocr_raw == result_jsonl()
        assert record.representative == "李某"
        assert record.address is None
        assert record.established_on.isoformat() == "2020-01-02"
        history = (await session.scalars(select(LicenseReviewEvent).order_by(LicenseReviewEvent.revision))).all()
        assert len(history) == 12 and history[-1].field == "complete"
        assert history[1].decision["previous"]["action"] == "accept"
        assert history[3].decision["previous"]["action"] == "reject"


def test_unknown_or_conflicting_fields_remain_empty():
    values = license_ocr.extract_values({
        "markdown": {"text": "名称：甲企业\n名称：乙企业\n成立日期：2021年02月30日"}
    })
    assert values["companyName"] is None
    assert values["establishedOn"] is None
