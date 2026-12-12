from __future__ import annotations

from uuid import UUID, uuid5

import yaml

from agentqa.contracts.agent_runtime import SkillIndexEntry, SkillSource, SkillSpec
from agentqa.contracts.errors import AgentQAValidationError, ErrorCode, field_error

BUILTIN_SKILL_NAMESPACE = UUID("6f3e2d10-8b2c-4f88-9f1a-5d24e73a9001")


def _builtin_id(slug: str) -> UUID:
    return uuid5(BUILTIN_SKILL_NAMESPACE, slug)


BUILTIN_SKILLS: tuple[SkillSpec, ...] = (
    SkillSpec(
        skill_id=_builtin_id("smoke-audit"),
        slug="smoke-audit",
        name="Kiểm tra Smoke nhanh",
        description="Quy trình kiểm tra luồng chính, tải trang, trạng thái HTTP và cảnh báo console cho ứng dụng web.",
        allowed_tools=[
            "list_workspace_resources",
            "get_suite",
            "get_case",
            "start_adhoc_qa_run",
            "start_case_run",
            "get_run_report",
        ],
        body_markdown=(
            "# Quy trình Smoke Audit\n\n"
            "1. Xác định URL mục tiêu và các luồng trọng yếu trong workspace.\n"
            "2. Không tự kết luận Pass/Fail chỉ từ mô tả; luôn khởi chạy `start_adhoc_qa_run` hoặc `start_case_run` "
            "để `RunCoordinator` + `Verify` thu thập bằng chứng độc lập.\n"
            "3. Đọc kết quả từ `get_run_report` và tóm tắt nguyên nhân gốc kèm mã run."
        ),
        enabled=True,
        source=SkillSource.BUILTIN,
        version=1,
    ),
    SkillSpec(
        skill_id=_builtin_id("bug-triage"),
        slug="bug-triage",
        name="Điều tra & Phân loại lỗi",
        description="Phân tích run thất bại, so sánh với baseline, kiểm tra artifact log và đề xuất nguyên nhân gốc.",
        allowed_tools=[
            "get_run_report",
            "compare_runs",
            "get_healing_candidates",
            "read_artifact_excerpt",
            "get_case",
        ],
        body_markdown=(
            "# Quy trình Bug Triage\n\n"
            "1. Tải báo cáo run thất bại bằng `get_run_report`.\n"
            "2. Nếu có run baseline, gọi `compare_runs` để cô lập bước khác biệt và regression.\n"
            "3. Kiểm tra `get_healing_candidates` để phân biệt lỗi UI đổi locator với lỗi nghiệp vụ thật.\n"
            "4. Trích log/artifact bằng `read_artifact_excerpt` và nêu rõ bằng chứng kiểm chứng."
        ),
        enabled=True,
        source=SkillSource.BUILTIN,
        version=1,
    ),
    SkillSpec(
        skill_id=_builtin_id("healing-review"),
        slug="healing-review",
        name="Đánh giá Self-Healing",
        description=(
            "Rà soát đề xuất tự phục hồi locator, đối chiếu với yêu cầu gốc và quyết định chấp nhận hay từ chối."
        ),
        allowed_tools=[
            "get_healing_candidates",
            "get_case",
            "get_requirement",
            "get_run_report",
            "propose_case_patch",
        ],
        body_markdown=(
            "# Quy trình Healing Review\n\n"
            "1. Lấy danh sách ứng viên tự phục hồi từ `get_healing_candidates`.\n"
            "2. Đối chiếu locator mới với mục tiêu ban đầu trong `get_case` và yêu cầu từ `get_requirement`.\n"
            "3. Đảm bảo không chấp nhận healing làm sai ngữ nghĩa kiểm thử.\n"
            "4. Khi hợp lệ, tạo đề xuất cập nhật bằng `propose_case_patch` (tôn trọng `edit_version`)."
        ),
        enabled=True,
        source=SkillSource.BUILTIN,
        version=1,
    ),
    SkillSpec(
        skill_id=_builtin_id("case-authoring"),
        slug="case-authoring",
        name="Soạn thảo Ca kiểm thử chuẩn",
        description=(
            "Chuyển đổi yêu cầu hoặc nguồn tài liệu thành ca kiểm thử hợp lệ qua Case Compiler kèm source anchor."
        ),
        allowed_tools=[
            "list_workspace_resources",
            "get_requirement",
            "get_case",
            "propose_case_create",
            "propose_case_patch",
            "propose_promote_case",
        ],
        body_markdown=(
            "# Quy trình Case Authoring\n\n"
            "1. Đọc yêu cầu bằng `get_requirement` và kiểm tra ca hiện có bằng `list_workspace_resources`.\n"
            "2. Mọi bước phải rõ ràng, xác định điều kiện kiểm chứng độc lập, không dùng assertion mơ hồ.\n"
            "3. Sinh đề xuất tạo hoặc sửa bằng `propose_case_create` / `propose_case_patch` để người dùng duyệt diff.\n"
            "4. Chỉ gọi `propose_promote_case` khi ca đã có đủ source anchor hợp lệ."
        ),
        enabled=True,
        source=SkillSource.BUILTIN,
        version=1,
    ),
    SkillSpec(
        skill_id=_builtin_id("regression-compare"),
        slug="regression-compare",
        name="So sánh Regression giữa 2 Run",
        description="Đối chiếu verdict, bước lỗi, độ trễ và mức tiêu thụ giữa baseline run và candidate run.",
        allowed_tools=[
            "compare_runs",
            "get_run_report",
            "get_suite",
            "read_artifact_excerpt",
        ],
        body_markdown=(
            "# Quy trình Regression Compare\n\n"
            "1. Gọi `compare_runs` với cặp `baseline_run_id` và `candidate_run_id`.\n"
            "2. Phân tách các ca mới lỗi (regression), ca mới qua (fixed) và ca nhiễu (flaky).\n"
            "3. Đối chiếu chi phí và độ trễ từ báo cáo run; trích dẫn chính xác mã run và verdict của `Verify`."
        ),
        enabled=True,
        source=SkillSource.BUILTIN,
        version=1,
    ),
)

