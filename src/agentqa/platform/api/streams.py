from __future__ import annotations

import asyncio
import contextlib
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import sqlalchemy as sa
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from agentqa.platform.api.deps import SESSION_COOKIE
from agentqa.platform.events.service import EventService
from agentqa.platform.identity.models import IdentityError, Permission
from agentqa.platform.runs.read_models import RunReadModel
from agentqa.platform.security.taint import SecurityError
from agentqa.platform.storage import tables
from agentqa.platform.storage.database import create_session_factory
from agentqa.platform.storage.roles import ROLE_API
from agentqa.platform.storage.scope import set_scope
from agentqa.platform.supervisor.commands import (
    BrowserControlOp,
    BrowserInputCommand,
    BrowserNavigateCommand,
    ElementPickerRequest,
)

router = APIRouter(tags=["streams"])

FRAME_INTERVAL_SECONDS = 0.1
STATE_POLL_INTERVAL_SECONDS = 0.5
TERMINAL_STATUSES = {"succeeded", "failed", "cancelled", "error", "inconclusive"}


async def _close(websocket: WebSocket, code: int, reason: str) -> None:
    await websocket.close(code=code, reason=reason)


async def _record_human_intervention(
    runtime: Any,
    *,
    workspace_id: UUID,
    principal_id: UUID,
    run_id: UUID,
    actor: str,
    started_at: str,
    ended_at: str | None,
    action_count: int,
) -> None:
    engine = runtime.engines[ROLE_API]
    events = EventService(engine)
    factory = create_session_factory(engine)
    async with factory() as session, session.begin():
        await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
        await events.append(
            session,
            workspace_id=workspace_id,
            run_id=run_id,
            event_type="human_intervention",
            actor=actor,
            payload={
                "event_type": "human_intervention",
                "actor": actor,
                "started_at": started_at,
                "ended_at": ended_at,
                "action_count": action_count,
                "tainted_by_human": True,
            },
        )
        run_row = (
            await session.execute(
                sa.select(tables.runs.c.reasons).where(
                    tables.runs.c.workspace_id == workspace_id,
                    tables.runs.c.id == run_id,
                )
            )
        ).one_or_none()
        if run_row is not None:
            reasons = list(run_row.reasons or [])
            if "tainted_by_human" not in reasons:
                reasons.append("tainted_by_human")
                await session.execute(
                    sa.update(tables.runs)
                    .where(tables.runs.c.workspace_id == workspace_id, tables.runs.c.id == run_id)
                    .values(reasons=reasons)
                )


def _normalize_frame_message(frame: dict[str, Any], seq: int) -> dict[str, Any]:
    fmt = str(frame.get("format") or "png")
    media_type = str(frame.get("media_type") or f"image/{fmt}")
    data_b64 = str(frame.get("data_b64") or frame.get("png_b64") or "")
    png_b64 = str(frame.get("png_b64") or (data_b64 if fmt == "png" else ""))
    return {
        "type": "frame",
        "seq": seq,
        "format": fmt,
        "media_type": media_type,
        "data_b64": data_b64,
        "png_b64": png_b64,
        "viewport": frame.get("viewport") or {},
        "dpr": float(frame.get("dpr", 1.0)),
        "url": str(frame.get("url") or ""),
        "title": str(frame.get("title") or ""),
        "tabs": list(frame.get("tabs") or []),
        "active_tab_id": str(frame.get("active_tab_id") or "tab-0"),
    }


