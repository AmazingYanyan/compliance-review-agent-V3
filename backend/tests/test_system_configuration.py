"""Configuration permissions, concurrent updates and business consumers."""

import asyncio
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from pydantic import SecretStr
from sqlalchemy import select, update

from app.core.config import settings
from app.db.license_models import LicenseTask
from app.db.models import SystemConfiguration, User
from app.db.session import AsyncSessionLocal
from app.services import license_jobs
from tests.test_license_tasks import PATH, PNG, QUERY, authenticate, result_jsonl

CONFIG = "/api/v1/system-configuration"


async def configuration_admin(client):
    headers = await authenticate(client, "config-admin")
    async with AsyncSessionLocal.begin() as session:
        await session.execute(update(User).where(User.email == "config-admin@example.com").values(is_config_admin=True))
    return headers


def fields(response):
    return {
        field["key"]: field
        for section in response.json()["data"]["sections"]
        for field in section["fields"]
    }


async def test_permissions_validation_and_optimistic_concurrency(client):
    assert (await client.get(CONFIG)).status_code == 401
    user = await authenticate(client, "regular-user")
    assert (await client.get(CONFIG, headers=user)).status_code == 403
    assert (await client.patch(CONFIG, headers=user, json={
        "revision": 0, "changes": {"registrationEnabled": False},
    })).status_code == 403

    admin = await configuration_admin(client)
    assert (await client.get("/api/v1/user/info", headers=admin)).json()["data"]["canManageSystemConfiguration"]
    initial = await client.get(CONFIG, headers=admin)
    assert initial.json()["data"]["revision"] == 0
    assert fields(initial)["registrationEnabled"]["overridden"] is False
    assert "secret" not in initial.text.lower() and "token" not in initial.text.lower()

    for invalid in (
        {"subjects": ["旧格式"]},
        {"reviewChecklist": {"businesses": [{"name": " ", "children": []}]}},
        {"reviewChecklist": {"businesses": [
            {"name": "重复", "children": []}, {"name": " 重复 ", "children": []},
        ]}},
        {"reviewChecklist": {"businesses": [{"name": "不完整"}]}},
        {"maxUploadMb": 11}, {"maxUploadMb": True}, {"ocrTimeoutSeconds": "5"},
        {"paddleOcrUrl": "https://example.invalid"}, {"registrationEnabled": 0},
    ):
        response = await client.patch(CONFIG, headers=admin, json={
            "revision": 0, "changes": {"registrationEnabled": False, **invalid},
        })
        assert response.status_code == 422, response.text

    first, second = await asyncio.gather(*(
        client.patch(CONFIG, headers=admin, json={"revision": 0, "changes": change})
        for change in ({"registrationEnabled": False}, {"maxUploadMb": 2})
    ))
    assert sorted([first.status_code, second.status_code]) == [200, 409]
    saved = await client.get(CONFIG, headers=admin)
    assert saved.json()["data"]["revision"] == 1
    assert [k for k, v in fields(saved).items() if v["overridden"]] == [
        "registrationEnabled" if first.status_code == 200 else "maxUploadMb",
    ]
    async with AsyncSessionLocal.begin() as session:
        await session.execute(update(User).where(User.email == "config-admin@example.com").values(is_config_admin=False))
    assert (await client.get(CONFIG, headers=admin)).status_code == 403