BUILTIN_SKILLS_BY_SLUG: dict[str, SkillSpec] = {skill.slug: skill for skill in BUILTIN_SKILLS}


def list_builtin_skills() -> list[SkillSpec]:
    return list(BUILTIN_SKILLS)


def parse_skill_markdown(raw_markdown: str) -> tuple[str, str, str, list[str], str]:
    text = raw_markdown.lstrip("\ufeff").strip()
    if not text.startswith("---"):
        raise AgentQAValidationError(
            [
                field_error(
                    ("skill_markdown",), ErrorCode.INPUT_INVALID, "SKILL.md phải bắt đầu bằng YAML frontmatter '---'"
                )
            ]
        )
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise AgentQAValidationError(
            [field_error(("skill_markdown",), ErrorCode.INPUT_INVALID, "Thiếu dấu đóng '---' của YAML frontmatter")]
        )
    frontmatter_raw = parts[1]
    body_markdown = parts[2].strip()
    try:
        parsed = yaml.safe_load(frontmatter_raw) or {}
    except yaml.YAMLError as exc:
        raise AgentQAValidationError(
            [field_error(("skill_markdown",), ErrorCode.INPUT_INVALID, f"Frontmatter YAML không hợp lệ: {exc}")]
        ) from exc
    if not isinstance(parsed, dict):
        raise AgentQAValidationError(
            [field_error(("skill_markdown",), ErrorCode.INPUT_INVALID, "Frontmatter YAML phải là đối tượng key-value")]
        )
    raw_name = str(parsed.get("name") or "").strip()
    raw_slug = str(parsed.get("slug") or raw_name).strip().lower().replace(" ", "-")
    raw_description = str(parsed.get("description") or "").strip()
    raw_tools = parsed.get("allowed_tools") or []
    if isinstance(raw_tools, str):
        allowed_tools = [item.strip() for item in raw_tools.split(",") if item.strip()]
    elif isinstance(raw_tools, list):
        allowed_tools = [str(item).strip() for item in raw_tools if str(item).strip()]
    else:
        raise AgentQAValidationError(
            [field_error(("allowed_tools",), ErrorCode.INPUT_INVALID, "allowed_tools phải là danh sách chuỗi")]
        )
    if not raw_name:
        raise AgentQAValidationError(
            [field_error(("name",), ErrorCode.INPUT_INVALID, "Frontmatter SKILL.md thiếu trường 'name'")]
        )
    if not raw_description:
        raise AgentQAValidationError(
            [field_error(("description",), ErrorCode.INPUT_INVALID, "Frontmatter SKILL.md thiếu trường 'description'")]
        )
    if not body_markdown:
        raise AgentQAValidationError(
            [field_error(("body_markdown",), ErrorCode.INPUT_INVALID, "Nội dung Markdown của skill không được rỗng")]
        )
    SkillSpec(
        skill_id=_builtin_id(raw_slug),
        slug=raw_slug,
        name=raw_name,
        description=raw_description,
        allowed_tools=allowed_tools,
        body_markdown=body_markdown,
    )
    return raw_slug, raw_name, raw_description, allowed_tools, body_markdown


def export_skill_markdown(skill: SkillSpec) -> str:
    frontmatter = {
        "slug": skill.slug,
        "name": skill.name,
        "description": skill.description,
        "allowed_tools": list(skill.allowed_tools),
    }
    dumped = yaml.safe_dump(frontmatter, allow_unicode=True, sort_keys=False).strip()
    return f"---\n{dumped}\n---\n\n{skill.body_markdown.strip()}\n"


def merge_workspace_skills(custom_skills: list[SkillSpec]) -> list[SkillSpec]:
    by_slug: dict[str, SkillSpec] = {skill.slug: skill for skill in BUILTIN_SKILLS}
    for skill in custom_skills:
        by_slug[skill.slug] = skill
    return sorted(by_slug.values(), key=lambda item: (0 if item.source is SkillSource.BUILTIN else 1, item.slug))


def build_skill_index(skills: list[SkillSpec]) -> list[SkillIndexEntry]:
    return [
        SkillIndexEntry(
            slug=skill.slug,
            name=skill.name,
            description=skill.description,
            source=skill.source,
            allowed_tools=list(skill.allowed_tools),
        )
        for skill in skills
        if skill.enabled
    ]
