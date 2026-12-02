"""Endpoints for single-image business license tasks."""

from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
import struct
from typing import Literal
from uuid import UUID
import zlib

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import Response
import psycopg
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.responses import AppError, success
from app.db.license_models import LicenseReviewEvent, LicenseTask
from app.db.models import User
from app.db.session import get_db
from app.queue.app import recognize_business_license
from app.services.license_ocr import FIELDS, normalize_value
from app.services.review_checklist import checklist_from, license_subjects_by_business
from app.services.system_configuration import (
    MAX_UPLOAD_MB, MIB, REJECTION_REASON, UPLOAD_LIMIT,
    load_configuration, value_for,
)

router = APIRouter(prefix="/license-tasks", tags=["营业执照核对"])
QUEUE_WAIT_SECONDS = 300
OCR_GRACE_SECONDS = 60
OCR_TASK_NAME = recognize_business_license.name


class ReviewDecision(BaseModel):
    revision: int = Field(ge=0)
    action: Literal["accept", "reject", "undo"]
    value: str | None = Field(default=None, max_length=500)
    reason: str | None = Field(default=None, max_length=500)


class ReviewCompletion(BaseModel):
    revision: int = Field(ge=0)


def is_single_png(data: bytes) -> bool:
    if len(data) < 45 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[8:16] != b"\0\0\0\rIHDR":
        return False
    width, height = struct.unpack_from(">II", data, 16)
    if not width or not height or width * height > 40_000_000:
        return False
    position = 8
    saw_data = False
    view = memoryview(data)
    while position + 12 <= len(data):
        size, chunk_type = struct.unpack_from(">I4s", data, position)
        end = position + 8 + size
        if end + 4 > len(data) or chunk_type == b"acTL":
            return False
        expected_crc, = struct.unpack_from(">I", data, end)
        if zlib.crc32(view[position + 4:end]) != expected_crc:
            return False
        if chunk_type == b"IDAT":
            saw_data = True
        if chunk_type == b"IEND":
            return saw_data and size == 0 and end + 4 == len(data)
        position = end + 4
    return False


def summary(task: LicenseTask) -> dict:
    company = task.decisions.get("companyName")
    name = task.company_name or (company or {}).get("value") or task.ocr_values.get("companyName")
    return {
        "id": str(task.id),
        "companyName": name or "营业执照核对",
        "subject": task.subject,
        "business": task.business,
        "status": task.status,
        "createdAt": task.created_at.isoformat(),
        "reviewedCount": len(task.decisions),
    }


async def rejection_reason_required(session: AsyncSession) -> bool:
    return bool(value_for((await load_configuration(session)).overrides, REJECTION_REASON))


def detail(task: LicenseTask, require_rejection_reason: bool) -> dict:
    retry_at = None
    if task.status == "queued":
        retry_at = task.queued_at + timedelta(seconds=QUEUE_WAIT_SECONDS)
    elif task.status == "processing" and task.started_at:
        timeout = task.ocr_timeout_seconds or settings.paddle_ocr_timeout_seconds
        retry_at = task.started_at + timedelta(seconds=timeout + OCR_GRACE_SECONDS)
    return {
        **summary(task),
        "revision": task.revision,
        "requireRejectionReason": require_rejection_reason,
        "error": task.error_message,
        "retryAt": retry_at.isoformat() if retry_at else None,
        "ocrStartedAt": task.started_at.isoformat() if task.started_at else None,
        "ocrTimeoutSeconds": task.ocr_timeout_seconds,
        "ocrValues": task.ocr_values,
        "decisions": task.decisions,
        "completedAt": task.completed_at.isoformat() if task.completed_at else None,
    }


async def owned_task(
    session: AsyncSession, owner_id: int, task_id: UUID, *, lock: bool = False
) -> LicenseTask:
    query = select(LicenseTask).where(LicenseTask.owner_id == owner_id, LicenseTask.id == task_id)
    task = await session.scalar(query.with_for_update() if lock else query)
    if task is None:
        raise AppError(404, "任务不存在")
    return task


