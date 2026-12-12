from __future__ import annotations

import difflib
import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from agentqa.contracts.agent_runtime import ToolRiskLevel, ToolSource
from agentqa.contracts.chat import ChatMessagePart
from agentqa.contracts.compiler import compile_case_document
from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.runs import ControlAction
from agentqa.platform.artifacts.service import ArtifactService
from agentqa.platform.chat.mcp import McpClientService
from agentqa.platform.chat.output_spill import ToolOutputSpiller
from agentqa.platform.chat.repository import AgentRuntimeRepository
from agentqa.platform.chat.skills import merge_workspace_skills
from agentqa.platform.comparison.service import ComparisonService
from agentqa.platform.identity.models import IdentityError
from agentqa.platform.revisions.service import RevisionService, validate_content
from agentqa.platform.runs.read_models import RunReadModel
from agentqa.platform.runs.service import DraftSubmitRequest, RunService, SubmitRequest
from agentqa.platform.storage import tables
from agentqa.platform.storage.database import create_session_factory
from agentqa.platform.storage.scope import set_scope


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    risk_level: ToolRiskLevel
    source: ToolSource = ToolSource.BUILTIN


BUILTIN_TOOLS: tuple[ToolDefinition, ...] = (
    ToolDefinition(
        "list_workspace_resources",
        "Liệt kê ca kiểm thử, yêu cầu, bộ ca và lượt chạy trong workspace.",
        ToolRiskLevel.READ,
    ),
    ToolDefinition("get_requirement", "Đọc chi tiết một yêu cầu theo ID hoặc logical key.", ToolRiskLevel.READ),
    ToolDefinition("get_case", "Đọc chi tiết ca kiểm thử và bản nháp hiện tại.", ToolRiskLevel.READ),
    ToolDefinition("get_suite", "Đọc chi tiết bộ ca kiểm thử.", ToolRiskLevel.READ),
    ToolDefinition(
        "get_run_report", "Đọc trạng thái và verdict độc lập từ Verify của một lượt chạy.", ToolRiskLevel.READ
    ),
    ToolDefinition("compare_runs", "So sánh 2 lượt chạy để tìm regression.", ToolRiskLevel.READ),
    ToolDefinition(
        "get_healing_candidates", "Liệt kê các ứng viên self-healing trong workspace hoặc run.", ToolRiskLevel.READ
    ),
    ToolDefinition("read_artifact_excerpt", "Đọc đoạn trích từ một artifact theo offset/limit.", ToolRiskLevel.READ),
    ToolDefinition("load_skill", "Nạp nội dung chi tiết của một QA Skill theo slug.", ToolRiskLevel.READ),
    ToolDefinition(
        "propose_case_create",
        "Kiểm tra bằng Case Compiler và tạo diff proposal để tạo ca kiểm thử mới.",
        ToolRiskLevel.WRITE,
    ),
    ToolDefinition(
        "propose_case_patch",
        "Kiểm tra bằng Case Compiler và tạo diff proposal cập nhật ca kiểm thử.",
        ToolRiskLevel.WRITE,
    ),
    ToolDefinition("propose_suite_update", "Tạo diff proposal cập nhật bộ ca kiểm thử.", ToolRiskLevel.WRITE),
    ToolDefinition(
        "propose_promote_case", "Kiểm tra source anchor và đề xuất promote bản nháp ca kiểm thử.", ToolRiskLevel.WRITE
    ),
    ToolDefinition("start_case_run", "Khởi chạy kiểm thử một ca qua RunCoordinator + Verify.", ToolRiskLevel.EXECUTE),
    ToolDefinition(
        "start_suite_run", "Khởi chạy kiểm thử một bộ ca qua RunCoordinator + Verify.", ToolRiskLevel.EXECUTE
    ),
    ToolDefinition(
        "start_adhoc_qa_run", "Biên dịch ca tạm và khởi chạy qua RunCoordinator + Verify.", ToolRiskLevel.EXECUTE
    ),
    ToolDefinition(
        "cancel_active_run", "Gửi lệnh huỷ an toàn cho một lượt chạy đang hoạt động.", ToolRiskLevel.EXECUTE
    ),
)

