"""Registry of online settings and their persisted overrides."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, Any

from pydantic import Field, StrictBool, StrictInt, StringConstraints, TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.responses import AppError
from app.db.models import SystemConfiguration

from app.services.review_checklist import (
    CHECKLIST_ADAPTER, MAX_NODES, MAX_SIBLINGS, Checklist, checklist_from, default_checklist,
)

SettingValue = bool | int | dict[str, Any]
MAX_UPLOAD_MB = 10
MIB = 1024 * 1024


@dataclass(frozen=True)
class Setting:
    key: str
    label: str
    description: str
    kind: str
    default: Callable[[], SettingValue]
    adapter: TypeAdapter
    minimum: int | None = None
    maximum: int | None = None
    unit: str | None = None

    def validate(self, value: SettingValue) -> SettingValue:
        try:
            value = self.adapter.validate_python(value, strict=True)
        except ValidationError as exc:
            if self.kind == "checklist":
                error = exc.errors(include_input=False)[0]
                path = ".".join(str(part) for part in error["loc"])
                raise AppError(422, f"检查清单格式有误：{path or '业务类型'}，{error['msg']}。") from exc
            raise AppError(422, f"「{self.label}」的值不符合要求。") from exc
        return value.model_dump() if isinstance(value, Checklist) else value


@dataclass(frozen=True)
class Section:
    key: str
    label: str
    description: str
    icon: str
    fields: tuple[Setting, ...]


REGISTRATION = Setting(
    "registrationEnabled", "开放自助注册", "关闭后，现有账号仍可登录。",
    "toggle", lambda: settings.registration_enabled, TypeAdapter(StrictBool),
)
REVIEW_CHECKLIST = Setting(
    "reviewChecklist", "检查清单",
    "按业务类型、材料主体、材料类型维护检查项。新建营业执照任务只显示配置了「营业执照」的组合。",
    "checklist", default_checklist, CHECKLIST_ADAPTER,
)
UPLOAD_LIMIT = Setting(
    "maxUploadMb", "PNG 上传上限", "适用于新上传的单页营业执照。",
    "number", lambda: MAX_UPLOAD_MB,
    TypeAdapter(Annotated[StrictInt, Field(ge=1, le=MAX_UPLOAD_MB)]), 1, MAX_UPLOAD_MB, "MB",
)
OCR_TIMEOUT = Setting(
    "ocrTimeoutSeconds", "等待识别结果", "从下一次启动识别（含重试）起生效。",
    "number", lambda: settings.paddle_ocr_timeout_seconds,
    TypeAdapter(Annotated[StrictInt, Field(ge=5, le=1800)]), 5, 1800, "秒",
)
OCR_ORIENTATION = Setting(
    "ocrAutoOrientation", "自动校正图像方向", "向 OCR 服务提交新识别作业时启用方向检测。",
    "toggle", lambda: True, TypeAdapter(StrictBool),
)
REJECTION_REASON = Setting(
    "requireRejectionReason", "拒绝识别值时填写原因", "保存后适用于所有尚待核对的检查项。提交更正值时始终需要原因。",
    "toggle", lambda: False, TypeAdapter(StrictBool),
)

SECTIONS = (
    Section("accounts", "账号与访问", "管理新账号的注册入口。", "ri:shield-user-line", (REGISTRATION,)),
    Section("tasks", "检查清单", "维护各业务和材料的检查项。", "ri:folder-settings-line", (REVIEW_CHECKLIST,)),
    Section("upload", "上传限制", "设置营业执照的上传大小上限。", "ri:upload-cloud-line", (UPLOAD_LIMIT,)),
    Section("ocr", "OCR 识别", "调整营业执照的识别参数。", "ri:scan-2-line",
            (OCR_TIMEOUT, OCR_ORIENTATION)),
    Section("review", "人工核对", "设置待核对检查项的拒绝规则。", "ri:task-line", (REJECTION_REASON,)),
)
FIELDS = {field.key: field for section in SECTIONS for field in section.fields}


def value_for(overrides: dict, field: Setting) -> SettingValue:
    if field is REVIEW_CHECKLIST:
        return checklist_from(overrides)
    if field.key in overrides:
        return overrides[field.key]
    return field.default()


async def load_configuration(session: AsyncSession, *, lock: bool = False) -> SystemConfiguration:
    query = select(SystemConfiguration).where(SystemConfiguration.id == 1)
    if lock:
        query = query.with_for_update()
    return (await session.scalars(query)).one()


def describe_configuration(record: SystemConfiguration) -> dict:
    return {
        "revision": record.revision,
        "updatedAt": record.updated_at.isoformat() if record.updated_at else None,
        "updatedBy": record.updated_by,
        "sections": [
            {
                "key": section.key,
                "label": section.label,
                "description": section.description,
                "icon": section.icon,
                "fields": [
                    {
                        "key": field.key,
                        "label": field.label,
                        "description": field.description,
                        "kind": field.kind,
                        "value": value_for(record.overrides, field),
                        "defaultValue": field.default(),
                        "overridden": field.key in record.overrides or (
                            field is REVIEW_CHECKLIST and bool({"subjects", "businesses"} & record.overrides.keys())
                        ),
                        "minimum": field.minimum,
                        "maximum": field.maximum,
                        "maxSiblings": MAX_SIBLINGS if field is REVIEW_CHECKLIST else None,
                        "maxNodes": MAX_NODES if field is REVIEW_CHECKLIST else None,
                        "unit": field.unit,
                    }
                    for field in section.fields
                ],
            }
            for section in SECTIONS
        ],
    }
