from __future__ import annotations

import asyncio
import contextlib
import json
import re
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from jsonschema import Draft202012Validator, FormatChecker

from agentqa.contracts.agent_runtime import (
    AgentBaseMode,
    PermissionEffect,
    ToolRiskLevel,
)
from agentqa.contracts.chat import (
    ApprovalDecision,
    ApprovalStatus,
    ChatAttachment,
    ChatMessagePart,
    ChatMessageRole,
    ChatMessageSpec,
    ChatSessionSpec,
    ChatSessionStatus,
    ChatStreamEvent,
    ContextPin,
    ContextWindowMeter,
    MentionKind,
    ToolApprovalSpec,
)
from agentqa.contracts.errors import AgentQAValidationError, ErrorCode
from agentqa.contracts.models import (
    GenerationRequest,
    MessagePurpose,
    OutputFormat,
)
from agentqa.contracts.ports import CallLedgerPort, GenerativeModelPort
from agentqa.contracts.runs import ControlAction
from agentqa.models.wire import ModelTransportError
from agentqa.platform.chat.commands import CommandExpander
from agentqa.platform.chat.compaction import CompactionResult, CompactionService, should_auto_compact
from agentqa.platform.chat.context import ContextAssembler, HydratedResource, merge_pins, parse_mentions
from agentqa.platform.chat.permissions import PermissionEvaluator
from agentqa.platform.chat.profiles import merge_workspace_profiles, resolve_profile
from agentqa.platform.chat.repository import AgentRuntimeRepository
from agentqa.platform.chat.skills import merge_workspace_skills
from agentqa.platform.chat.tools import ChatToolRuntime, ToolExecutionOutcome
from agentqa.platform.chat.usage import ChatUsage
from agentqa.platform.identity.models import IdentityError
from agentqa.platform.providers.resolver import ProviderResolver
from agentqa.platform.runs.service import RunService

JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


@dataclass
class TurnOutcome:
    session: ChatSessionSpec
    messages: list[ChatMessageSpec]
    pending_approval: ToolApprovalSpec | None = None
    meter: ContextWindowMeter | None = None
    compaction: CompactionResult | None = None
    warnings: list[str] = field(default_factory=list)


class ChatEventBus:
    def __init__(self, *, max_events_per_session: int = 500, max_sessions: int = 200) -> None:
        self._events: OrderedDict[UUID, list[ChatStreamEvent]] = OrderedDict()
        self._seq: dict[UUID, int] = {}
        self._subscribers: dict[UUID, set[asyncio.Queue[ChatStreamEvent]]] = {}
        self._max_events_per_session = max_events_per_session
        self._max_sessions = max_sessions

    def publish(self, session_id: UUID, event_type: str, payload: dict[str, Any]) -> ChatStreamEvent:
        if session_id not in self._events and len(self._events) >= self._max_sessions:
            oldest_id, _ = self._events.popitem(last=False)
            self._seq.pop(oldest_id, None)
            self._subscribers.pop(oldest_id, None)
        bucket = self._events.setdefault(session_id, [])
        self._events.move_to_end(session_id)
        seq = self._seq.get(session_id, 0) + 1
        self._seq[session_id] = seq
        event = ChatStreamEvent(
            seq=seq,
            event_type=event_type,
            session_id=session_id,
            payload=payload,
            created_at=datetime.now(UTC),
        )
        bucket.append(event)
        if len(bucket) > self._max_events_per_session:
            del bucket[: len(bucket) - self._max_events_per_session]
        for queue in list(self._subscribers.get(session_id, ())):
            if queue.full():
                with contextlib.suppress(asyncio.QueueEmpty):
                    queue.get_nowait()
            queue.put_nowait(event)
        return event

    def list_after(self, session_id: UUID, after_seq: int = 0) -> list[ChatStreamEvent]:
        bucket = self._events.get(session_id, [])
        return [item for item in bucket if item.seq > after_seq]

    def subscribe(self, session_id: UUID) -> asyncio.Queue[ChatStreamEvent]:
        queue: asyncio.Queue[ChatStreamEvent] = asyncio.Queue(maxsize=256)
        self._subscribers.setdefault(session_id, set()).add(queue)
        return queue

    def unsubscribe(self, session_id: UUID, queue: asyncio.Queue[ChatStreamEvent]) -> None:
        subs = self._subscribers.get(session_id)
        if subs is not None:
            subs.discard(queue)
            if not subs:
                self._subscribers.pop(session_id, None)