BUILTIN_TOOLS_BY_NAME: dict[str, ToolDefinition] = {tool.name: tool for tool in BUILTIN_TOOLS}


@dataclass(frozen=True)
class ToolExecutionOutcome:
    tool_name: str
    tool_source: ToolSource
    risk_level: ToolRiskLevel
    ok: bool
    preview_text: str
    truncated: bool = False
    artifact_id: UUID | None = None
    artifact_ref: str | None = None
    extra_parts: list[ChatMessagePart] = field(default_factory=list)
    loaded_skill_slug: str | None = None
    raw_result: dict[str, Any] = field(default_factory=dict)


AdhocVerifyHook = Callable[[UUID, UUID, UUID, dict[str, Any]], Awaitable[dict[str, Any] | None]]


class ChatToolRuntime:
    def __init__(
        self,
        engine: AsyncEngine,
        *,
        repository: AgentRuntimeRepository,
        revisions: RevisionService,
        runs: RunService,
        comparison: ComparisonService,
        artifacts: ArtifactService,
        spiller: ToolOutputSpiller,
        mcp: McpClientService,
        adhoc_verify_hook: AdhocVerifyHook | None = None,
    ) -> None:
        self._engine = engine
        self._factory = create_session_factory(engine)
        self._repo = repository
        self._revisions = revisions
        self._runs = runs
        self._comparison = comparison
        self._artifacts = artifacts
        self._spiller = spiller
        self._mcp = mcp
        self._adhoc_verify_hook = adhoc_verify_hook
        self._read_model = RunReadModel(engine)

    def resolve_tool_meta(self, tool_name: str) -> tuple[ToolRiskLevel, ToolSource]:
        if tool_name in BUILTIN_TOOLS_BY_NAME:
            tool = BUILTIN_TOOLS_BY_NAME[tool_name]
            return tool.risk_level, tool.source
        if tool_name.startswith("mcp."):
            return ToolRiskLevel.EXTERNAL, ToolSource.MCP
        raise IdentityError(ErrorCode.NOT_FOUND, f"Công cụ '{tool_name}' không tồn tại")

    async def execute(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        actor: str,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> ToolExecutionOutcome:
        risk_level, tool_source = self.resolve_tool_meta(tool_name)
        extra_parts: list[ChatMessagePart] = []
        loaded_skill_slug: str | None = None

        if tool_source is ToolSource.MCP:
            raw_result = await self._mcp.invoke_tool(
                workspace_id=workspace_id,
                principal_id=principal_id,
                namespaced_name=tool_name,
                arguments=arguments,
            )
        else:
            raw_result, extra_parts, loaded_skill_slug = await self._execute_builtin(
                workspace_id=workspace_id,
                principal_id=principal_id,
                actor=actor,
                tool_name=tool_name,
                arguments=arguments,
            )

        spill = await self._spiller.process(
            raw_result,
            workspace_id=workspace_id,
            principal_id=principal_id,
            tool_name=tool_name,
        )
        return ToolExecutionOutcome(
            tool_name=tool_name,
            tool_source=tool_source,
            risk_level=risk_level,
            ok=True,
            preview_text=spill.preview_text,
            truncated=spill.truncated,
            artifact_id=spill.artifact_id,
            artifact_ref=spill.artifact_ref,
            extra_parts=extra_parts,
            loaded_skill_slug=loaded_skill_slug,
            raw_result=raw_result,
        )

    async def apply_proposal(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        actor: str,
        kind: str,
        payload: dict[str, Any],
        expected_edit_version: int | None = None,
    ) -> dict[str, Any]:
        if kind == "case_create":
            logical_key = str(payload.get("logical_key") or "").strip()
            content = payload.get("content")
            if not logical_key or not isinstance(content, dict):
                raise IdentityError(ErrorCode.INPUT_INVALID, "Thiếu logical_key hoặc content hợp lệ cho case_create")
            compile_case_document(json.dumps(content))
            entity = await self._revisions.create_entity(
                workspace_id=workspace_id,
                principal_id=principal_id,
                kind="case",
                logical_key=logical_key,
            )
            draft = await self._revisions.save_draft(
                workspace_id=workspace_id,
                principal_id=principal_id,
                actor=actor,
                case_id=entity.id,
                content=content,
                expected_edit_version=0,
            )
            return {
                "kind": kind,
                "case_id": str(entity.id),
                "logical_key": entity.logical_key,
                "edit_version": draft.edit_version,
            }

        if kind == "case_patch":
            case_id = UUID(str(payload["case_id"]))
            content = payload.get("content")
            if not isinstance(content, dict):
                raise IdentityError(ErrorCode.INPUT_INVALID, "Thiếu content hợp lệ cho case_patch")
            compile_case_document(json.dumps(content))
            version_to_use = (
                expected_edit_version if expected_edit_version is not None else payload.get("expected_edit_version")
            )
            draft = await self._revisions.save_draft(
                workspace_id=workspace_id,
                principal_id=principal_id,
                actor=actor,
                case_id=case_id,
                content=content,
                expected_edit_version=int(version_to_use) if version_to_use is not None else None,
            )
            return {
                "kind": kind,
                "case_id": str(case_id),
                "edit_version": draft.edit_version,
            }

        if kind == "promote_case":
            case_id = UUID(str(payload["case_id"]))
            version_to_use = (
                expected_edit_version if expected_edit_version is not None else payload.get("expected_edit_version")
            )
            receipt = await self._revisions.promote_draft(
                workspace_id=workspace_id,
                principal_id=principal_id,
                actor=actor,
                case_id=case_id,
                expected_edit_version=int(version_to_use) if version_to_use is not None else None,
            )
            return {
                "kind": kind,
                "case_id": str(case_id),
                "revision_id": str(receipt.revision_id),
                "revision_no": receipt.revision_no,
            }

        if kind == "suite_update":
            suite_id = UUID(str(payload["suite_id"]))
            content = payload.get("content")
            if not isinstance(content, dict):
                raise IdentityError(ErrorCode.INPUT_INVALID, "Thiếu content hợp lệ cho suite_update")
            validate_content("suite", content)
            receipt = await self._revisions.promote_content(
                workspace_id=workspace_id,
                principal_id=principal_id,
                actor=actor,
                kind="suite",
                entity_id=suite_id,
                content=content,
            )
            return {
                "kind": kind,
                "suite_id": str(suite_id),
                "revision_id": str(receipt.revision_id),
                "revision_no": receipt.revision_no,
            }

        raise IdentityError(ErrorCode.INPUT_INVALID, f"Loại proposal '{kind}' không được hỗ trợ")

    async def _execute_builtin(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        actor: str,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> tuple[dict[str, Any], list[ChatMessagePart], str | None]:
        if tool_name == "list_workspace_resources":
            cases = await self._revisions.list_entities(
                workspace_id=workspace_id, principal_id=principal_id, kind="case", limit=50
            )
            reqs = await self._revisions.list_entities(
                workspace_id=workspace_id, principal_id=principal_id, kind="requirement", limit=50
            )
            suites = await self._revisions.list_entities(
                workspace_id=workspace_id, principal_id=principal_id, kind="suite", limit=50
            )
            async with self._factory() as session, session.begin():
                await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
                run_rows = (
                    await session.execute(
                        sa.select(tables.runs.c.id, tables.runs.c.status, tables.runs.c.verdict)
                        .where(tables.runs.c.workspace_id == workspace_id)
                        .order_by(tables.runs.c.created_at.desc())
                        .limit(20)
                    )
                ).all()
            return (
                {
                    "cases": [{"id": str(item.id), "logical_key": item.logical_key} for item in cases],
                    "requirements": [{"id": str(item.id), "logical_key": item.logical_key} for item in reqs],
                    "suites": [{"id": str(item.id), "logical_key": item.logical_key} for item in suites],
                    "runs": [{"id": str(row.id), "status": row.status, "verdict": row.verdict} for row in run_rows],
                },
                [],
                None,
            )

        if tool_name == "get_requirement":
            req_id = UUID(str(arguments["requirement_id"]))
            revs = await self._revisions.list_revisions(
                workspace_id=workspace_id, principal_id=principal_id, kind="requirement", entity_id=req_id
            )
            return (
                {
                    "requirement_id": str(req_id),
                    "revisions": [
                        {"revision_id": str(r.id), "revision_no": r.revision_no, "content": r.content} for r in revs
                    ],
                },
                [],
                None,
            )

        if tool_name == "get_case":
            case_id = UUID(str(arguments["case_id"]))
            draft = await self._revisions.get_draft(
                workspace_id=workspace_id, principal_id=principal_id, case_id=case_id
            )
            revs = await self._revisions.list_revisions(
                workspace_id=workspace_id, principal_id=principal_id, kind="case", entity_id=case_id
            )
            return (
                {
                    "case_id": str(case_id),
                    "draft": (
                        {"edit_version": draft.edit_version, "content": draft.content} if draft is not None else None
                    ),
                    "revisions": [
                        {"revision_id": str(r.id), "revision_no": r.revision_no, "content": r.content} for r in revs
                    ],
                },
                [],
                None,
            )

        if tool_name == "get_suite":
            suite_id = UUID(str(arguments["suite_id"]))
            revs = await self._revisions.list_revisions(
                workspace_id=workspace_id, principal_id=principal_id, kind="suite", entity_id=suite_id
            )
            return (
                {
                    "suite_id": str(suite_id),
                    "revisions": [
                        {"revision_id": str(r.id), "revision_no": r.revision_no, "content": r.content} for r in revs
                    ],
                },
                [],
                None,
            )

        if tool_name == "get_run_report":
            run_id = UUID(str(arguments["run_id"]))
            state = await self._read_model.run_state(
                workspace_id=workspace_id, principal_id=principal_id, run_id=run_id
            )
            if state is None:
                raise IdentityError(ErrorCode.NOT_FOUND, f"Không tìm thấy run '{run_id}'")
            result = {
                "run_id": str(state["run_id"]),
                "status": state["status"],
                "verdict": state["verdict"],
                "gate": state.get("gate"),
                "reasons": list(state.get("reasons", [])),
                "executions": [
                    {
                        "execution_id": str(ex["execution_id"]),
                        "status": ex["status"],
                        "verdict": ex["verdict"],
                    }
                    for ex in state.get("executions", [])
                ],
            }
            parts: list[ChatMessagePart] = []
            if state.get("verdict"):
                parts.append(
                    ChatMessagePart(
                        type="verdict_card",
                        data={
                            "run_id": str(run_id),
                            "status": state["status"],
                            "verdict": state["verdict"],
                            "gate": state.get("gate"),
                            "source": "verify",
                        },
                    )
                )
            return result, parts, None

        if tool_name == "compare_runs":
            baseline_id = UUID(str(arguments["baseline_run_id"]))
            candidate_id = UUID(str(arguments["candidate_run_id"]))
            report = await self._comparison.compare(
                workspace_id=workspace_id,
                principal_id=principal_id,
                baseline_run_id=baseline_id,
                candidate_run_id=candidate_id,
            )
            return {"comparison": report}, [], None

        if tool_name == "get_healing_candidates":
            run_id_raw = arguments.get("run_id")
            async with self._factory() as session, session.begin():
                await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
                stmt = (
                    sa.select(
                        tables.healing_records.c.id,
                        tables.healing_records.c.run_id,
                        tables.healing_records.c.status,
                        tables.healing_records.c.original_target,
                        tables.healing_records.c.healed_target,
                        tables.healing_records.c.reason,
                    )
                    .where(tables.healing_records.c.workspace_id == workspace_id)
                    .order_by(tables.healing_records.c.created_at.desc())
                    .limit(30)
                )
                if run_id_raw:
                    stmt = stmt.where(tables.healing_records.c.run_id == UUID(str(run_id_raw)))
                rows = (await session.execute(stmt)).all()
            return (
                {
                    "candidates": [
                        {
                            "id": str(row.id),
                            "run_id": str(row.run_id),
                            "status": row.status,
                            "original_target": row.original_target,
                            "healed_target": row.healed_target,
                            "reason": row.reason,
                        }
                        for row in rows
                    ]
                },
                [],
                None,
            )

        if tool_name == "read_artifact_excerpt":
            artifact_id = UUID(str(arguments["artifact_id"]))
            offset = max(0, int(arguments.get("offset", 0)))
            limit = min(8000, max(100, int(arguments.get("limit", 4000))))
            raw_bytes = await self._artifacts.open_bytes(
                workspace_id=workspace_id, principal_id=principal_id, artifact_id=artifact_id
            )
            text = raw_bytes.decode("utf-8", errors="replace")
            return (
                {
                    "artifact_id": str(artifact_id),
                    "total_chars": len(text),
                    "offset": offset,
                    "excerpt": text[offset : offset + limit],
                },
                [],
                None,
            )

        if tool_name == "load_skill":
            slug = str(arguments.get("slug") or "").strip().lower()
            custom_skills = await self._repo.list_skills(workspace_id=workspace_id, principal_id=principal_id)
            all_skills = merge_workspace_skills(custom_skills)
            matched = next((s for s in all_skills if s.slug == slug and s.enabled), None)
            if matched is None:
                raise IdentityError(ErrorCode.NOT_FOUND, f"Không tìm thấy skill '{slug}'")
            part = ChatMessagePart(
                type="skill_loaded",
                text=f"Đã nạp skill {matched.name} (`{matched.slug}`)",
                data={
                    "slug": matched.slug,
                    "name": matched.name,
                    "description": matched.description,
                    "allowed_tools": list(matched.allowed_tools),
                },
            )
            return (
                {
                    "slug": matched.slug,
                    "name": matched.name,
                    "allowed_tools": list(matched.allowed_tools),
                    "body_markdown": matched.body_markdown,
                },
                [part],
                matched.slug,
            )

        if tool_name == "propose_case_create":
            content = arguments.get("content") or arguments.get("case_document")
            logical_key = str(
                arguments.get("logical_key") or (content.get("logical_key") if isinstance(content, dict) else "") or ""
            ).strip()
            if not logical_key or not isinstance(content, dict):
                raise IdentityError(ErrorCode.INPUT_INVALID, "propose_case_create cần logical_key và content")
            compile_case_document(json.dumps(content))
            diff_text = _unified_diff({}, content, label=logical_key)
            proposal_id = str(uuid4())
            summary = f"Đề xuất tạo ca kiểm thử mới '{logical_key}'"
            proposal_data = {
                "proposal_id": proposal_id,
                "kind": "case_create",
                "logical_key": logical_key,
                "expected_edit_version": 0,
                "summary": summary,
                "diff": diff_text,
                "content": content,
                "status": "pending",
            }
            return (
                proposal_data,
                [ChatMessagePart(type="diff_proposal", text=summary, data=proposal_data)],
                None,
            )

        if tool_name == "propose_case_patch":
            case_id = UUID(str(arguments["case_id"]))
            content = arguments.get("content") or arguments.get("case_document")
            if not isinstance(content, dict):
                raise IdentityError(ErrorCode.INPUT_INVALID, "propose_case_patch cần content hợp lệ")
            compile_case_document(json.dumps(content))
            current_draft = await self._revisions.get_draft(
                workspace_id=workspace_id, principal_id=principal_id, case_id=case_id
            )
            current_content = current_draft.content if current_draft is not None else {}
            current_version = current_draft.edit_version if current_draft is not None else 0
            requested_version = arguments.get("expected_edit_version")
            if requested_version is not None and int(requested_version) != current_version:
                raise IdentityError(
                    ErrorCode.INPUT_INVALID,
                    f"edit_version không khớp: hiện tại là {current_version}, yêu cầu {requested_version}",
                )
            diff_text = _unified_diff(current_content, content, label=str(case_id))
            proposal_id = str(uuid4())
            summary = f"Đề xuất cập nhật ca kiểm thử {case_id} (edit_version={current_version})"
            proposal_data = {
                "proposal_id": proposal_id,
                "kind": "case_patch",
                "case_id": str(case_id),
                "expected_edit_version": current_version,
                "summary": summary,
                "diff": diff_text,
                "content": content,
                "status": "pending",
            }
            return (
                proposal_data,
                [ChatMessagePart(type="diff_proposal", text=summary, data=proposal_data)],
                None,
            )

        if tool_name == "propose_suite_update":
            suite_id = UUID(str(arguments["suite_id"]))
            content = arguments.get("content") or arguments.get("case_document")
            if not isinstance(content, dict):
                raise IdentityError(ErrorCode.INPUT_INVALID, "propose_suite_update cần content hợp lệ")
            validate_content("suite", content)
            revs = await self._revisions.list_revisions(
                workspace_id=workspace_id, principal_id=principal_id, kind="suite", entity_id=suite_id
            )
            prev_content = revs[0].content if revs else {}
            diff_text = _unified_diff(prev_content, content, label=str(suite_id))
            proposal_id = str(uuid4())
            summary = f"Đề xuất cập nhật bộ ca {suite_id}"
            proposal_data = {
                "proposal_id": proposal_id,
                "kind": "suite_update",
                "suite_id": str(suite_id),
                "summary": summary,
                "diff": diff_text,
                "content": content,
                "status": "pending",
            }
            return (
                proposal_data,
                [ChatMessagePart(type="diff_proposal", text=summary, data=proposal_data)],
                None,
            )

        if tool_name == "propose_promote_case":
            case_id = UUID(str(arguments["case_id"]))
            draft = await self._revisions.get_draft(
                workspace_id=workspace_id, principal_id=principal_id, case_id=case_id
            )
            if draft is None:
                raise IdentityError(ErrorCode.NOT_FOUND, "Chưa có draft để đề xuất promote")
            compile_case_document(json.dumps(draft.content))
            async with self._factory() as session, session.begin():
                await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
                link_count = (
                    await session.execute(
                        sa.select(sa.func.count())
                        .select_from(tables.case_source_links)
                        .where(
                            tables.case_source_links.c.workspace_id == workspace_id,
                            tables.case_source_links.c.case_id == case_id,
                        )
                    )
                ).scalar_one()
            has_inline_anchors = bool(draft.content.get("source_anchors") or draft.content.get("requirement_refs"))
            if int(link_count) == 0 and not has_inline_anchors:
                raise IdentityError(
                    ErrorCode.INPUT_INVALID,
                    "Ca kiểm thử chưa có source anchor hoặc requirement_refs; không thể đề xuất promote",
                )
            proposal_id = str(uuid4())
            summary = f"Đề xuất promote ca kiểm thử {case_id} (edit_version={draft.edit_version})"
            proposal_data = {
                "proposal_id": proposal_id,
                "kind": "promote_case",
                "case_id": str(case_id),
                "expected_edit_version": draft.edit_version,
                "summary": summary,
                "diff": f"Promote draft v{draft.edit_version} -> ready revision",
                "status": "pending",
            }
            return (
                proposal_data,
                [ChatMessagePart(type="diff_proposal", text=summary, data=proposal_data)],
                None,
            )

        if tool_name == "start_case_run":
            rev_id = UUID(str(arguments["case_revision_id"]))
            env_rev_id = (
                UUID(str(arguments["environment_revision_id"])) if arguments.get("environment_revision_id") else None
            )
            outcome = await self._runs.submit(
                SubmitRequest(
                    workspace_id=workspace_id,
                    principal_id=principal_id,
                    actor=actor,
                    idempotency_key=f"chat-case-{uuid4()}",
                    case_revision_ids=(rev_id,),
                    environment_revision_id=env_rev_id,
                )
            )
            card_data = {
                "run_id": str(outcome.run_id),
                "status": outcome.status,
                "blocked": outcome.blocked,
                "blocked_reasons": list(outcome.blocked_reasons),
                "planned_executions": outcome.planned_executions,
                "verdict": None,
                "source": "run_coordinator",
            }
            return (
                card_data,
                [ChatMessagePart(type="run_card", text=f"Đã khởi chạy run {outcome.run_id}", data=card_data)],
                None,
            )

        if tool_name == "start_suite_run":
            suite_rev_id = UUID(str(arguments["suite_revision_id"]))
            env_rev_id = (
                UUID(str(arguments["environment_revision_id"])) if arguments.get("environment_revision_id") else None
            )
            outcome = await self._runs.submit(
                SubmitRequest(
                    workspace_id=workspace_id,
                    principal_id=principal_id,
                    actor=actor,
                    idempotency_key=f"chat-suite-{uuid4()}",
                    suite_revision_id=suite_rev_id,
                    environment_revision_id=env_rev_id,
                )
            )
            card_data = {
                "run_id": str(outcome.run_id),
                "status": outcome.status,
                "blocked": outcome.blocked,
                "blocked_reasons": list(outcome.blocked_reasons),
                "planned_executions": outcome.planned_executions,
                "verdict": None,
                "source": "run_coordinator",
            }
            return (
                card_data,
                [ChatMessagePart(type="run_card", text=f"Đã khởi chạy bộ ca (run {outcome.run_id})", data=card_data)],
                None,
            )

        if tool_name == "start_adhoc_qa_run":
            content = arguments.get("content") or arguments.get("case_document")
            if not isinstance(content, dict):
                raise IdentityError(ErrorCode.INPUT_INVALID, "start_adhoc_qa_run cần content ca kiểm thử hợp lệ")
            compile_case_document(json.dumps(content))
            logical_key = f"adhoc-{uuid4().hex[:8]}"
            entity = await self._revisions.create_entity(
                workspace_id=workspace_id,
                principal_id=principal_id,
                kind="case",
                logical_key=logical_key,
            )
            env_rev_id = (
                UUID(str(arguments["environment_revision_id"])) if arguments.get("environment_revision_id") else None
            )
            outcome = await self._runs.submit_draft(
                DraftSubmitRequest(
                    workspace_id=workspace_id,
                    principal_id=principal_id,
                    actor=actor,
                    idempotency_key=f"chat-adhoc-{uuid4()}",
                    case_id=entity.id,
                    content=content,
                    environment_revision_id=env_rev_id,
                )
            )
            parts: list[ChatMessagePart] = []
            card_data: dict[str, Any] = {
                "run_id": str(outcome.run_id),
                "case_id": str(entity.id),
                "status": outcome.status,
                "blocked": outcome.blocked,
                "blocked_reasons": list(outcome.blocked_reasons),
                "planned_executions": outcome.planned_executions,
                "verdict": None,
                "source": "run_coordinator",
            }
            if self._adhoc_verify_hook is not None and not outcome.blocked:
                verified = await self._adhoc_verify_hook(workspace_id, principal_id, outcome.run_id, content)
                if verified is not None:
                    card_data["status"] = verified.get("status", card_data["status"])
                    card_data["verdict"] = verified.get("verdict")
                    parts.append(
                        ChatMessagePart(
                            type="verdict_card",
                            text=f"Verify kết luận: {verified.get('verdict')}",
                            data={
                                "run_id": str(outcome.run_id),
                                "verdict": verified.get("verdict"),
                                "gate": verified.get("gate"),
                                "source": "verify",
                            },
                        )
                    )
            parts.insert(
                0,
                ChatMessagePart(
                    type="run_card",
                    text=f"Đã khởi chạy kiểm thử ad-hoc (run {outcome.run_id})",
                    data=card_data,
                ),
            )
            return card_data, parts, None

        if tool_name == "cancel_active_run":
            run_id = UUID(str(arguments["run_id"]))
            reason = str(arguments.get("reason") or "Huỷ từ phiên chat")
            receipt = await self._runs.request_control(
                workspace_id=workspace_id,
                principal_id=principal_id,
                actor=actor,
                run_id=run_id,
                action=ControlAction.CANCEL,
                reason=reason,
            )
            return (
                {
                    "run_id": str(run_id),
                    "control_id": str(receipt.control_id),
                    "control_revision": receipt.control_revision,
                    "action": ControlAction.CANCEL.value,
                },
                [],
                None,
            )

        raise IdentityError(ErrorCode.NOT_FOUND, f"Công cụ '{tool_name}' chưa được hỗ trợ")


def _unified_diff(before: dict[str, Any], after: dict[str, Any], *, label: str) -> str:
    before_lines = json.dumps(before, ensure_ascii=False, indent=2, sort_keys=True).splitlines()
    after_lines = json.dumps(after, ensure_ascii=False, indent=2, sort_keys=True).splitlines()
    diff = list(
        difflib.unified_diff(
            before_lines,
            after_lines,
            fromfile=f"a/{label}.json",
            tofile=f"b/{label}.json",
            lineterm="",
        )
    )
    return "\n".join(diff) if diff else "(Không có thay đổi)"