async def reconcile_ocr_failures(
    session: AsyncSession, owner_id: int, task_id: UUID | None = None
) -> None:
    # Rows from before this release find their latest queue job by task and attempt.
    # The UPDATE rechecks the attempt and status if a worker advances the row concurrently.
    result = await session.execute(text("""
        UPDATE license_tasks AS task
        SET status = 'failed', error_message = CASE
            WHEN task.status = 'queued' THEN '识别未能开始，可能是队列等待超时或作业失败。请重新识别。'
            ELSE '识别作业已中断或超时，可以重新识别。'
        END
        WHERE task.owner_id = :owner_id
          AND (CAST(:task_id AS uuid) IS NULL OR task.id = CAST(:task_id AS uuid))
          AND task.status IN ('queued', 'processing')
          AND (
            COALESCE(
              (SELECT job.status::text FROM procrastinate_jobs AS job
               WHERE job.id = task.queue_job_id),
              (SELECT job.status::text FROM procrastinate_jobs AS job
               WHERE task.queue_job_id IS NULL AND job.task_name = :task_name
                 AND job.args->>'task_id' = task.id::text
                 AND job.args->>'attempt' = task.attempt::text
               ORDER BY job.id DESC LIMIT 1)
            ) NOT IN ('todo', 'doing')
            OR (task.status = 'queued' AND task.queued_at <= NOW() - make_interval(secs => :queue_wait))
            OR (task.status = 'processing' AND task.started_at <= NOW() - make_interval(
                secs => COALESCE(task.ocr_timeout_seconds, :ocr_timeout) + :ocr_grace))
          )
        RETURNING task.id
    """), {
        "owner_id": owner_id, "task_id": task_id, "task_name": OCR_TASK_NAME,
        "queue_wait": QUEUE_WAIT_SECONDS, "ocr_timeout": settings.paddle_ocr_timeout_seconds,
        "ocr_grace": OCR_GRACE_SECONDS,
    })
    if result.first() is not None:
        await session.commit()


async def defer_license_ocr(conn: psycopg.AsyncConnection, task_id: UUID, attempt: int) -> None:
    job_id = await recognize_business_license.configure(connection=conn).defer_async(
        task_id=str(task_id), attempt=attempt
    )
    await conn.execute(
        "UPDATE license_tasks SET queue_job_id = %s WHERE id = %s",
        (job_id, task_id),
    )


@router.get("")
async def list_license_tasks(user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db)):
    await reconcile_ocr_failures(session, user.id)
    query = select(LicenseTask).where(LicenseTask.owner_id == user.id).order_by(LicenseTask.created_at.desc())
    return success([summary(task) for task in (await session.scalars(query)).all()])


@router.get("/creation-options")
async def creation_options(
    _user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db),
):
    config = (await load_configuration(session)).overrides
    subjects_by_business = license_subjects_by_business(checklist_from(config))
    return success({
        "subjects": list(dict.fromkeys(subject for subjects in subjects_by_business.values() for subject in subjects)),
        "businesses": list(subjects_by_business),
        "subjectsByBusiness": subjects_by_business,
        "maxUploadMb": value_for(config, UPLOAD_LIMIT),
    })


@router.put("/{task_id}")
async def create_license_task(
    task_id: UUID, request: Request,
    subject: str = Query(min_length=1, max_length=20),
    business: str = Query(min_length=1, max_length=30),
    user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db),
):
    if request.headers.get("content-type", "").split(";")[0] != "image/png":
        raise AppError(415, "请上传单张 PNG 营业执照图片。")
    existing = await session.scalar(
        select(LicenseTask.id).where(LicenseTask.id == task_id, LicenseTask.owner_id == user.id)
    )
    config = (await load_configuration(session)).overrides
    upload_mb = MAX_UPLOAD_MB if existing else value_for(config, UPLOAD_LIMIT)
    if not existing:
        subjects_by_business = license_subjects_by_business(checklist_from(config))
        if subject not in subjects_by_business.get(business, ()):
            raise AppError(422, "这组业务类型和材料主体未配置营业执照，请重新选择。")
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > upload_mb * MIB:
            raise AppError(413, f"图片不能超过 {upload_mb} MB。")
        body.extend(chunk)
    source = bytes(body)
    if not is_single_png(source):
        raise AppError(422, "图片损坏、像素过大或包含多帧，请上传单张有效 PNG。")
    digest = sha256(source).hexdigest()
    async with await psycopg.AsyncConnection.connect(settings.procrastinate_conninfo) as conn:
        result = await conn.execute(
            """
            INSERT INTO license_tasks
                (id, owner_id, subject, business, source_png, source_sha256, status, require_rejection_reason)
            VALUES (%s, %s, %s, %s, %s, %s, 'queued', %s)
            ON CONFLICT (id) DO NOTHING RETURNING id
            """,
            (task_id, user.id, subject, business, source, digest, value_for(config, REJECTION_REASON)),
        )
        if await result.fetchone():
            await defer_license_ocr(conn, task_id, 1)
    task = await owned_task(session, user.id, task_id)
    if (task.source_sha256, task.subject, task.business) != (digest, subject, business):
        raise AppError(409, "这条任务已存在，请返回任务列表查看。")
    return success(detail(task, await rejection_reason_required(session)))


