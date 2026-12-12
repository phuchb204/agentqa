from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from agentqa.contracts.agent_runtime import (
    PermissionEffect,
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
from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.models import (
    GenerationRequest,
    MessagePurpose,
    ModelCallOutcome,
    ModelCallRecord,
    OutputFormat,
)
from agentqa.contracts.ports import CallLedgerPort, GenerativeModelPort
from agentqa.contracts.runs import ControlAction
from agentqa.platform.chat.commands import CommandExpander
from agentqa.platform.chat.compaction import CompactionResult, CompactionService, should_auto_compact
from agentqa.platform.chat.context import ContextAssembler, HydratedResource, merge_pins, parse_mentions
from agentqa.platform.chat.permissions import PermissionEvaluator
from agentqa.platform.chat.profiles import merge_workspace_profiles, resolve_profile
from agentqa.platform.chat.repository import AgentRuntimeRepository
from agentqa.platform.chat.skills import merge_workspace_skills
from agentqa.platform.chat.tools import ChatToolRuntime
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
    def __init__(self) -> None:
        self._events: dict[UUID, list[ChatStreamEvent]] = {}

    def publish(self, session_id: UUID, event_type: str, payload: dict[str, Any]) -> ChatStreamEvent:
        bucket = self._events.setdefault(session_id, [])
        seq = len(bucket) + 1
        event = ChatStreamEvent(
            seq=seq,
            event_type=event_type,
            session_id=session_id,
            payload=payload,
            created_at=datetime.now(UTC),
        )
        bucket.append(event)
        return event

    def list_after(self, session_id: UUID, after_seq: int = 0) -> list[ChatStreamEvent]:
        bucket = self._events.get(session_id, [])
        return [item for item in bucket if item.seq > after_seq]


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
        session = await self._repo.create_session(
            workspace_id=workspace_id,
            principal_id=principal_id,
            title=(title or "Phiên chat mới").strip(),
            profile_id=resolved.profile_id if not resolved.is_builtin else None,
            profile_slug=resolved.slug,
            mode=resolved.base_mode,
            llm_connection_id=llm_connection_id or resolved.preferred_llm_connection_id,
            llm_model_id=llm_model_id or resolved.preferred_llm_model_id,
            decision_connection_id=decision_connection_id,
            decision_model_id=decision_model_id,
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
        self._cancelled.add(session_id)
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
        model = await self._resolve_model_optional(
            workspace_id=workspace_id,
            principal_id=principal_id,
            session=session,
        )
        result = await self._compactor.compact(
            session=session,
            messages=messages,
            model=model,
            ledger=self._ledger,
            keep_recent=keep_recent,
        )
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
        attachments: list[ChatAttachment] | None = None,
        pins: list[ContextPin] | None = None,
    ) -> TurnOutcome:
        self._cancelled.discard(session_id)
        session = await self._repo.get_session(
            workspace_id=workspace_id, principal_id=principal_id, session_id=session_id
        )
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
        approval = await self._repo.get_approval(
            workspace_id=workspace_id,
            principal_id=principal_id,
            session_id=session_id,
            approval_id=approval_id,
        )
        if approval.status is not ApprovalStatus.PENDING:
            raise IdentityError(ErrorCode.INPUT_INVALID, "Yêu cầu phê duyệt đã được xử lý trước đó")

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

        outcome = await self._tools.execute(
            workspace_id=workspace_id,
            principal_id=principal_id,
            actor=actor,
            tool_name=decided.tool_name,
            arguments=dict(decided.arguments_preview),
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
                "truncated": outcome.truncated,
                "artifact_ref": outcome.artifact_ref,
            },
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
        hydrated = await self._hydrate_mentions(workspace_id=workspace_id, principal_id=principal_id, mentions=mentions)
        model = await self._resolve_model_required(
            workspace_id=workspace_id, principal_id=principal_id, session=session
        )

        compaction_result: CompactionResult | None = None
        last_meter: ContextWindowMeter | None = None
        warnings: list[str] = []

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
                )
                last_meter = assembled.meter

            session = await self._repo.update_session(
                workspace_id=workspace_id,
                principal_id=principal_id,
                session_id=session.session_id,
                context_tokens_used=assembled.meter.tokens_used,
                context_tokens_limit=assembled.meter.tokens_limit,
            )

            started_at = datetime.now(UTC)
            request = GenerationRequest(
                purpose=MessagePurpose.CHAT,
                schema_name="chat_turn",
                schema_version="1",
                prompt_ref=f"chat:{session.session_id}",
                output_format=OutputFormat.TEXT,
                messages=assembled.messages,
            )
            result = await model.generate(request)
            ended_at = datetime.now(UTC)

            call_id: UUID | None = None
            if self._ledger is not None:
                call_id = uuid4()
                self._ledger.record(
                    ModelCallRecord(
                        call_id=call_id,
                        purpose=MessagePurpose.CHAT,
                        requested_model=result.model,
                        resolved_model=result.model_resolved or result.model,
                        route=result.route,
                        provider_id=result.provider_id,
                        connection_id=result.connection_id,
                        driver=result.driver,
                        session_id=str(session.session_id),
                        usage=result.usage,
                        outcome=ModelCallOutcome.SUCCEEDED,
                        started_at=started_at,
                        ended_at=ended_at,
                    )
                )

            usage_snapshot = result.usage.model_dump(mode="json") if result.usage is not None else None
            tool_call = _extract_tool_call(result.raw_text, result.structured)
            if tool_call is None:
                assistant_text = (result.raw_text or "").strip() or "Đã hoàn tất xử lý."
                assistant_msg = await self._repo.append_message(
                    workspace_id=workspace_id,
                    principal_id=principal_id,
                    session_id=session.session_id,
                    role=ChatMessageRole.ASSISTANT,
                    parts=[ChatMessagePart(type="text", text=assistant_text)],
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

            tool_call_id, tool_name, tool_args = tool_call
            try:
                risk_level, tool_source = self._tools.resolve_tool_meta(tool_name)
            except IdentityError as err:
                err_msg = await self._repo.append_message(
                    workspace_id=workspace_id,
                    principal_id=principal_id,
                    session_id=session.session_id,
                    role=ChatMessageRole.ASSISTANT,
                    parts=[ChatMessagePart(type="error", text=err.message)],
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
                    {"tool_name": tool_name, "reason": decision.reason},
                )
                continue

            if decision.effect is PermissionEffect.ASK:
                ask_msg = await self._repo.append_message(
                    workspace_id=workspace_id,
                    principal_id=principal_id,
                    session_id=session.session_id,
                    role=ChatMessageRole.ASSISTANT,
                    parts=[call_part],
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

            outcome = await self._tools.execute(
                workspace_id=workspace_id,
                principal_id=principal_id,
                actor=actor,
                tool_name=tool_name,
                arguments=tool_args,
            )
            tool_parts = [call_part, *self._build_tool_result_parts(tool_call_id, outcome)]
            tool_msg = await self._repo.append_message(
                workspace_id=workspace_id,
                principal_id=principal_id,
                session_id=session.session_id,
                role=ChatMessageRole.ASSISTANT,
                parts=tool_parts,
                model_call_id=call_id,
                usage_snapshot=usage_snapshot,
            )
            produced.append(tool_msg)
            self._events.publish(
                session.session_id,
                "tool.completed",
                {
                    "tool_call_id": tool_call_id,
                    "tool_name": tool_name,
                    "truncated": outcome.truncated,
                    "artifact_ref": outcome.artifact_ref,
                },
            )
            if outcome.loaded_skill_slug and outcome.loaded_skill_slug not in session.active_skills:
                session = await self._repo.update_session(
                    workspace_id=workspace_id,
                    principal_id=principal_id,
                    session_id=session.session_id,
                    active_skills=[*session.active_skills, outcome.loaded_skill_slug],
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
    ) -> list[HydratedResource]:
        hydrated: list[HydratedResource] = []
        for kind, ref_id in mentions:
            if kind is MentionKind.SKILL:
                continue
            hydrated.append(
                HydratedResource(
                    kind=kind,
                    ref_id=ref_id,
                    label=f"{kind.value}:{ref_id}",
                    summary=f"Người dùng đã tham chiếu trực tiếp @{kind.value}:{ref_id}.",
                )
            )
        return hydrated

    async def _resolve_model_optional(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        session: ChatSessionSpec,
    ) -> GenerativeModelPort | None:
        try:
            return await self._resolve_model_required(
                workspace_id=workspace_id, principal_id=principal_id, session=session
            )
        except IdentityError:
            return None

    async def _resolve_model_required(
        self,
        *,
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
                ledger=self._ledger,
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
