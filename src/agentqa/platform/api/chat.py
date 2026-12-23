from __future__ import annotations

import asyncio
import json
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Header, Query, Request
from fastapi.responses import StreamingResponse

from agentqa.contracts.agent_runtime import AgentBaseMode, PermissionEffect
from agentqa.contracts.chat import (
    ApprovalDecision,
    ChatAttachment,
    ChatMessageSpec,
    ChatSessionSpec,
    ContextPin,
    ContextWindowMeter,
    ToolApprovalSpec,
)
from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.values import StrictModel
from agentqa.models.wire import ModelTransportError
from agentqa.platform.api.deps import authenticate, enforce_browser_guard, get_runtime, to_api_error
from agentqa.platform.api.error_models import ApiError
from agentqa.platform.chat.profiles import merge_workspace_profiles, resolve_profile
from agentqa.platform.identity.models import IdentityError, Permission
from agentqa.platform.revisions.service import RevisionConflict, RevisionPreconditionRequired

router = APIRouter(prefix="/api/v1", tags=["chat"])


class ChatSessionListResponse(StrictModel):
    items: list[ChatSessionSpec]


class ChatSessionCreateRequest(StrictModel):
    title: str | None = None
    profile_slug: str | None = None
    llm_connection_id: UUID | None = None
    llm_model_id: str | None = None
    decision_connection_id: UUID | None = None
    decision_model_id: str | None = None
    pinned_context: list[ContextPin] = []


class ChatSessionUpdateRequest(StrictModel):
    title: str | None = None
    profile_slug: str | None = None
    mode: AgentBaseMode | None = None
    permission_overrides: dict[str, PermissionEffect] | None = None
    llm_connection_id: UUID | None = None
    llm_model_id: str | None = None
    decision_connection_id: UUID | None = None
    decision_model_id: str | None = None
    pinned_context: list[ContextPin] | None = None
    active_skills: list[str] | None = None


class ChatMessageListResponse(StrictModel):
    items: list[ChatMessageSpec]


class ChatSendMessageRequest(StrictModel):
    content: str
    attachments: list[ChatAttachment] = []
    pins: list[ContextPin] = []
    reasoning_variant: str | None = None


class ChatTurnResponse(StrictModel):
    session: ChatSessionSpec
    messages: list[ChatMessageSpec]
    pending_approval: ToolApprovalSpec | None = None
    meter: ContextWindowMeter | None = None
    warnings: list[str] = []


class ChatApprovalListResponse(StrictModel):
    items: list[ToolApprovalSpec]


class ChatApprovalDecisionRequest(StrictModel):
    decision: ApprovalDecision


class ChatCancelRequest(StrictModel):
    active_run_id: UUID | None = None


class ChatCompactResponse(StrictModel):
    session: ChatSessionSpec
    summary: str
    compacted_up_to_seq: int
    tokens_before: int
    tokens_after: int
    preserved_run_ids: list[str] = []
    preserved_verdicts: list[str] = []
    preserved_diffs: list[str] = []
    preserved_pins: list[str] = []


class ChatApplyProposalRequest(StrictModel):
    kind: str
    payload: dict[str, Any]
    expected_edit_version: int | None = None


class ChatApplyProposalResponse(StrictModel):
    applied: bool = True
    result: dict[str, Any]


class ChatDeletedResponse(StrictModel):
    deleted: bool = True


async def _require(request: Request, workspace_id: UUID, *, permission: Permission, mutating: bool):
    principal = await authenticate(request)
    runtime = get_runtime(request)
    try:
        await runtime.authorization.require(
            workspace_id=workspace_id,
            user_id=principal.user_id,
            permission=permission,
        )
    except IdentityError as error:
        raise to_api_error(error) from error
    if mutating:
        enforce_browser_guard(request, principal)
    return principal, runtime


def _sse_frame(event_name: str, payload: dict[str, Any], *, event_id: int | None = None) -> str:
    lines: list[str] = []
    if event_id is not None:
        lines.append(f"id: {event_id}")
    lines.append(f"event: {event_name}")
    lines.append(f"data: {json.dumps(payload, ensure_ascii=False, default=str)}")
    return "\n".join(lines) + "\n\n"