@router.get("/{task_id}")
async def get_license_task(
    task_id: UUID, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db)
):
    await reconcile_ocr_failures(session, user.id, task_id)
    task = await owned_task(session, user.id, task_id)
    return success(detail(task, await rejection_reason_required(session)))


@router.get("/{task_id}/image")
async def get_license_image(
    task_id: UUID, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db)
):
    task = await owned_task(session, user.id, task_id)
    await session.refresh(task, attribute_names=["source_png"])
    return Response(
        task.source_png, media_type="image/png",
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )


@router.post("/{task_id}/retry")
async def retry_ocr(
    task_id: UUID, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db)
):
    await reconcile_ocr_failures(session, user.id, task_id)
    async with await psycopg.AsyncConnection.connect(settings.procrastinate_conninfo) as conn:
        result = await conn.execute(
            """
            UPDATE license_tasks
            SET status = 'queued', attempt = attempt + 1, error_message = NULL,
                queued_at = NOW(), started_at = NULL, ocr_timeout_seconds = NULL
            WHERE id = %s AND owner_id = %s AND status = 'failed'
            RETURNING attempt
            """,
            (task_id, user.id),
        )
        row = await result.fetchone()
        if row:
            await defer_license_ocr(conn, task_id, row[0])
    task = await owned_task(session, user.id, task_id)
    if not row:
        raise AppError(409, "当前任务仍在等待、识别中或已结束，暂无可重试的失败。")
    return success(detail(task, await rejection_reason_required(session)))


def require_reviewable(task: LicenseTask, revision: int):
    if task.status != "ready" or task.revision != revision:
        raise AppError(409, "任务已更新，请重新加载后再核对。")


@router.put("/{task_id}/fields/{field}")
async def save_license_decision(
    task_id: UUID, field: str, request: ReviewDecision,
    user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db),
):
    if field not in FIELDS:
        raise AppError(404, "核对字段不存在。")
    task = await owned_task(session, user.id, task_id, lock=True)
    require_reviewable(task, request.revision)
    require_reason = await rejection_reason_required(session)
    decisions = dict(task.decisions)
    ocr_value = task.ocr_values.get(field)
    if request.action == "undo":
        previous = decisions.pop(field, None)
        if previous is None:
            return success(detail(task, require_reason))
        decision = {"action": "undo", "previous": previous}
    elif request.action == "accept":
        if not ocr_value:
            raise AppError(422, "该字段没有可接受的识别值，可标记为拒绝。")
        decision = {"action": "accept", "value": ocr_value, "reason": None}
        decisions[field] = decision
    else:
        reason = (request.reason or "").strip()
        entered_value = (request.value or "").strip()
        if entered_value and decisions.get(field, {}).get("action") != "reject":
            raise AppError(422, "请先拒绝该字段，再提交更正值。")
        if entered_value and not reason:
            raise AppError(422, "提交更正值时请填写拒绝原因。")
        if require_reason and not reason:
            raise AppError(422, "拒绝识别值时请填写原因。")
        value = normalize_value(field, entered_value) if entered_value else None
        if entered_value and value is None:
            raise AppError(422, "更正值格式不正确，请对照原件核对。")
        if value is not None and value == ocr_value:
            raise AppError(422, "更正值与识别值相同，如识别正确请接受。")
        decision = {"action": "reject", "value": value, "reason": reason or None}
        decisions[field] = decision
    task.decisions = decisions
    task.revision += 1
    session.add(LicenseReviewEvent(
        task_id=task.id, revision=task.revision, reviewer_id=user.id, field=field, decision=decision,
    ))
    await session.commit()
    return success(detail(task, require_reason))


@router.post("/{task_id}/complete")
async def complete_license_review(
    task_id: UUID, request: ReviewCompletion,
    user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db),
):
    task = await owned_task(session, user.id, task_id, lock=True)
    if task.status == "completed" and request.revision in (task.revision - 1, task.revision):
        return success(detail(task, await rejection_reason_required(session)))
    require_reviewable(task, request.revision)
    if not FIELDS.keys() <= task.decisions.keys():
        raise AppError(422, "请先核对全部六项字段。")
    values = {key: task.decisions[key]["value"] for key in FIELDS}
    task.company_name = values["companyName"]
    task.credit_code = values["creditCode"]
    task.entity_type = values["entityType"]
    task.representative = values["representative"]
    task.address = values["address"]
    task.established_on = date.fromisoformat(values["establishedOn"]) if values["establishedOn"] else None
    task.revision += 1
    task.status = "completed"
    task.completed_at = datetime.now(UTC)
    session.add(LicenseReviewEvent(
        task_id=task.id, revision=task.revision, reviewer_id=user.id,
        field="complete", decision={"action": "complete", "values": values},
    ))
    await session.commit()
    return success(detail(task, await rejection_reason_required(session)))