class ChatOrchestrator:
    def __init__(
        self,
        *,
        repository: AgentRuntimeRepository,
        tools: ChatToolRuntime,
        runs: RunService,
        provider_resolver: ProviderResolver,
        default_model: GenerativeModelPort | None = None,
        ledger: CallLedgerPort | None = None,
        max_turns: int = 6,
    ) -> None:
        self._repo = repository
        self._tools = tools
        self._runs = runs
        self._provider_resolver = provider_resolver
        self._default_model = default_model
        self._ledger = ledger
        self._max_turns = max_turns
        self._permissions = PermissionEvaluator()
        self._assembler = ContextAssembler()
        self._compactor = CompactionService()
        self._expander = CommandExpander()
        self._events = ChatEventBus()
        self._cancelled: set[UUID] = set()
        self._pending_models: dict[UUID, asyncio.Task] = {}
        self._model_timeout = 120.0
        self._active_turns: set[UUID] = set()

    @property
    def events(self) -> ChatEventBus:
        return self._events

    async def create_session(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        title: str | None = None,
        profile_slug: str | None = None,
        llm_connection_id: UUID | None = None,
        llm_model_id: str | None = None,
        decision_connection_id: UUID | None = None,
        decision_model_id: str | None = None,
        pinned_context: list[ContextPin] | None = None,
    ) -> ChatSessionSpec:
        settings = await self._repo.get_settings(workspace_id=workspace_id, principal_id=principal_id)
        custom_profiles = await self._repo.list_profiles(workspace_id=workspace_id, principal_id=principal_id)
        profiles = merge_workspace_profiles(custom_profiles)
        resolved = resolve_profile(profiles, profile_slug=profile_slug or settings.default_profile_slug)
        resolved_conn_id = llm_connection_id or resolved.preferred_llm_connection_id
        resolved_model_id = llm_model_id or resolved.preferred_llm_model_id
        resolved_decision_conn_id = decision_connection_id
        resolved_decision_model_id = decision_model_id
        if (resolved_conn_id is None or resolved_decision_conn_id is None) and (
            self._provider_resolver._service is not None
        ):
            binding = await self._provider_resolver._service.get_bindings(
                workspace_id=workspace_id,
                principal_id=principal_id,
            )
            if resolved_conn_id is None and binding.llm_connection_id is not None:
                resolved_conn_id = binding.llm_connection_id
                resolved_model_id = resolved_model_id or binding.llm_model_id
            if resolved_decision_conn_id is None and binding.decision_connection_id is not None:
                resolved_decision_conn_id = binding.decision_connection_id
                resolved_decision_model_id = resolved_decision_model_id or binding.decision_model_id
        session = await self._repo.create_session(
            workspace_id=workspace_id,
            principal_id=principal_id,
            title=(title or "Phiên chat mới").strip(),
            profile_id=resolved.profile_id if not resolved.is_builtin else None,
            profile_slug=resolved.slug,
            mode=resolved.base_mode,
            llm_connection_id=resolved_conn_id,
            llm_model_id=resolved_model_id,
            decision_connection_id=resolved_decision_conn_id,
            decision_model_id=resolved_decision_model_id,
            pinned_context=pinned_context or [],
            active_skills=list(resolved.default_skills),
        )
        self._events.publish(
            session.session_id, "session.created", {"title": session.title, "mode": session.mode.value}
        )
        return session

    async def cancel_session(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        actor: str,
        session_id: UUID,
        active_run_id: UUID | None = None,
    ) -> ChatSessionSpec:
        await self._repo.get_session(workspace_id=workspace_id, principal_id=principal_id, session_id=session_id)
        self._cancelled.add(session_id)
        if task := self._pending_models.get(session_id):
            task.cancel()
        if active_run_id is not None:
            await self._runs.request_control(
                workspace_id=workspace_id,
                principal_id=principal_id,
                actor=actor,
                run_id=active_run_id,
                action=ControlAction.CANCEL,
                reason="Huỷ từ nút Stop trong Chat",
            )
        updated = await self._repo.update_session(
            workspace_id=workspace_id,
            principal_id=principal_id,
            session_id=session_id,
            status=ChatSessionStatus.CANCELLED,
        )
        self._events.publish(
            session_id,
            "session.cancelled",
            {"run_id": str(active_run_id) if active_run_id else None},
        )
        return updated

    async def compact_session(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        session_id: UUID,
        keep_recent: int = 2,
    ) -> tuple[ChatSessionSpec, CompactionResult, ChatMessageSpec]:
        session = await self._repo.get_session(
            workspace_id=workspace_id, principal_id=principal_id, session_id=session_id
        )
        messages = await self._repo.list_messages(
            workspace_id=workspace_id, principal_id=principal_id, session_id=session_id
        )
        usage = ChatUsage(self._ledger)
        model = await self._resolve_model_optional(
            usage=usage,
            workspace_id=workspace_id,
            principal_id=principal_id,
            session=session,
        )
        try:
            async with asyncio.timeout(self._model_timeout):
                result = await self._compactor.compact(
                    session=session,
                    messages=messages,
                    model=model,
                    ledger=usage,
                    keep_recent=keep_recent,
                )
        except TimeoutError:
            raise ModelTransportError(
                ErrorCode.PROVIDER_TIMEOUT, "Nén hội thoại quá thời hạn. Lịch sử vẫn được giữ nguyên."
            ) from None
        updated = await self._repo.update_session(
            workspace_id=workspace_id,
            principal_id=principal_id,
            session_id=session_id,
            compacted_summary=result.summary,
            compacted_up_to_seq=result.compacted_up_to_seq,
            context_tokens_used=result.tokens_after,
        )
        marker_msg = await self._repo.append_message(
            workspace_id=workspace_id,
            principal_id=principal_id,
            session_id=session_id,
            role=ChatMessageRole.SYSTEM,
            parts=[
                ChatMessagePart(
                    type="compaction_marker",
                    text=f"Đã nén lịch sử đến seq #{result.compacted_up_to_seq}",
                    data={
                        "compacted_up_to_seq": result.compacted_up_to_seq,
                        "tokens_before": result.tokens_before,
                        "tokens_after": result.tokens_after,
                        "preserved_run_ids": result.preserved_run_ids,
                        "preserved_verdicts": result.preserved_verdicts,
                        "preserved_diffs": result.preserved_diffs,
                        "preserved_pins": result.preserved_pins,
                    },
                )
            ],
            model_call_id=result.model_call_id,
        )
        self._events.publish(
            session_id,
            "compaction.completed",
            {
                "compacted_up_to_seq": result.compacted_up_to_seq,
                "tokens_before": result.tokens_before,
                "tokens_after": result.tokens_after,
            },
        )
        return updated, result, marker_msg

    async def send_message(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        actor: str,
        session_id: UUID,
        content: str,
        message_id: UUID | None = None,
        attachments: list[ChatAttachment] | None = None,
        pins: list[ContextPin] | None = None,
        reasoning_variant: str | None = None,
    ) -> TurnOutcome:
        if session_id in self._active_turns:
            raise IdentityError(ErrorCode.INPUT_INVALID, "Phiên đang xử lý một lượt khác.")
        self._active_turns.add(session_id)
        try:
            return await self._send_message(
                workspace_id=workspace_id,
                principal_id=principal_id,
                actor=actor,
                session_id=session_id,
                content=content,
                message_id=message_id,
                attachments=attachments,
                pins=pins,
                reasoning_variant=reasoning_variant,
            )
        finally:
            self._active_turns.discard(session_id)

    async def _send_message(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        actor: str,
        session_id: UUID,
        content: str,
        message_id: UUID | None = None,
        attachments: list[ChatAttachment] | None = None,
        pins: list[ContextPin] | None = None,
        reasoning_variant: str | None = None,
    ) -> TurnOutcome:
        session = await self._repo.get_session(
            workspace_id=workspace_id, principal_id=principal_id, session_id=session_id
        )
        if session.status is ChatSessionStatus.WAITING_APPROVAL:
            raise IdentityError(ErrorCode.INPUT_INVALID, "Hãy duyệt hoặc từ chối công cụ trước khi gửi tin mới.")
        self._cancelled.discard(session_id)
        custom_commands = await self._repo.list_commands(workspace_id=workspace_id, principal_id=principal_id)
        expansion = self._expander.expand(content, custom_commands=custom_commands)

        if expansion.action == "clear":
            await self._repo.clear_session_messages(
                workspace_id=workspace_id, principal_id=principal_id, session_id=session_id
            )
            cleared = await self._repo.get_session(
                workspace_id=workspace_id, principal_id=principal_id, session_id=session_id
            )
            self._events.publish(session_id, "session.cleared", {})
            return TurnOutcome(session=cleared, messages=[])

        if expansion.action == "compact":
            updated, comp_result, marker = await self.compact_session(
                workspace_id=workspace_id, principal_id=principal_id, session_id=session_id
            )
            return TurnOutcome(session=updated, messages=[marker], compaction=comp_result)

        if expansion.target_profile_slug:
            custom_profiles = await self._repo.list_profiles(workspace_id=workspace_id, principal_id=principal_id)
            profile = resolve_profile(
                merge_workspace_profiles(custom_profiles),
                profile_slug=expansion.target_profile_slug,
            )
            session = await self._repo.update_session(
                workspace_id=workspace_id,
                principal_id=principal_id,
                session_id=session_id,
                profile_id=profile.profile_id if not profile.is_builtin else None,
                profile_slug=profile.slug,
                mode=profile.base_mode,
            )
            self._events.publish(
                session_id,
                "profile.switched",
                {"profile_slug": profile.slug, "mode": profile.base_mode.value},
            )
            if expansion.action == "switch_profile" and not expansion.expanded_text:
                sys_msg = await self._repo.append_message(
                    workspace_id=workspace_id,
                    principal_id=principal_id,
                    session_id=session_id,
                    role=ChatMessageRole.SYSTEM,
                    parts=[
                        ChatMessagePart(
                            type="text",
                            text=f"Đã chuyển sang chế độ {profile.name} ({profile.base_mode.value}).",
                        )
                    ],
                )
                return TurnOutcome(session=session, messages=[sys_msg])

        effective_text = expansion.expanded_text if expansion.action != "none" else content
        extra_skills: list[str] = []
        if expansion.action == "load_skill" and expansion.target_skill_slug:
            extra_skills.append(expansion.target_skill_slug)

        mentions = parse_mentions(effective_text)
        for kind, ref_id in mentions:
            if kind is MentionKind.SKILL and ref_id not in extra_skills:
                extra_skills.append(ref_id.lower())

        merged_pins = merge_pins(session.pinned_context, pins or [])
        merged_skills = list(dict.fromkeys([*session.active_skills, *extra_skills]))
        if merged_pins != session.pinned_context or merged_skills != session.active_skills:
            session = await self._repo.update_session(
                workspace_id=workspace_id,
                principal_id=principal_id,
                session_id=session_id,
                pinned_context=merged_pins,
                active_skills=merged_skills,
            )

        user_parts: list[ChatMessagePart] = [ChatMessagePart(type="text", text=effective_text or content)]
        for kind, ref_id in mentions:
            user_parts.append(ChatMessagePart(type="context_chip", data={"kind": kind.value, "ref_id": ref_id}))
        for att in attachments or []:
            user_parts.append(ChatMessagePart(type="attachment", data=att.model_dump(mode="json")))

        user_msg = await self._repo.append_message(
            workspace_id=workspace_id,
            principal_id=principal_id,
            session_id=session_id,
            role=ChatMessageRole.USER,
            parts=user_parts,
            message_id=message_id,
        )
        self._events.publish(
            session_id,
            "message.created",
            {"message_id": str(user_msg.message_id), "seq": user_msg.seq, "role": "user"},
        )

        if expansion.action == "load_skill" and not effective_text:
            custom_skills = await self._repo.list_skills(workspace_id=workspace_id, principal_id=principal_id)
            all_skills = merge_workspace_skills(custom_skills)
            matched = next((s for s in all_skills if s.slug == expansion.target_skill_slug), None)
            notice = (
                f"Đã nạp skill '{matched.name}' (`{matched.slug}`)."
                if matched
                else f"Không tìm thấy skill '{expansion.target_skill_slug}'."
            )
            sys_msg = await self._repo.append_message(
                workspace_id=workspace_id,
                principal_id=principal_id,
                session_id=session_id,
                role=ChatMessageRole.SYSTEM,
                parts=[ChatMessagePart(type="skill_loaded" if matched else "error", text=notice)],
            )
            return TurnOutcome(session=session, messages=[user_msg, sys_msg])

        return await self._run_agent_loop(
            workspace_id=workspace_id,
            principal_id=principal_id,
            actor=actor,
            session=session,
            initial_messages=[user_msg],
            attachments=attachments or [],
            mentions=mentions,
            reasoning_variant=reasoning_variant,
        )

    async def decide_approval(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        actor: str,
        session_id: UUID,
        approval_id: UUID,
        decision: ApprovalDecision,
    ) -> TurnOutcome:
        if session_id in self._active_turns:
            raise IdentityError(ErrorCode.INPUT_INVALID, "Phiên đang xử lý một lượt khác.")
        self._active_turns.add(session_id)
        try:
            return await self._decide_approval(
                workspace_id=workspace_id,
                principal_id=principal_id,
                actor=actor,
                session_id=session_id,
                approval_id=approval_id,
                decision=decision,
            )
        finally:
            self._active_turns.discard(session_id)

    async def _decide_approval(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        actor: str,
        session_id: UUID,
        approval_id: UUID,
        decision: ApprovalDecision,
    ) -> TurnOutcome:
        approval = await self._repo.get_approval(
            workspace_id=workspace_id,
            principal_id=principal_id,
            session_id=session_id,
            approval_id=approval_id,
        )
        if approval.status is not ApprovalStatus.PENDING:
            raise IdentityError(ErrorCode.INPUT_INVALID, "Yêu cầu phê duyệt đã được xử lý trước đó")

        session = await self._repo.get_session(
            workspace_id=workspace_id, principal_id=principal_id, session_id=session_id
        )
        if decision is not ApprovalDecision.REJECTED:
            if session.status is not ChatSessionStatus.WAITING_APPROVAL:
                raise IdentityError(ErrorCode.PERMISSION_DENIED, "Phiên không còn chờ duyệt công cụ")
            settings = await self._repo.get_settings(workspace_id=workspace_id, principal_id=principal_id)
            profiles = await self._repo.list_profiles(workspace_id=workspace_id, principal_id=principal_id)
            profile = resolve_profile(
                merge_workspace_profiles(profiles), profile_id=session.profile_id, profile_slug=session.profile_slug
            )
            risk, source = self._tools.resolve_tool_meta(approval.tool_name)
            permission = self._permissions.evaluate(
                tool_name=approval.tool_name,
                risk_level=risk,
                tool_source=source,
                base_mode=session.mode,
                session_overrides=session.permission_overrides,
                profile_overrides=profile.permission_overrides,
                workspace_rules=settings.permission_rules,
                profile_allowed_tools=profile.allowed_tools,
            )
            if (
                permission.effect is PermissionEffect.DENY
                or risk != approval.risk_level
                or source != approval.tool_source
            ):
                raise IdentityError(ErrorCode.PERMISSION_DENIED, "Quyền công cụ đã thay đổi. Hãy từ chối yêu cầu cũ.")
        new_status = ApprovalStatus(decision.value)
        decided = await self._repo.decide_approval(
            workspace_id=workspace_id,
            principal_id=principal_id,
            session_id=session_id,
            approval_id=approval_id,
            status=new_status,
        )
        self._events.publish(
            session_id,
            "approval.decided",
            {
                "approval_id": str(decided.approval_id),
                "tool_name": decided.tool_name,
                "status": decided.status.value,
            },
        )

        session = await self._repo.get_session(
            workspace_id=workspace_id, principal_id=principal_id, session_id=session_id
        )
        if decision is ApprovalDecision.APPROVED_SESSION:
            overrides = dict(session.permission_overrides)
            overrides[decided.tool_name] = PermissionEffect.ALLOW
            session = await self._repo.update_session(
                workspace_id=workspace_id,
                principal_id=principal_id,
                session_id=session_id,
                permission_overrides=overrides,
            )

        if decision is ApprovalDecision.REJECTED:
            rejected_msg = await self._repo.append_message(
                workspace_id=workspace_id,
                principal_id=principal_id,
                session_id=session_id,
                role=ChatMessageRole.ASSISTANT,
                parts=[
                    ChatMessagePart(
                        type="tool_result",
                        text=f"Người dùng đã từ chối thực thi công cụ '{decided.tool_name}'.",
                        data={
                            "tool_call_id": decided.tool_call_id,
                            "tool_name": decided.tool_name,
                            "status": "rejected",
                        },
                    )
                ],
            )
            session = await self._repo.update_session(
                workspace_id=workspace_id,
                principal_id=principal_id,
                session_id=session_id,
                status=ChatSessionStatus.IDLE,
            )
            self._events.publish(session_id, "turn.completed", {"status": "idle"})
            return TurnOutcome(session=session, messages=[rejected_msg])

        self._events.publish(
            session_id,
            "tool.started",
            {
                "tool_call_id": decided.tool_call_id,
                "tool_name": decided.tool_name,
                "tool_source": decided.tool_source.value,
                "risk_level": decided.risk_level.value,
                "arguments": dict(decided.arguments_preview),
            },
        )
        try:
            outcome = await self._tools.execute(
                workspace_id=workspace_id,
                principal_id=principal_id,
                actor=actor,
                tool_name=decided.tool_name,
                arguments=dict(decided.arguments_preview),
                decision_connection_id=session.decision_connection_id,
                decision_model_id=session.decision_model_id,
            )
        except (
            IdentityError,
            ModelTransportError,
            AgentQAValidationError,
            TypeError,
            ValueError,
            RuntimeError,
            KeyError,
        ) as exc:
            message = (
                exc.message
                if isinstance(exc, IdentityError)
                else "Công cụ không hoàn thành. Kiểm tra trạng thái trước khi thử lại."
            )
            outcome = ToolExecutionOutcome(
                tool_name=decided.tool_name,
                tool_source=decided.tool_source,
                risk_level=decided.risk_level,
                ok=False,
                preview_text=message,
                raw_result={"ok": False, "error": message},
            )
        tool_parts = self._build_tool_result_parts(decided.tool_call_id, outcome)
        tool_msg = await self._repo.append_message(
            workspace_id=workspace_id,
            principal_id=principal_id,
            session_id=session_id,
            role=ChatMessageRole.ASSISTANT,
            parts=tool_parts,
        )
        self._events.publish(
            session_id,
            "tool.completed",
            {
                "tool_call_id": decided.tool_call_id,
                "tool_name": decided.tool_name,
                "ok": outcome.ok,
                "preview": outcome.preview_text[:1200],
                "arguments": dict(decided.arguments_preview),
                "truncated": outcome.truncated,
                "artifact_id": str(outcome.artifact_id) if outcome.artifact_id else None,
                "artifact_ref": outcome.artifact_ref,
            },
        )
        self._events.publish(
            session_id,
            "message.created",
            {"message_id": str(tool_msg.message_id), "seq": tool_msg.seq, "role": "assistant"},
        )
        if outcome.loaded_skill_slug and outcome.loaded_skill_slug not in session.active_skills:
            session = await self._repo.update_session(
                workspace_id=workspace_id,
                principal_id=principal_id,
                session_id=session_id,
                active_skills=[*session.active_skills, outcome.loaded_skill_slug],
            )

        return await self._run_agent_loop(
            workspace_id=workspace_id,
            principal_id=principal_id,
            actor=actor,
            session=session,
            initial_messages=[tool_msg],
            attachments=[],
            mentions=[],
        )

    async def _run_agent_loop(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        actor: str,
        session: ChatSessionSpec,
        initial_messages: list[ChatMessageSpec],
        attachments: list[ChatAttachment],
        mentions: list[tuple[MentionKind, str]],
        reasoning_variant: str | None = None,
    ) -> TurnOutcome:
        try:
            return await self._run_agent_loop_inner(
                workspace_id=workspace_id,
                principal_id=principal_id,
                actor=actor,
                session=session,
                initial_messages=initial_messages,
                attachments=attachments,
                mentions=mentions,
                reasoning_variant=reasoning_variant,
            )
        except Exception:
            await self._repo.update_session(
                workspace_id=workspace_id,
                principal_id=principal_id,
                session_id=session.session_id,
                status=ChatSessionStatus.ERROR,
            )
            self._events.publish(session.session_id, "turn.failed", {"status": "error"})
            raise

    async def _run_agent_loop_inner(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        actor: str,
        session: ChatSessionSpec,
        initial_messages: list[ChatMessageSpec],
        attachments: list[ChatAttachment],
        mentions: list[tuple[MentionKind, str]],
        reasoning_variant: str | None = None,
    ) -> TurnOutcome:
        session = await self._repo.update_session(
            workspace_id=workspace_id,
            principal_id=principal_id,
            session_id=session.session_id,
            status=ChatSessionStatus.RUNNING,
        )
        produced = list(initial_messages)
        settings = await self._repo.get_settings(workspace_id=workspace_id, principal_id=principal_id)
        custom_profiles = await self._repo.list_profiles(workspace_id=workspace_id, principal_id=principal_id)
        profile = resolve_profile(
            merge_workspace_profiles(custom_profiles),
            profile_id=session.profile_id,
            profile_slug=session.profile_slug,
        )
        custom_skills = await self._repo.list_skills(workspace_id=workspace_id, principal_id=principal_id)
        available_skills = merge_workspace_skills(custom_skills)
        raw_tools = await self._tools.list_tool_schemas(workspace_id=workspace_id, principal_id=principal_id)
        allowed_set = set(profile.allowed_tools) if profile.allowed_tools else None
        available_tools = []
        for tool_schema in raw_tools:
            if allowed_set is not None and "*" not in allowed_set and tool_schema.name not in allowed_set:
                continue
            if session.mode is AgentBaseMode.PLAN:
                risk, _ = self._tools.resolve_tool_meta(tool_schema.name)
                if risk is not ToolRiskLevel.READ:
                    continue
            available_tools.append(tool_schema)
        readable = set()
        for schema in available_tools:
            risk, source = self._tools.resolve_tool_meta(schema.name)
            if (
                risk == ToolRiskLevel.READ
                and self._permissions.evaluate(
                    tool_name=schema.name,
                    risk_level=risk,
                    tool_source=source,
                    base_mode=session.mode,
                    session_overrides=session.permission_overrides,
                    profile_overrides=profile.permission_overrides,
                    workspace_rules=settings.permission_rules,
                    profile_allowed_tools=profile.allowed_tools,
                ).effect
                == PermissionEffect.ALLOW
            ):
                readable.add(schema.name)
        hydrated = await self._hydrate_mentions(
            workspace_id=workspace_id, principal_id=principal_id, mentions=mentions, readable=readable
        )
        submitted = {
            part.data.get("tool_name")
            for message in produced
            for part in message.parts
            if part.type == "tool_result"
            and part.data.get("ok")
            and (
                str(part.data.get("tool_name")).startswith("start_")
                or part.data.get("tool_name") == "propose_test_cases"
            )
        }
        usage = ChatUsage(self._ledger)
        model = await self._resolve_model_required(
            usage=usage, workspace_id=workspace_id, principal_id=principal_id, session=session
        )

        compaction_result: CompactionResult | None = None
        last_meter: ContextWindowMeter | None = None
        warnings: list[str] = []

        schemas = {t.name: t.parameters for t in raw_tools}
        attempted = set()
        for _turn in range(self._max_turns):
            if session.session_id in self._cancelled:
                session = await self._repo.update_session(
                    workspace_id=workspace_id,
                    principal_id=principal_id,
                    session_id=session.session_id,
                    status=ChatSessionStatus.CANCELLED,
                )
                return TurnOutcome(session=session, messages=produced, meter=last_meter, warnings=warnings)

            history = await self._repo.list_messages(
                workspace_id=workspace_id, principal_id=principal_id, session_id=session.session_id
            )
            assembled = self._assembler.assemble(
                session=session,
                settings=settings,
                profile=profile,
                available_skills=available_skills,
                history=history,
                hydrated_resources=hydrated,
                attachments=attachments,
                available_tools=available_tools,
            )
            last_meter = assembled.meter
            warnings.extend(assembled.warnings)

            if should_auto_compact(assembled.meter, settings.compaction_threshold_pct) and len(history) > 2:
                session, compaction_result, marker = await self.compact_session(
                    workspace_id=workspace_id,
                    principal_id=principal_id,
                    session_id=session.session_id,
                )
                produced.append(marker)
                history = await self._repo.list_messages(
                    workspace_id=workspace_id, principal_id=principal_id, session_id=session.session_id
                )
                assembled = self._assembler.assemble(
                    session=session,
                    settings=settings,
                    profile=profile,
                    available_skills=available_skills,
                    history=history,
                    hydrated_resources=hydrated,
                    attachments=attachments,
                    available_tools=available_tools,
                )
                last_meter = assembled.meter

            session = await self._repo.update_session(
                workspace_id=workspace_id,
                principal_id=principal_id,
                session_id=session.session_id,
                context_tokens_used=assembled.meter.tokens_used,
                context_tokens_limit=assembled.meter.tokens_limit,
            )

            turn_no = _turn + 1
            self._events.publish(
                session.session_id,
                "agent.thinking",
                {
                    "turn": turn_no,
                    "status": "thinking",
                    "label": f"Đang suy luận (bước {turn_no})…",
                },
            )
            started_at = datetime.now(UTC)
            request = GenerationRequest(
                purpose=MessagePurpose.CHAT,
                schema_name="chat_turn",
                schema_version="1",
                prompt_ref=f"chat:{session.session_id}",
                output_format=OutputFormat.TEXT,
                reasoning_variant=reasoning_variant,
                tools=[tool for tool in available_tools if tool.name not in submitted],
                messages=assembled.messages,
            )
            stream_fn = getattr(model, "generate_stream", None)
            if callable(stream_fn):

                def _on_delta(
                    kind: str,
                    delta: str,
                    *,
                    sid: UUID = session.session_id,
                    turn_index: int = turn_no,
                ) -> None:
                    ev_type = "agent.reasoning_delta" if kind == "reasoning" else "agent.text_delta"
                    self._events.publish(sid, ev_type, {"turn": turn_index, "delta": delta})

                call = stream_fn(request, on_delta=_on_delta)
            else:
                call = model.generate(request)
            sid = session.session_id
            task = asyncio.create_task(call)
            self._pending_models[sid] = task
            if sid in self._cancelled:
                task.cancel()
            try:
                result = await asyncio.wait_for(task, timeout=self._model_timeout)
            except TimeoutError:
                raise ModelTransportError(
                    ErrorCode.PROVIDER_TIMEOUT, "Mô hình không phản hồi đúng hạn. Tin đã được lưu."
                ) from None
            except asyncio.CancelledError:
                if sid not in self._cancelled:
                    raise
            finally:
                self._pending_models.pop(sid, None)
            if sid in self._cancelled:
                return TurnOutcome(
                    session=session.model_copy(update={"status": ChatSessionStatus.CANCELLED}),
                    messages=produced,
                    meter=last_meter,
                )

            ended_at = datetime.now(UTC)
            duration_ms = max(0, int((ended_at - started_at).total_seconds() * 1000))
            reasoning_parts: list[ChatMessagePart] = []
            if result.reasoning_text and result.reasoning_text.strip():
                cleaned_reasoning = result.reasoning_text.strip()
                reasoning_parts.append(
                    ChatMessagePart(
                        type="reasoning",
                        text=cleaned_reasoning,
                        data={"duration_ms": duration_ms, "turn": turn_no},
                    )
                )
                self._events.publish(
                    session.session_id,
                    "agent.reasoning",
                    {
                        "turn": turn_no,
                        "text": cleaned_reasoning,
                        "duration_ms": duration_ms,
                    },
                )

            call_id = usage.finish(result, MessagePurpose.CHAT, session.session_id, started_at, ended_at)

            usage_snapshot = result.usage.model_dump(mode="json") if result.usage is not None else None
            pending_tool_calls: list[tuple[str, str, dict[str, Any]]] = (
                [(tc.call_id, tc.name, dict(tc.arguments)) for tc in result.tool_calls]
                if result.tool_calls
                else (
                    [extracted]
                    if (extracted := _extract_tool_call(result.raw_text, result.structured)) is not None
                    else []
                )
            )
            if not pending_tool_calls:
                assistant_text = (result.raw_text or "").strip() or "Đã hoàn tất xử lý."
                assistant_msg = await self._repo.append_message(
                    workspace_id=workspace_id,
                    principal_id=principal_id,
                    session_id=session.session_id,
                    role=ChatMessageRole.ASSISTANT,
                    parts=[*reasoning_parts, ChatMessagePart(type="text", text=assistant_text)],
                    model_call_id=call_id,
                    usage_snapshot=usage_snapshot,
                )
                produced.append(assistant_msg)
                self._events.publish(
                    session.session_id,
                    "message.delta",
                    {"message_id": str(assistant_msg.message_id), "seq": assistant_msg.seq, "text": assistant_text},
                )
                session = await self._repo.update_session(
                    workspace_id=workspace_id,
                    principal_id=principal_id,
                    session_id=session.session_id,
                    status=ChatSessionStatus.IDLE,
                )
                self._events.publish(session.session_id, "turn.completed", {"status": "idle"})
                return TurnOutcome(
                    session=session,
                    messages=produced,
                    meter=last_meter,
                    compaction=compaction_result,
                    warnings=warnings,
                )

            repeated_only = True
            for call_idx, (tool_call_id, tool_name, tool_args) in enumerate(pending_tool_calls):
                if session.session_id in self._cancelled:
                    return TurnOutcome(
                        session=session.model_copy(update={"status": ChatSessionStatus.CANCELLED}), messages=produced
                    )
                key = (tool_name, json.dumps(tool_args, sort_keys=True))
                if tool_name in submitted or key in attempted:
                    warnings.append("Đã xử lý, bỏ qua yêu cầu lặp trong cùng lượt Chat.")
                    continue
                attempted.add(key)
                repeated_only = False
                turn_reasoning_parts = reasoning_parts if call_idx == 0 else []
                try:
                    risk_level, tool_source = self._tools.resolve_tool_meta(tool_name)
                except IdentityError as err:
                    err_msg = await self._repo.append_message(
                        workspace_id=workspace_id,
                        principal_id=principal_id,
                        session_id=session.session_id,
                        role=ChatMessageRole.ASSISTANT,
                        parts=[*turn_reasoning_parts, ChatMessagePart(type="error", text=err.message)],
                        model_call_id=call_id,
                    )
                    produced.append(err_msg)
                    continue

                decision = self._permissions.evaluate(
                    tool_name=tool_name,
                    risk_level=risk_level,
                    tool_source=tool_source,
                    base_mode=session.mode,
                    session_overrides=session.permission_overrides,
                    profile_overrides=profile.permission_overrides,
                    workspace_rules=settings.permission_rules,
                    profile_allowed_tools=profile.allowed_tools,
                )

                call_part = ChatMessagePart(
                    type="tool_call",
                    text=f"Gọi công cụ `{tool_name}`",
                    data={
                        "tool_call_id": tool_call_id,
                        "tool_name": tool_name,
                        "tool_source": tool_source.value,
                        "risk_level": risk_level.value,
                        "arguments": tool_args,
                        "permission": decision.effect.value,
                    },
                )

                if decision.effect is PermissionEffect.DENY:
                    denied_msg = await self._repo.append_message(
                        workspace_id=workspace_id,
                        principal_id=principal_id,
                        session_id=session.session_id,
                        role=ChatMessageRole.ASSISTANT,
                        parts=[
                            *turn_reasoning_parts,
                            call_part,
                            ChatMessagePart(
                                type="error",
                                text=decision.reason,
                                data={
                                    "tool_call_id": tool_call_id,
                                    "tool_name": tool_name,
                                    "matched_rule": decision.matched_rule,
                                    "status": "denied",
                                },
                            ),
                        ],
                        model_call_id=call_id,
                        usage_snapshot=usage_snapshot,
                    )
                    produced.append(denied_msg)
                    self._events.publish(
                        session.session_id,
                        "tool.denied",
                        {
                            "tool_call_id": tool_call_id,
                            "tool_name": tool_name,
                            "reason": decision.reason,
                            "arguments": tool_args,
                        },
                    )
                    continue

                schema = schemas.get(tool_name)
                if schema is None or (
                    tool_source.value == "builtin"
                    and not Draft202012Validator(schema, format_checker=FormatChecker()).is_valid(tool_args)
                ):
                    msg = await self._repo.append_message(
                        workspace_id=workspace_id,
                        principal_id=principal_id,
                        session_id=session.session_id,
                        role=ChatMessageRole.ASSISTANT,
                        parts=[
                            ChatMessagePart(
                                type="error",
                                text=f"Không thực thi {tool_name}. Kiểm tra tham số và mã đối tượng.",
                            )
                        ],
                    )
                    produced.append(msg)
                    self._events.publish(
                        session.session_id,
                        "tool.denied",
                        {"tool_name": tool_name, "tool_call_id": tool_call_id, "reason": "invalid_arguments"},
                    )
                    continue
                if decision.effect is PermissionEffect.ASK:
                    ask_msg = await self._repo.append_message(
                        workspace_id=workspace_id,
                        principal_id=principal_id,
                        session_id=session.session_id,
                        role=ChatMessageRole.ASSISTANT,
                        parts=[*turn_reasoning_parts, call_part],
                        model_call_id=call_id,
                        usage_snapshot=usage_snapshot,
                    )
                    approval = await self._repo.create_approval(
                        workspace_id=workspace_id,
                        principal_id=principal_id,
                        session_id=session.session_id,
                        message_id=ask_msg.message_id,
                        tool_call_id=tool_call_id,
                        tool_name=tool_name,
                        tool_source=tool_source,
                        arguments_preview=tool_args,
                        risk_level=risk_level,
                    )
                    produced.append(ask_msg)
                    session = await self._repo.update_session(
                        workspace_id=workspace_id,
                        principal_id=principal_id,
                        session_id=session.session_id,
                        status=ChatSessionStatus.WAITING_APPROVAL,
                    )
                    self._events.publish(
                        session.session_id,
                        "approval.required",
                        {
                            "approval_id": str(approval.approval_id),
                            "tool_name": tool_name,
                            "risk_level": risk_level.value,
                        },
                    )
                    return TurnOutcome(
                        session=session,
                        messages=produced,
                        pending_approval=approval,
                        meter=last_meter,
                        compaction=compaction_result,
                        warnings=warnings,
                    )

                self._events.publish(
                    session.session_id,
                    "tool.started",
                    {
                        "tool_call_id": tool_call_id,
                        "tool_name": tool_name,
                        "tool_source": tool_source.value,
                        "risk_level": risk_level.value,
                        "arguments": tool_args,
                    },
                )
                try:
                    outcome = await self._tools.execute(
                        workspace_id=workspace_id,
                        principal_id=principal_id,
                        actor=actor,
                        tool_name=tool_name,
                        arguments=tool_args,
                        decision_connection_id=session.decision_connection_id,
                        decision_model_id=session.decision_model_id,
                    )
                except (
                    IdentityError,
                    ModelTransportError,
                    AgentQAValidationError,
                    TypeError,
                    ValueError,
                    RuntimeError,
                    KeyError,
                ) as exc:
                    err_text = (
                        exc.message
                        if isinstance(exc, IdentityError)
                        else "Kiểm tra tham số công cụ và trạng thái trước khi thử lại."
                    )
                    outcome = ToolExecutionOutcome(
                        tool_name=tool_name,
                        tool_source=tool_source,
                        risk_level=risk_level,
                        ok=False,
                        preview_text=f"Lỗi khi thực thi {tool_name}: {err_text}",
                        raw_result={"ok": False, "error": err_text},
                    )
                tool_parts = [
                    *turn_reasoning_parts,
                    call_part,
                    *self._build_tool_result_parts(tool_call_id, outcome),
                ]
                tool_msg = await self._repo.append_message(
                    workspace_id=workspace_id,
                    principal_id=principal_id,
                    session_id=session.session_id,
                    role=ChatMessageRole.ASSISTANT,
                    parts=tool_parts,
                    model_call_id=call_id,
                    usage_snapshot=usage_snapshot,
                )
                if outcome.ok and (tool_name.startswith("start_") or tool_name == "propose_test_cases"):
                    submitted.add(tool_name)
                produced.append(tool_msg)
                self._events.publish(
                    session.session_id,
                    "tool.completed",
                    {
                        "tool_call_id": tool_call_id,
                        "tool_name": tool_name,
                        "ok": outcome.ok,
                        "preview": outcome.preview_text[:1200],
                        "arguments": tool_args,
                        "truncated": outcome.truncated,
                        "artifact_id": str(outcome.artifact_id) if outcome.artifact_id else None,
                        "artifact_ref": outcome.artifact_ref,
                    },
                )
                self._events.publish(
                    session.session_id,
                    "message.created",
                    {"message_id": str(tool_msg.message_id), "seq": tool_msg.seq, "role": "assistant"},
                )
                if outcome.loaded_skill_slug and outcome.loaded_skill_slug not in session.active_skills:
                    session = await self._repo.update_session(
                        workspace_id=workspace_id,
                        principal_id=principal_id,
                        session_id=session.session_id,
                        active_skills=[*session.active_skills, outcome.loaded_skill_slug],
                    )

            if repeated_only:
                break
        limit_msg = await self._repo.append_message(
            workspace_id=workspace_id,
            principal_id=principal_id,
            session_id=session.session_id,
            role=ChatMessageRole.ASSISTANT,
            parts=[
                ChatMessagePart(
                    type="text",
                    text=(
                        "Đã dừng vì công cụ lặp lại hoặc đã hết số vòng cho phép. "
                        "Bạn có thể gửi tiếp yêu cầu để tiếp tục từ bước hiện tại."
                    ),
                )
            ],
        )
        produced.append(limit_msg)
        session = await self._repo.update_session(
            workspace_id=workspace_id,
            principal_id=principal_id,
            session_id=session.session_id,
            status=ChatSessionStatus.IDLE,
        )
        self._events.publish(session.session_id, "turn.completed", {"status": "idle"})
        return TurnOutcome(
            session=session,
            messages=produced,
            meter=last_meter,
            compaction=compaction_result,
            warnings=warnings,
        )

    def _build_tool_result_parts(self, tool_call_id: str, outcome: Any) -> list[ChatMessagePart]:
        result_part = ChatMessagePart(
            type="tool_result",
            text=outcome.preview_text,
            data={
                "tool_call_id": tool_call_id,
                "tool_name": outcome.tool_name,
                "tool_source": outcome.tool_source.value,
                "ok": outcome.ok,
                "truncated": outcome.truncated,
                "artifact_id": str(outcome.artifact_id) if outcome.artifact_id else None,
                "artifact_ref": outcome.artifact_ref,
                "preview": outcome.preview_text,
            },
        )
        return [result_part, *outcome.extra_parts]

    async def _hydrate_mentions(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        mentions: list[tuple[MentionKind, str]],
        readable: set[str],
    ) -> list[HydratedResource]:
        hydrated: list[HydratedResource] = []
        tool_map: dict[MentionKind, tuple[str, str]] = {
            MentionKind.CASE: ("get_case", "case_id"),
            MentionKind.REQUIREMENT: ("get_requirement", "requirement_id"),
            MentionKind.SUITE: ("get_suite", "suite_id"),
            MentionKind.RUN: ("get_run_report", "run_id"),
            MentionKind.SOURCE: ("list_sources", "query"),
        }
        for kind, ref_id in mentions:
            if kind is MentionKind.SKILL:
                continue
            summary = f"Người dùng đã tham chiếu trực tiếp @{kind.value}:{ref_id}."
            lookup = tool_map.get(kind)
            if lookup is not None and lookup[0] in readable:
                tool_name, arg_key = lookup
                try:
                    outcome = await self._tools.execute(
                        workspace_id=workspace_id,
                        principal_id=principal_id,
                        actor="context-hydrator",
                        tool_name=tool_name,
                        arguments={arg_key: ref_id},
                    )
                    summary = outcome.preview_text[:3000]
                except IdentityError:
                    summary = f"Không tìm thấy tài nguyên @{kind.value}:{ref_id} trong workspace."
            hydrated.append(
                HydratedResource(
                    kind=kind,
                    ref_id=ref_id,
                    label=f"{kind.value}:{ref_id}",
                    summary=summary,
                )
            )
        return hydrated

    async def _resolve_model_optional(
        self,
        *,
        usage: ChatUsage,
        workspace_id: UUID,
        principal_id: UUID,
        session: ChatSessionSpec,
    ) -> GenerativeModelPort | None:
        try:
            return await self._resolve_model_required(
                usage=usage, workspace_id=workspace_id, principal_id=principal_id, session=session
            )
        except IdentityError:
            return None

    async def _resolve_model_required(
        self,
        *,
        usage: ChatUsage,
        workspace_id: UUID,
        principal_id: UUID,
        session: ChatSessionSpec,
    ) -> GenerativeModelPort:
        try:
            resolved = await self._provider_resolver.resolve_llm(
                workspace_id=workspace_id,
                principal_id=principal_id,
                connection_id=session.llm_connection_id,
                model_id=session.llm_model_id,
                session_id=str(session.session_id),
                ledger=usage,
            )
            return resolved.model
        except IdentityError:
            if self._default_model is not None:
                return self._default_model
            raise


def _extract_tool_call(
    raw_text: str | None,
    structured: dict[str, Any] | None,
) -> tuple[str, str, dict[str, Any]] | None:
    if isinstance(structured, dict) and isinstance(structured.get("tool_call"), dict):
        tc = structured["tool_call"]
        name = str(tc.get("name") or "").strip()
        if name:
            return str(tc.get("id") or f"tc-{uuid4().hex[:8]}"), name, dict(tc.get("arguments") or {})

    if not raw_text:
        return None
    stripped = raw_text.strip()
    candidates: list[str] = []
    if stripped.startswith("{") and stripped.endswith("}"):
        candidates.append(stripped)
    for match in JSON_BLOCK_RE.findall(stripped):
        candidates.append(match)
    for raw_json in candidates:
        try:
            parsed = json.loads(raw_json)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict) and isinstance(parsed.get("tool_call"), dict):
            tc = parsed["tool_call"]
            name = str(tc.get("name") or "").strip()
            if name:
                return str(tc.get("id") or f"tc-{uuid4().hex[:8]}"), name, dict(tc.get("arguments") or {})
    return None