def _parse_if_match(if_match: str | None) -> int | None:
    if not if_match:
        return None
    cleaned = if_match.strip().strip('"').removeprefix("W/").strip('"')
    try:
        return int(cleaned)
    except ValueError as exc:
        raise ApiError(status_code=400, code=ErrorCode.INPUT_INVALID, message="If-Match phải là số nguyên") from exc


@router.get("/workspaces/{workspace_id}/chat/sessions", response_model=ChatSessionListResponse)
async def list_chat_sessions(request: Request, workspace_id: UUID) -> ChatSessionListResponse:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_READ, mutating=False)
    try:
        items = await runtime.agent_repo.list_sessions(workspace_id=workspace_id, principal_id=principal.user_id)
    except IdentityError as error:
        raise to_api_error(error) from error
    return ChatSessionListResponse(items=items)


@router.post("/workspaces/{workspace_id}/chat/sessions", response_model=ChatSessionSpec, status_code=201)
async def create_chat_session(
    request: Request,
    workspace_id: UUID,
    body: ChatSessionCreateRequest,
) -> ChatSessionSpec:
    principal, runtime = await _require(request, workspace_id, permission=Permission.RUN_SUBMIT, mutating=True)
    try:
        return await runtime.chat.create_session(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            title=body.title,
            profile_slug=body.profile_slug,
            llm_connection_id=body.llm_connection_id,
            llm_model_id=body.llm_model_id,
            decision_connection_id=body.decision_connection_id,
            decision_model_id=body.decision_model_id,
            pinned_context=body.pinned_context,
        )
    except IdentityError as error:
        raise to_api_error(error) from error


@router.get("/workspaces/{workspace_id}/chat/sessions/{session_id}", response_model=ChatSessionSpec)
async def get_chat_session(request: Request, workspace_id: UUID, session_id: UUID) -> ChatSessionSpec:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_READ, mutating=False)
    try:
        return await runtime.agent_repo.get_session(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            session_id=session_id,
        )
    except IdentityError as error:
        raise to_api_error(error) from error


@router.patch("/workspaces/{workspace_id}/chat/sessions/{session_id}", response_model=ChatSessionSpec)
async def update_chat_session(
    request: Request,
    workspace_id: UUID,
    session_id: UUID,
    body: ChatSessionUpdateRequest,
) -> ChatSessionSpec:
    principal, runtime = await _require(request, workspace_id, permission=Permission.RUN_SUBMIT, mutating=True)
    try:
        effective_mode = body.mode
        resolved_profile_id = None
        if body.profile_slug is not None and effective_mode is None:
            custom_profiles = await runtime.agent_repo.list_profiles(
                workspace_id=workspace_id,
                principal_id=principal.user_id,
            )
            profile = resolve_profile(
                merge_workspace_profiles(custom_profiles),
                profile_slug=body.profile_slug,
            )
            effective_mode = profile.base_mode
            resolved_profile_id = profile.profile_id if not profile.is_builtin else None
        return await runtime.agent_repo.update_session(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            session_id=session_id,
            title=body.title,
            profile_id=resolved_profile_id,
            profile_slug=body.profile_slug,
            mode=effective_mode,
            permission_overrides=body.permission_overrides,
            llm_connection_id=body.llm_connection_id,
            llm_model_id=body.llm_model_id,
            decision_connection_id=body.decision_connection_id,
            decision_model_id=body.decision_model_id,
            pinned_context=body.pinned_context,
            active_skills=body.active_skills,
        )
    except IdentityError as error:
        raise to_api_error(error) from error


@router.delete("/workspaces/{workspace_id}/chat/sessions/{session_id}", response_model=ChatDeletedResponse)
async def delete_chat_session(request: Request, workspace_id: UUID, session_id: UUID) -> ChatDeletedResponse:
    principal, runtime = await _require(request, workspace_id, permission=Permission.RUN_SUBMIT, mutating=True)
    try:
        await runtime.agent_repo.delete_session(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            session_id=session_id,
        )
    except IdentityError as error:
        raise to_api_error(error) from error
    return ChatDeletedResponse(deleted=True)


@router.get("/workspaces/{workspace_id}/chat/sessions/{session_id}/messages", response_model=ChatMessageListResponse)
async def list_chat_messages(
    request: Request,
    workspace_id: UUID,
    session_id: UUID,
    after_seq: int = Query(default=0, ge=0),
) -> ChatMessageListResponse:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_READ, mutating=False)
    try:
        await runtime.agent_repo.get_session(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            session_id=session_id,
        )
        items = await runtime.agent_repo.list_messages(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            session_id=session_id,
            after_seq=after_seq,
        )
    except IdentityError as error:
        raise to_api_error(error) from error
    return ChatMessageListResponse(items=items)