async def test_registration_and_option_changes_apply_without_restart(client):
    admin = await configuration_admin(client)
    headers = {**admin, "Content-Type": "image/png"}
    source = PNG.read_bytes()
    previous = f"{PATH}/{uuid4()}"
    assert (await client.put(previous, headers=headers, params=QUERY, content=source)).status_code == 200

    long_description = "以登记金额为准，核对币种。\n" * 100
    changed = await client.patch(CONFIG, headers=admin, json={
        "revision": 0, "changes": {
            "registrationEnabled": False, "reviewChecklist": {"businesses": [
                {"name": "经营授信", "children": [
                    {"name": "  联合借款人  ", "children": [
                        {"name": "营业执照", "children": [{"name": "注册资本", "description": long_description}]},
                    ]},
                    {"name": "担保人", "children": [{"name": "公司章程", "children": []}]},
                ]},
            ]},
            "maxUploadMb": 1, "requireRejectionReason": True,
        },
    })
    assert changed.status_code == 200, changed.text
    assert changed.json()["data"]["updatedBy"] == "config-admin"
    assert (await client.get("/api/v1/auth/config")).json()["data"] == {"registrationEnabled": False}
    assert (await client.post("/api/v1/auth/register", json={
        "displayName": "new user", "email": "registered-later@example.com", "password": "Demo@12345",
    })).status_code == 403
    assert (await client.get(PATH + "/creation-options", headers=admin)).json()["data"] == {
        "subjects": ["联合借款人"], "businesses": ["经营授信"],
        "subjectsByBusiness": {"经营授信": ["联合借款人"]}, "maxUploadMb": 1,
    }

    task = f"{PATH}/{uuid4()}"
    updated_query = {"subject": "联合借款人", "business": "经营授信"}
    assert (await client.put(task, params=QUERY, content=source, headers=headers)).status_code == 422
    assert (await client.put(task, params={"business": "经营授信", "subject": "担保人"},
                             content=source, headers=headers)).status_code == 422
    persisted = fields(await client.get(CONFIG, headers=admin))["reviewChecklist"]["value"]
    leaf = persisted["businesses"][0]["children"][0]["children"][0]["children"][0]
    assert leaf == {"name": "注册资本", "description": long_description.strip()}
    assert (await client.put(task, params=updated_query, content=b"a" * (1024 * 1024 + 1), headers=headers)).status_code == 413
    created = await client.put(task, params=updated_query, content=source, headers=headers)
    assert created.json()["data"]["requireRejectionReason"] is True
    replay = await client.put(previous, headers=headers, params=QUERY, content=source)
    assert replay.status_code == 200 and replay.json()["data"]["subject"] == QUERY["subject"]
    assert replay.json()["data"]["requireRejectionReason"] is True

    async with AsyncSessionLocal.begin() as session:
        await session.execute(update(LicenseTask).values(status="ready"))
    decision = {"revision": 0, "action": "reject"}
    assert (await client.put(previous + "/fields/companyName", json=decision, headers=admin)).status_code == 422
    assert (await client.put(task + "/fields/companyName", json=decision, headers=admin)).status_code == 422

    reverted = await client.patch(CONFIG, headers=admin, json={
        "revision": 1, "changes": {"registrationEnabled": None, "requireRejectionReason": False},
    })
    assert fields(reverted)["registrationEnabled"]["overridden"] is False
    assert (await client.get("/api/v1/auth/config")).json()["data"] == {"registrationEnabled": settings.registration_enabled}
    assert (await client.get(task, headers=admin)).json()["data"]["requireRejectionReason"] is False
    field = task + "/fields/companyName"
    assert (await client.put(field, json={**decision, "value": "人工更正"}, headers=admin)).status_code == 422
    saved = await client.put(field, json=decision, headers=admin)
    assert saved.json()["data"]["decisions"]["companyName"] == {"action": "reject", "value": None, "reason": None}
    assert (await client.put(previous + "/fields/companyName", json=decision, headers=admin)).status_code == 200


