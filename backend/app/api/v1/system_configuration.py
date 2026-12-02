"""Administrator API for the online configuration registry."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.responses import AppError, success
from app.db.models import User
from app.db.session import get_db
from app.services.system_configuration import (
    FIELDS, REVIEW_CHECKLIST, SettingValue, describe_configuration, load_configuration,
)

router = APIRouter(prefix="/system-configuration", tags=["系统配置"])


class ConfigurationUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    revision: Annotated[int, Field(ge=0)]
    changes: Annotated[dict[str, SettingValue | None], Field(min_length=1, max_length=100)]


async def require_config_admin(user: User = Depends(get_current_user)) -> User:
    if not user.is_config_admin:
        raise AppError(403, "当前账号没有系统配置管理权限。")
    return user


@router.get("")
async def get_configuration(
    _admin: User = Depends(require_config_admin),
    session: AsyncSession = Depends(get_db),
):
    return success(describe_configuration(await load_configuration(session)))


@router.patch("")
async def update_configuration(
    payload: ConfigurationUpdate,
    admin: User = Depends(require_config_admin),
    session: AsyncSession = Depends(get_db),
):
    changes = {}
    for key, value in payload.changes.items():
        field = FIELDS.get(key)
        if field is None:
            raise AppError(422, "请求中包含不支持的配置项。")
        changes[key] = None if value is None else field.validate(value)

    record = await load_configuration(session, lock=True)
    if payload.revision != record.revision:
        raise AppError(409, "配置已被更新，请重新加载后再保存。")

    overrides = dict(record.overrides)
    if REVIEW_CHECKLIST.key in changes:
        overrides.pop("subjects", None)
        overrides.pop("businesses", None)
    for key, value in changes.items():
        if value is None:
            overrides.pop(key, None)
        else:
            overrides[key] = value

    if overrides != record.overrides:
        record.overrides = overrides
        record.revision += 1
        record.updated_at = datetime.now(UTC)
        record.updated_by = admin.display_name
        await session.commit()
    return success(describe_configuration(record), msg="系统配置已保存")