@router.post("/workspaces/{workspace_id}/chat/sessions/{session_id}/messages", response_model=ChatTurnResponse)
async def send_chat_message(
    request: Request,
    workspace_id: UUID,
    session_id: UUID,
    body: ChatSendMessageRequest,
) -> ChatTurnResponse:
    principal, runtime = await _require(request, workspace_id, permission=Permission.RUN_SUBMIT, mutating=True)
    try:
        raw_id = request.headers.get("x-chat-message-id")
        try:
            message_id = UUID(raw_id) if raw_id is not None else None
        except ValueError:
            raise IdentityError(ErrorCode.INPUT_INVALID, "Mã tin không hợp lệ") from None
        outcome = await runtime.chat.send_message(
            message_id=message_id,
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            actor=principal.username,
            session_id=session_id,
            content=body.content,
            attachments=body.attachments,
            pins=body.pins,
            reasoning_variant=body.reasoning_variant,
        )
    except (IdentityError, ModelTransportError) as error:
        raise to_api_error(error) from error
    return ChatTurnResponse(
        session=outcome.session,
        messages=outcome.messages,
        pending_approval=outcome.pending_approval,
        meter=outcome.meter,
        warnings=outcome.warnings,
    )


@router.get("/workspaces/{workspace_id}/chat/sessions/{session_id}/stream")
async def stream_chat_session(
    request: Request,
    workspace_id: UUID,
    session_id: UUID,
    after_seq: int = Query(default=0, ge=0),
    follow: bool = Query(default=False),
) -> StreamingResponse:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_READ, mutating=False)
    try:
        session = await runtime.agent_repo.get_session(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            session_id=session_id,
        )
    except IdentityError as error:
        raise to_api_error(error) from error

    cursor = request.headers.get("last-event-id", "")
    if cursor.isascii() and cursor.isdecimal() and len(cursor) <= 18:
        after_seq = max(after_seq, int(cursor))
    queue = runtime.chat.events.subscribe(session_id) if follow else None
    history = runtime.chat.events.list_after(session_id)
    latest_seq = history[-1].seq if history else 0
    completed_seq = next(
        (
            item.seq
            for item in reversed(history)
            if item.event_type in {"turn.completed", "turn.failed", "session.cancelled", "session.cleared"}
        ),
        0,
    )
    if follow and after_seq > latest_seq:
        after_seq = 0
    events = [item for item in history if item.seq > after_seq]

    async def generate():
        try:
            yield _sse_frame(
                "snapshot",
                {
                    "session_id": str(session.session_id),
                    "status": session.status.value,
                    "after_seq": after_seq,
                    "latest_seq": latest_seq,
                    "completed_seq": completed_seq,
                },
            )
            last_seq = after_seq
            for item in events:
                last_seq = item.seq
                yield _sse_frame(
                    item.event_type,
                    {
                        "seq": item.seq,
                        "session_id": str(item.session_id),
                        "event_type": item.event_type,
                        "payload": item.payload,
                        "created_at": item.created_at.isoformat(),
                    },
                    event_id=item.seq,
                )
            if not follow or queue is None:
                yield _sse_frame("closed", {"session_id": str(session.session_id), "last_seq": last_seq})
                return
            while True:
                if await request.is_disconnected():
                    return
                try:
                    item = await asyncio.wait_for(queue.get(), timeout=15.0)
                except TimeoutError:
                    yield ": keepalive\n\n"
                    continue
                if item.seq <= last_seq:
                    continue
                last_seq = item.seq
                yield _sse_frame(
                    item.event_type,
                    {
                        "seq": item.seq,
                        "session_id": str(item.session_id),
                        "event_type": item.event_type,
                        "payload": item.payload,
                        "created_at": item.created_at.isoformat(),
                    },
                    event_id=item.seq,
                )
        finally:
            if queue is not None:
                runtime.chat.events.unsubscribe(session_id, queue)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/workspaces/{workspace_id}/chat/sessions/{session_id}/cancel", response_model=ChatSessionSpec)
