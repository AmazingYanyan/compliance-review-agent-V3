"""Validation and defaults for the review checklist stored in system configuration."""

from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints, TypeAdapter

LICENSE_MATERIAL = "营业执照"
MAX_SIBLINGS = 30
MAX_NODES = 10_000
DEFAULT_SUBJECTS = ("借款人", "担保人", "质押人")
DEFAULT_BUSINESSES = ("一般授信-简单", "一般授信-复杂")
LICENSE_CHECKS = (
    "企业名称", "成立日期", "注册资本", "类型", "法定代表人",
    "营业期限", "经营范围", "住所", "统一社会信用代码",
)
AUTHORITY_DESCRIPTION = "最高权力机构可能是股东会、股东大会、董事会。具体看章程中描述"


def unique_names(nodes):
    if len({node.name.casefold() for node in nodes}) != len(nodes):
        raise ValueError("同一层级下的名称不能重复")
    return nodes


class Node(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]


class Check(Node):
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=8000)] = ""


class Material(Node):
    children: Annotated[list[Check], Field(max_length=MAX_SIBLINGS), AfterValidator(unique_names)]


class Subject(Node):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]
    children: Annotated[list[Material], Field(max_length=MAX_SIBLINGS), AfterValidator(unique_names)]


class Business(Node):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]
    children: Annotated[list[Subject], Field(max_length=MAX_SIBLINGS), AfterValidator(unique_names)]


class Checklist(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    businesses: Annotated[list[Business], Field(max_length=MAX_SIBLINGS), AfterValidator(unique_names)]


def limit_nodes(checklist: Checklist) -> Checklist:
    count = len(checklist.businesses)
    for business in checklist.businesses:
        count += len(business.children)
        for subject in business.children:
            count += len(subject.children) + sum(len(material.children) for material in subject.children)
    if count > MAX_NODES:
        raise ValueError(f"检查清单最多包含 {MAX_NODES} 个节点")
    return checklist


CHECKLIST_ADAPTER = TypeAdapter(Annotated[Checklist, AfterValidator(limit_nodes)])


def material(name: str, checks: tuple[str, ...] = ()) -> dict:
    return {"name": name, "children": [
        {"name": check, "description": AUTHORITY_DESCRIPTION if check == "最高权力机构" else ""}
        for check in checks
    ]}


def default_checklist(businesses=DEFAULT_BUSINESSES, subjects=DEFAULT_SUBJECTS) -> dict:
    extra_materials = {
        "借款人": [
            material("公司章程", ("企业名称", "章程日期", "最高权力机构")),
            material("财务报表", ("利润表",)),
        ],
        "担保人": [
            material("公司章程", ("企业名称", "章程日期", "最高权力机构")),
            material("财务报表", ("资产负债表",)),
            material("有权人签字授权"),
        ],
        "质押人": [material("财务报表", ("资产负债表", "现金流量表"))],
    }
    return {"businesses": [
        {"name": business, "children": [
            {"name": subject, "children": [
                material(LICENSE_MATERIAL, LICENSE_CHECKS),
                *(extra_materials.get(subject, ()) if business == "一般授信-复杂" else ()),
            ]}
            for subject in subjects
        ]}
        for business in businesses
    ]}


def checklist_from(overrides: dict) -> dict:
    if "reviewChecklist" in overrides:
        return overrides["reviewChecklist"]
    return default_checklist(
        overrides.get("businesses", DEFAULT_BUSINESSES),
        overrides.get("subjects", DEFAULT_SUBJECTS),
    )


def license_subjects_by_business(checklist: dict) -> dict[str, list[str]]:
    result = {}
    for business in checklist["businesses"]:
        subjects = [
            subject["name"] for subject in business["children"]
            if any(material["name"] == LICENSE_MATERIAL for material in subject["children"])
        ]
        if subjects:
            result[business["name"]] = subjects
    return result