@router.websocket("/api/v1/workspaces/{workspace_id}/runs/{run_id}/browser-stream")
async def browser_stream(websocket: WebSocket, workspace_id: UUID, run_id: UUID) -> None:
    runtime = getattr(websocket.app.state, "runtime", None)
    if runtime is None:
        await _close(websocket, 1011, "runtime_missing")
        return
    try:
        runtime.profile.origin_policy().check(
            websocket.headers.get("origin"), request_host=websocket.headers.get("host")
        )
    except SecurityError:
        await _close(websocket, 4403, "origin_rejected")
        return
    cookie = websocket.cookies.get(SESSION_COOKIE)
    if not cookie:
        await _close(websocket, 4401, "unauthenticated")
        return
    try:
        principal = await runtime.sessions.authenticate(cookie)
    except IdentityError:
        await _close(websocket, 4401, "unauthenticated")
        return
    try:
        await runtime.authorization.require(
            workspace_id=workspace_id, user_id=principal.user_id, permission=Permission.WORKSPACE_READ
        )
    except IdentityError:
        await _close(websocket, 4403, "permission_denied")
        return
    read_model = RunReadModel(runtime.engines[ROLE_API])
    state = await read_model.run_state(workspace_id=workspace_id, principal_id=principal.user_id, run_id=run_id)
    if state is None:
        await _close(websocket, 4404, "run_not_found")
        return

    can_run = True
    try:
        await runtime.authorization.require(
            workspace_id=workspace_id, user_id=principal.user_id, permission=Permission.RUN_CONTROL
        )
    except IdentityError:
        can_run = False

    is_research = await read_model.is_research_run(
        workspace_id=workspace_id, principal_id=principal.user_id, run_id=run_id
    )
    read_only_reason: str | None = None
    if is_research:
        read_only_reason = "research_run"
    elif not can_run:
        read_only_reason = "insufficient_role"

    await websocket.accept()
    send_lock = asyncio.Lock()
    local_control: dict[str, Any] = {
        "paused": False,
        "takeover_active": False,
        "takeover_by": None,
        "read_only_reason": read_only_reason,
        "tainted_by_human": bool(state.get("tainted_by_human", False)),
        "intervention_action_count": 0,
        "takeover_started_at": None,
    }

    async def safe_send(payload: dict[str, Any]) -> None:
        async with send_lock:
            await websocket.send_json(payload)

    await safe_send(
        {
            "type": "control_state",
            "paused": local_control["paused"],
            "takeover_active": local_control["takeover_active"],
            "takeover_by": local_control["takeover_by"],
            "read_only_reason": local_control["read_only_reason"],
            "tainted_by_human": local_control["tainted_by_human"],
        }
    )

    session_key = str(run_id)
    stop_event = asyncio.Event()

    async def sender_loop() -> None:
        sent_seq = 0
        sent_overlay_seq = 0
        unavailable_sent = False
        last_state_check = 0.0
        while not stop_event.is_set():
            frame = None
            if runtime.browser_frames is not None:
                frame = await runtime.browser_frames.latest_frame(session_key)
            if frame is None:
                if not unavailable_sent:
                    unavailable_sent = True
                    await safe_send(
                        {
                            "type": "frame_unavailable",
                            "reason": "no_frame_source" if runtime.browser_frames is None else "no_frame",
                        }
                    )
            else:
                unavailable_sent = False
                frame_seq = int(frame.get("seq", 0))
                if frame_seq > sent_seq:
                    sent_seq = frame_seq
                    await safe_send(_normalize_frame_message(frame, sent_seq))
                overlay = frame.get("overlay")
                if overlay is None and hasattr(runtime.browser_frames, "latest_overlay"):
                    overlay = await runtime.browser_frames.latest_overlay(session_key)
                if isinstance(overlay, dict):
                    overlay_seq = int(overlay.get("overlay_seq", overlay.get("step_seq", 0)))
                    if overlay_seq > sent_overlay_seq:
                        sent_overlay_seq = overlay_seq
                        await safe_send({"type": "action_overlay", **overlay})

            now = asyncio.get_running_loop().time()
            if now - last_state_check >= STATE_POLL_INTERVAL_SECONDS:
                last_state_check = now
                current = await read_model.run_state(
                    workspace_id=workspace_id, principal_id=principal.user_id, run_id=run_id
                )
                if current is not None and current["status"] in TERMINAL_STATUSES:
                    await safe_send({"type": "closed", "status": current["status"]})
                    stop_event.set()
                    return

            await asyncio.sleep(FRAME_INTERVAL_SECONDS)

    async def receiver_loop() -> None:
        while not stop_event.is_set():
            message = await websocket.receive_json()
            if not isinstance(message, dict):
                continue
            msg_type = str(message.get("type") or "")
            if msg_type == "control":
                if read_only_reason is not None:
                    await safe_send({"type": "control_rejected", "reason": read_only_reason})
                    continue
                try:
                    op = BrowserControlOp(str(message.get("op") or ""))
                except ValueError:
                    await safe_send({"type": "control_rejected", "reason": "invalid_control_op"})
                    continue
                actor = str(principal.user_id)
                intervention: dict[str, Any] | None = None
                if runtime.browser_frames is not None and hasattr(runtime.browser_frames, "send_control"):
                    try:
                        result = await runtime.browser_frames.send_control(
                            session_key,
                            op.value,
                            actor=actor,
                            read_only_reason=read_only_reason,
                        )
                        remote_state = result.get("control_state") or {}
                        local_control.update(remote_state)
                        intervention = result.get("intervention")
                    except (PermissionError, OSError) as exc:
                        await safe_send({"type": "control_rejected", "reason": str(exc)})
                        continue
                else:
                    if op == BrowserControlOp.PAUSE or op == BrowserControlOp.STEP:
                        local_control["paused"] = True
                    elif op == BrowserControlOp.TAKE_CONTROL:
                        started = datetime.now(UTC).isoformat()
                        local_control["paused"] = True
                        local_control["takeover_active"] = True
                        local_control["takeover_by"] = actor
                        local_control["takeover_started_at"] = started
                        local_control["tainted_by_human"] = True
                        intervention = {
                            "phase": "started",
                            "actor": actor,
                            "started_at": started,
                            "ended_at": None,
                            "action_count": local_control["intervention_action_count"],
                            "tainted_by_human": True,
                        }
                    elif op in (BrowserControlOp.RELEASE_CONTROL, BrowserControlOp.RESUME):
                        if local_control["takeover_active"]:
                            ended = datetime.now(UTC).isoformat()
                            intervention = {
                                "phase": "ended",
                                "actor": local_control["takeover_by"] or actor,
                                "started_at": local_control["takeover_started_at"] or ended,
                                "ended_at": ended,
                                "action_count": local_control["intervention_action_count"],
                                "tainted_by_human": True,
                            }
                        local_control["takeover_active"] = False
                        local_control["takeover_by"] = None
                        local_control["paused"] = False

                if intervention is not None:
                    local_control["tainted_by_human"] = True
                    with contextlib.suppress(Exception):
                        await _record_human_intervention(
                            runtime,
                            workspace_id=workspace_id,
                            principal_id=principal.user_id,
                            run_id=run_id,
                            actor=str(intervention.get("actor") or actor),
                            started_at=str(intervention.get("started_at") or datetime.now(UTC).isoformat()),
                            ended_at=intervention.get("ended_at"),
                            action_count=int(intervention.get("action_count", 0)),
                        )

                await safe_send(
                    {
                        "type": "control_state",
                        "paused": bool(local_control["paused"]),
                        "takeover_active": bool(local_control["takeover_active"]),
                        "takeover_by": local_control["takeover_by"],
                        "read_only_reason": read_only_reason,
                        "tainted_by_human": bool(local_control["tainted_by_human"]),
                    }
                )
            elif msg_type == "input":
                if read_only_reason is not None:
                    await safe_send({"type": "control_rejected", "reason": read_only_reason})
                    continue
                if not local_control["takeover_active"]:
                    await safe_send({"type": "control_rejected", "reason": "takeover_not_active"})
                    continue
                try:
                    cmd = BrowserInputCommand.model_validate(
                        {key: value for key, value in message.items() if key != "type"}
                    )
                except Exception:
                    await safe_send({"type": "control_rejected", "reason": "invalid_input"})
                    continue
                local_control["intervention_action_count"] = int(local_control["intervention_action_count"]) + 1
                if runtime.browser_frames is not None and hasattr(runtime.browser_frames, "send_input"):
                    try:
                        await runtime.browser_frames.send_input(session_key, cmd.model_dump(mode="json"))
                    except (PermissionError, OSError) as exc:
                        await safe_send({"type": "control_rejected", "reason": str(exc)})
            elif msg_type == "navigate":
                if read_only_reason is not None:
                    await safe_send({"type": "control_rejected", "reason": read_only_reason})
                    continue
                if not local_control["takeover_active"]:
                    await safe_send({"type": "control_rejected", "reason": "takeover_not_active"})
                    continue
                try:
                    nav = BrowserNavigateCommand.model_validate(
                        {key: value for key, value in message.items() if key != "type"}
                    )
                except Exception:
                    await safe_send({"type": "control_rejected", "reason": "invalid_navigate"})
                    continue
                local_control["intervention_action_count"] = int(local_control["intervention_action_count"]) + 1
                if runtime.browser_frames is not None and hasattr(runtime.browser_frames, "send_navigate"):
                    try:
                        await runtime.browser_frames.send_navigate(session_key, nav.model_dump(mode="json"))
                    except (PermissionError, OSError) as exc:
                        await safe_send({"type": "control_rejected", "reason": str(exc)})
            elif msg_type == "picker":
                try:
                    req = ElementPickerRequest.model_validate(
                        {key: value for key, value in message.items() if key != "type"}
                    )
                except Exception:
                    continue
                if req.enabled and req.x is not None and req.y is not None:
                    picked = None
                    if runtime.browser_frames is not None and hasattr(runtime.browser_frames, "pick_element"):
                        picked = await runtime.browser_frames.pick_element(session_key, req.x, req.y)
                    if picked is not None:
                        await safe_send({"type": "picked_element", **picked})

    sender = asyncio.create_task(sender_loop())
    receiver = asyncio.create_task(receiver_loop())
    try:
        done, pending = await asyncio.wait({sender, receiver}, return_when=asyncio.FIRST_COMPLETED)
        stop_event.set()
        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
        for task in done:
            with contextlib.suppress(WebSocketDisconnect, asyncio.CancelledError):
                task.result()
    except WebSocketDisconnect:
        stop_event.set()
        sender.cancel()
        receiver.cancel()
        await asyncio.gather(sender, receiver, return_exceptions=True)