async def cancel_chat_session(
    request: Request,
    workspace_id: UUID,
    session_id: UUID,
    body: ChatCancelRequest | None = None,
) -> ChatSessionSpec:
    principal, runtime = await _require(request, workspace_id, permission=Permission.RUN_CONTROL, mutating=True)
    try:
        return await runtime.chat.cancel_session(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            actor=principal.username,
            session_id=session_id,
            active_run_id=body.active_run_id if body else None,
        )
    except IdentityError as error:
        raise to_api_error(error) from error


@router.post("/workspaces/{workspace_id}/chat/sessions/{session_id}/compact", response_model=ChatCompactResponse)
async def compact_chat_session(
    request: Request,
    workspace_id: UUID,
    session_id: UUID,
) -> ChatCompactResponse:
    principal, runtime = await _require(request, workspace_id, permission=Permission.RUN_SUBMIT, mutating=True)
    try:
        updated, result, _marker = await runtime.chat.compact_session(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            session_id=session_id,
        )
    except (IdentityError, ModelTransportError) as error:
        raise to_api_error(error) from error
    return ChatCompactResponse(
        session=updated,
        summary=result.summary,
        compacted_up_to_seq=result.compacted_up_to_seq,
        tokens_before=result.tokens_before,
        tokens_after=result.tokens_after,
        preserved_run_ids=result.preserved_run_ids,
        preserved_verdicts=result.preserved_verdicts,
        preserved_diffs=result.preserved_diffs,
        preserved_pins=result.preserved_pins,
    )


@router.get("/workspaces/{workspace_id}/chat/sessions/{session_id}/approvals", response_model=ChatApprovalListResponse)
async def list_chat_approvals(
    request: Request,
    workspace_id: UUID,
    session_id: UUID,
) -> ChatApprovalListResponse:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_READ, mutating=False)
    try:
        items = await runtime.agent_repo.list_approvals(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            session_id=session_id,
        )
    except IdentityError as error:
        raise to_api_error(error) from error
    return ChatApprovalListResponse(items=items)


@router.post(
    "/workspaces/{workspace_id}/chat/sessions/{session_id}/approvals/{approval_id}",
    response_model=ChatTurnResponse,
)
async def decide_chat_approval(
    request: Request,
    workspace_id: UUID,
    session_id: UUID,
    approval_id: UUID,
    body: ChatApprovalDecisionRequest,
) -> ChatTurnResponse:
    principal, runtime = await _require(request, workspace_id, permission=Permission.RUN_SUBMIT, mutating=True)
    try:
        outcome = await runtime.chat.decide_approval(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            actor=principal.username,
            session_id=session_id,
            approval_id=approval_id,
            decision=body.decision,
        )
    except (IdentityError, ModelTransportError) as error:
        raise to_api_error(error) from error
    return ChatTurnResponse(
        session=outcome.session,
        messages=outcome.messages,
        pending_approval=outcome.pending_approval,
        meter=outcome.meter,
        warnings=outcome.warnings,
    )


@router.post(
    "/workspaces/{workspace_id}/chat/sessions/{session_id}/proposals/apply",
    response_model=ChatApplyProposalResponse,
)
async def apply_chat_proposal(
    request: Request,
    workspace_id: UUID,
    session_id: UUID,
    body: ChatApplyProposalRequest,
    if_match: str | None = Header(default=None, alias="If-Match"),
) -> ChatApplyProposalResponse:
    principal, runtime = await _require(request, workspace_id, permission=Permission.CASE_EDIT, mutating=True)
    header_version = _parse_if_match(if_match)
    effective_version = header_version if header_version is not None else body.expected_edit_version
    try:
        await runtime.agent_repo.get_session(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            session_id=session_id,
        )
        result = await runtime.chat_tools.apply_proposal(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            actor=principal.username,
            kind=body.kind,
            payload=dict(body.payload),
            expected_edit_version=effective_version,
        )
    except RevisionPreconditionRequired as error:
        raise ApiError(status_code=428, code=ErrorCode.INPUT_INVALID, message=error.message) from error
    except RevisionConflict as error:
        raise ApiError(status_code=412, code=ErrorCode.INPUT_INVALID, message=error.message) from error
    except IdentityError as error:
        raise to_api_error(error) from error
    return ChatApplyProposalResponse(applied=True, result=result)
