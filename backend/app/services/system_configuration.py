"""Registry of online settings and their persisted overrides."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated

from pydantic import Field, StrictBool, StrictInt, StringConstraints, TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.responses import AppError
from app.db.models import SystemConfiguration

SettingValue = bool | int | list[str]
MAX_UPLOAD_MB = 10
MIB = 1024 * 1024
MAX_OPTIONS = 30


def options_adapter(length: int) -> TypeAdapter:
    label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=length)]
    return TypeAdapter(Annotated[list[label], Field(min_length=1, max_length=MAX_OPTIONS)])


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
            raise AppError(422, f"「{self.label}」的值不符合要求。") from exc
        if isinstance(value, list) and len({item.casefold() for item in value}) != len(value):
            raise AppError(422, f"「{self.label}」中有重复选项。")
        return value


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
SUBJECTS = Setting(
    "subjects", "材料主体", "按列表顺序显示在新建任务的下拉框中。",
    "options", lambda: ["借款人", "担保人", "质押人"], options_adapter(20), 1, 20,
)
BUSINESSES = Setting(
    "businesses", "业务类型", "修改或移除选项后，历史任务仍保留创建时的名称。",
    "options", lambda: ["一般授信-简单", "一般授信-复杂", "一般授信-完整"],
    options_adapter(30), 1, 30,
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
    "requireRejectionReason", "拒绝识别值时填写原因", "规则随新建任务保存。提交更正值时始终需要原因。",
    "toggle", lambda: False, TypeAdapter(StrictBool),
)

SECTIONS = (
    Section("accounts", "账号与访问", "管理新账号的注册入口。", "ri:shield-user-line", (REGISTRATION,)),
    Section("tasks", "任务与材料", "管理新建任务可选项和文件大小。", "ri:folder-settings-line",
            (SUBJECTS, BUSINESSES, UPLOAD_LIMIT)),
    Section("ocr", "OCR 识别", "调整营业执照的识别参数。", "ri:scan-2-line",
            (OCR_TIMEOUT, OCR_ORIENTATION)),
    Section("review", "人工核对", "设置新任务的字段核对要求。", "ri:task-line", (REJECTION_REASON,)),
)
FIELDS = {field.key: field for section in SECTIONS for field in section.fields}


def value_for(overrides: dict, field: Setting) -> SettingValue:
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
                        "overridden": field.key in record.overrides,
                        "minimum": field.minimum,
                        "maximum": field.maximum,
                        "maxOptions": MAX_OPTIONS if field.kind == "options" else None,
                        "unit": field.unit,
                    }
                    for field in section.fields
                ],
            }
            for section in SECTIONS
        ],
    }
