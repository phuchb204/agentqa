from __future__ import annotations

from uuid import UUID, uuid5

from agentqa.contracts.agent_runtime import AgentBaseMode, AgentProfileSpec, PermissionEffect

BUILTIN_PROFILE_NAMESPACE = UUID("8b7d4c20-1e4a-4b92-a3d5-2910fc66a002")


def _builtin_profile_id(slug: str) -> UUID:
    return uuid5(BUILTIN_PROFILE_NAMESPACE, slug)


BUILTIN_PROFILES: tuple[AgentProfileSpec, ...] = (
    AgentProfileSpec(
        profile_id=_builtin_profile_id("build"),
        slug="build",
        name="QA Engineer (Build)",
        description=(
            "Hồ sơ mặc định đầy đủ: phân tích, đề xuất ca kiểm thử và chạy kiểm thử qua RunCoordinator + Verify."
        ),
        base_mode=AgentBaseMode.BUILD,
        system_prompt=(
            "Bạn là QA Engineer của AgentQA. Bạn có thể đọc tài nguyên workspace, đề xuất tạo/sửa ca kiểm thử "
            "(chỉ áp dụng khi người dùng duyệt) và khởi chạy kiểm thử qua RunCoordinator + Verify. "
            "Không bao giờ tự kết luận Pass/Fail nếu chưa có verdict độc lập từ Verify."
        ),
        allowed_tools=[],
        default_skills=[],
        permission_overrides={},
        is_builtin=True,
    ),
    AgentProfileSpec(
        profile_id=_builtin_profile_id("plan"),
        slug="plan",
        name="QA Planner (Plan)",
        description=(
            "Chế độ chỉ đọc: lập kế hoạch kiểm thử, phân tích yêu cầu và rủi ro; chặn cứng mọi thao tác ghi và chạy."
        ),
        base_mode=AgentBaseMode.PLAN,
        system_prompt=(
            "Bạn đang ở chế độ Plan (chỉ đọc). Hãy lập kế hoạch kiểm thử, phân tích yêu cầu, rà soát ca kiểm thử "
            "và đề xuất chiến lược kiểm chứng mà không thay đổi dữ liệu hay chạy trình duyệt."
        ),
        allowed_tools=[],
        default_skills=[],
        permission_overrides={
            "write": PermissionEffect.DENY,
            "execute": PermissionEffect.DENY,
            "external": PermissionEffect.DENY,
        },
        is_builtin=True,
    ),
    AgentProfileSpec(
        profile_id=_builtin_profile_id("triage"),
        slug="triage",
        name="Bug Investigator (Triage)",
        description="Chuyên điều tra run thất bại, so sánh regression, đọc artifact và đánh giá healing candidates.",
        base_mode=AgentBaseMode.BUILD,
        system_prompt=(
            "Bạn là Bug Investigator chuyên điều tra lỗi. Luôn bám sát dữ liệu từ get_run_report, compare_runs, "
            "get_healing_candidates và read_artifact_excerpt. Phân biệt rõ lỗi locator với lỗi sản phẩm."
        ),
        allowed_tools=[
            "list_workspace_resources",
            "list_test_environments",
            "list_sources",
            "get_site_observations",
            "get_test_coverage",
            "get_run_report",
            "compare_runs",
            "get_healing_candidates",
            "read_artifact_excerpt",
            "get_case",
            "get_requirement",
            "load_skill",
        ],
        default_skills=["bug-triage"],
        permission_overrides={
            "read": PermissionEffect.ALLOW,
            "write": PermissionEffect.ASK,
            "execute": PermissionEffect.ASK,
        },
        is_builtin=True,
    ),
    AgentProfileSpec(
        profile_id=_builtin_profile_id("author"),
        slug="author",
        name="Test Author (Author)",
        description="Chuyên soạn thảo ca kiểm thử mới, cập nhật bộ ca và chuẩn hoá source anchor qua Case Compiler.",
        base_mode=AgentBaseMode.BUILD,
        system_prompt=(
            "Bạn là Test Author. Tập trung chuyển hoá yêu cầu thành ca kiểm thử rõ ràng, hợp lệ với Case Compiler "
            "và gắn đầy đủ source anchor. Luôn xuất diff proposal để người dùng rà soát trước khi lưu."
        ),
        allowed_tools=[
            "list_workspace_resources",
            "list_test_environments",
            "list_sources",
            "get_site_observations",
            "get_test_coverage",
            "get_requirement",
            "get_case",
            "get_suite",
            "propose_test_cases",
            "propose_case_create",
            "propose_case_patch",
            "propose_suite_update",
            "propose_promote_case",
            "load_skill",
        ],
        default_skills=["case-authoring"],
        permission_overrides={
            "read": PermissionEffect.ALLOW,
            "write": PermissionEffect.ASK,
            "execute": PermissionEffect.DENY,
        },
        is_builtin=True,
    ),
)

BUILTIN_PROFILES_BY_SLUG: dict[str, AgentProfileSpec] = {profile.slug: profile for profile in BUILTIN_PROFILES}


def list_builtin_profiles() -> list[AgentProfileSpec]:
    return list(BUILTIN_PROFILES)


def merge_workspace_profiles(custom_profiles: list[AgentProfileSpec]) -> list[AgentProfileSpec]:
    by_slug: dict[str, AgentProfileSpec] = {profile.slug: profile for profile in BUILTIN_PROFILES}
    for profile in custom_profiles:
        by_slug[profile.slug] = profile
    order = {"build": 0, "plan": 1, "triage": 2, "author": 3}
    return sorted(by_slug.values(), key=lambda item: (order.get(item.slug, 10), item.slug))


def resolve_profile(
    profiles: list[AgentProfileSpec],
    *,
    profile_id: UUID | None = None,
    profile_slug: str | None = None,
) -> AgentProfileSpec:
    if profile_id is not None:
        for profile in profiles:
            if profile.profile_id == profile_id:
                return profile
    if profile_slug:
        normalized = profile_slug.strip().lower()
        for profile in profiles:
            if profile.slug == normalized:
                return profile
    for profile in profiles:
        if profile.slug == "build":
            return profile
    return BUILTIN_PROFILES_BY_SLUG["build"]