async def test_ocr_worker_uses_new_settings_and_active_attempt_keeps_timeout(client, monkeypatch):
    admin = await configuration_admin(client)
    uid = uuid4()
    task = f"{PATH}/{uid}"
    response = await client.put(task, headers={**admin, "Content-Type": "image/png"}, params=QUERY, content=PNG.read_bytes())
    assert response.status_code == 200
    response = await client.patch(CONFIG, headers=admin, json={
        "revision": 0, "changes": {"ocrTimeoutSeconds": 29, "ocrAutoOrientation": False},
    })
    assert response.status_code == 200
    monkeypatch.setattr(settings, "paddle_ocr_token", SecretStr("test-token"))

    async def submit(_client, _source, *, auto_orientation):
        assert auto_orientation is False
        return "configured-job"

    async def poll(_client, job_id, *, timeout_seconds):
        assert job_id == "configured-job"
        if timeout_seconds == 100:
            return result_jsonl()
        assert timeout_seconds == 29
        result = await client.patch(CONFIG, headers=admin, json={
            "revision": 1, "changes": {"ocrTimeoutSeconds": 100},
        })
        assert result.status_code == 200
        detail = (await client.get(task, headers=admin)).json()["data"]
        async with AsyncSessionLocal() as session:
            started = await session.scalar(select(LicenseTask.started_at).where(LicenseTask.id == uid))
        assert (datetime.fromisoformat(detail["retryAt"]) - started).total_seconds() == 89
        async with AsyncSessionLocal.begin() as session:
            await session.execute(update(LicenseTask).where(LicenseTask.id == uid).values(
                started_at=datetime.now(UTC) - timedelta(seconds=95)
            ))
        retry = await client.post(task + "/retry", headers=admin)
        assert retry.json()["data"]["status"] == "queued"
        return result_jsonl()

    monkeypatch.setattr(license_jobs, "submit_png", submit)
    monkeypatch.setattr(license_jobs, "wait_for_result", poll)
    await license_jobs.run_license_job(str(uid), 1)
    assert (await client.get(task, headers=admin)).json()["data"]["status"] == "queued"
    await license_jobs.run_license_job(str(uid), 2)
    assert (await client.get(task, headers=admin)).json()["data"]["status"] == "ready"
    async with AsyncSessionLocal() as session:
        timeout = await session.scalar(select(LicenseTask.ocr_timeout_seconds).where(LicenseTask.id == uid))
    assert timeout == 100


async def test_default_checklist_and_legacy_override_reset(client):
    admin = await configuration_admin(client)
    checklist = fields(await client.get(CONFIG, headers=admin))["reviewChecklist"]

    def by_name(nodes):
        return {node["name"]: node["children"] for node in nodes}

    businesses = by_name(checklist["value"]["businesses"])
    assert list(businesses) == ["一般授信-简单", "一般授信-复杂"]
    expected_license = [
        "企业名称", "成立日期", "注册资本", "类型", "法定代表人",
        "营业期限", "经营范围", "住所", "统一社会信用代码",
    ]
    for subjects in businesses.values():
        assert list(by_name(subjects)) == ["借款人", "担保人", "质押人"]
        for materials in by_name(subjects).values():
            assert [check["name"] for check in by_name(materials)["营业执照"]] == expected_license
    simple = by_name(businesses["一般授信-简单"])
    assert all(list(by_name(materials)) == ["营业执照"] for materials in simple.values())
    complex_subjects = {name: by_name(materials) for name, materials in by_name(businesses["一般授信-复杂"]).items()}
    for subject in ("借款人", "担保人"):
        charter = complex_subjects[subject]["公司章程"]
        assert [item["name"] for item in charter] == ["企业名称", "章程日期", "最高权力机构"]
        assert charter[-1]["description"] == "最高权力机构可能是股东会、股东大会、董事会。具体看章程中描述"
    assert complex_subjects["担保人"]["有权人签字授权"] == []
    assert [[item["name"] for item in materials["财务报表"]] for materials in complex_subjects.values()] == [
        ["利润表"], ["资产负债表"], ["资产负债表", "现金流量表"],
    ]

    async with AsyncSessionLocal.begin() as session:
        await session.execute(update(SystemConfiguration).values(
            overrides={"subjects": ["联合借款人"], "businesses": ["定制授信"]},
        ))
    legacy = fields(await client.get(CONFIG, headers=admin))["reviewChecklist"]
    assert legacy["overridden"] is True
    assert next(iter(by_name(legacy["value"]["businesses"]))) == "定制授信"
    options = (await client.get(PATH + "/creation-options", headers=admin)).json()["data"]
    assert options["subjectsByBusiness"] == {"定制授信": ["联合借款人"]}
    reset = await client.patch(CONFIG, headers=admin, json={
        "revision": 0, "changes": {"reviewChecklist": None},
    })
    assert fields(reset)["reviewChecklist"]["value"] == checklist["defaultValue"]
    assert fields(reset)["reviewChecklist"]["overridden"] is False
