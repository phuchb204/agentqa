from __future__ import annotations

import asyncio
import base64
import contextlib
import io
import time
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import UUID

from PIL import Image, ImageDraw
from pydantic import TypeAdapter

from agentqa.agent.browser.capture import MaskRegion
from agentqa.contracts.actions import ActionCommand, ActionOutcome, ActionReceipt
from agentqa.contracts.identity import LocatorAlternative, LocatorKind, TargetDescriptor
from agentqa.contracts.values import ValueExpr
from agentqa.platform.supervisor.commands import (
    ActionOverlayEvent,
    BrowserControlOp,
    CommandReceiptRecord,
    CommandRequest,
    CommandState,
    ControlStateSnapshot,
)
from agentqa.platform.supervisor.journal import JournalUnavailable, SessionNotOpen

VALUE_ADAPTER = TypeAdapter(ValueExpr)

SENSITIVE_REGION_JS = (
    "() => Array.from(document.querySelectorAll("
    '\'input[type=password], [data-sensitive="true"], [data-mask="true"]\''
    ")).map((el) => {"
    " const r = el.getBoundingClientRect();"
    " return {x: r.x, y: r.y, width: r.width, height: r.height}; })"
)

ELEMENT_PICKER_JS = (
    "({x, y}) => {"
    " const el = document.elementFromPoint(x, y);"
    " if (!el) return null;"
    " const r = el.getBoundingClientRect();"
    " const tag = (el.tagName || '').toLowerCase();"
    " const isPassword = tag === 'input' && (el.getAttribute('type') || '').toLowerCase() === 'password';"
    " const explicitRole = el.getAttribute('role');"
    " const roleMap = {button: 'button', a: 'link', textarea: 'textbox',"
    " select: 'combobox', h1: 'heading', h2: 'heading', h3: 'heading'};"
    " let role = explicitRole || roleMap[tag] || null;"
    " if (!role && tag === 'input') {"
    "   const t = (el.getAttribute('type') || 'text').toLowerCase();"
    "   role = t === 'checkbox' ? 'checkbox' : (t === 'radio' ? 'radio'"
    "     : (t === 'submit' || t === 'button' ? 'button' : 'textbox'));"
    " }"
    " const rawName = el.getAttribute('aria-label') || el.getAttribute('placeholder')"
    "   || el.getAttribute('title') || (el.innerText || '').trim().slice(0, 80) || '';"
    " const name = isPassword ? '[REDACTED]' : rawName;"
    " const testId = el.getAttribute('data-testid') || null;"
    " const elId = el.getAttribute('id') || null;"
    " let css = tag;"
    ' if (testId) css = `[data-testid="${testId}"]`;'
    " else if (elId) css = `#${elId}`;"
    " else if (el.className && typeof el.className === 'string') {"
    "   const firstCls = el.className.trim().split(/\\s+/)[0];"
    "   if (firstCls) css = `${tag}.${firstCls}`;"
    " }"
    " return {tag, role, name, test_id: testId, css_selector: css, is_password: isPassword,"
    "   box: {x: r.x, y: r.y, w: r.width, h: r.height}};"
    "}"
)


class ActionExecutor(Protocol):
    async def dispatch(self, command: ActionCommand) -> ActionReceipt: ...


@dataclass(frozen=True)
class RuntimeConfig:
    supervisor_id: str
    fence_epoch: int = 1
    lease_seconds: float = 30.0
    control_wait_seconds: float = 5.0


@dataclass
class SessionRuntime:
    view: dict[str, Any]
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    inflight_command: UUID | None = None
    last_heartbeat: float = field(default_factory=time.monotonic)


@dataclass
class RunInteractiveState:
    paused: bool = False
    takeover_active: bool = False
    takeover_by: str | None = None
    takeover_started_at: datetime | None = None
    read_only_reason: str | None = None
    step_budget: int = 0
    tainted_by_human: bool = False
    intervention_action_count: int = 0
    overlay_seq: int = 0
    latest_overlay: dict[str, Any] | None = None
    resume_event: asyncio.Event = field(default_factory=asyncio.Event)

    def __post_init__(self) -> None:
        if not self.paused:
            self.resume_event.set()

    def snapshot(self) -> ControlStateSnapshot:
        return ControlStateSnapshot(
            paused=self.paused,
            takeover_active=self.takeover_active,
            takeover_by=self.takeover_by,
            read_only_reason=self.read_only_reason,
            step_budget=self.step_budget,
            tainted_by_human=self.tainted_by_human,
            intervention_action_count=self.intervention_action_count,
        )


def mask_encoded_frame(
    image_bytes: bytes,
    regions: Iterable[MaskRegion],
    *,
    output_format: str = "jpeg",
    quality: int = 75,
) -> tuple[bytes, str, str]:
    normalized = output_format.lower()
    pil_format = {"jpeg": "JPEG", "jpg": "JPEG", "webp": "WEBP", "png": "PNG"}.get(normalized, "JPEG")
    canonical = {"JPEG": "jpeg", "WEBP": "webp", "PNG": "png"}[pil_format]
    media_type = f"image/{canonical}"
    with Image.open(io.BytesIO(image_bytes)) as source:
        image = source.convert("RGB")
    draw = ImageDraw.Draw(image)
    for region in regions:
        bounded = region.clamp(image.size)
        if bounded.width and bounded.height:
            draw.rectangle(
                [bounded.x, bounded.y, bounded.x + bounded.width, bounded.y + bounded.height],
                fill=(0, 0, 0),
            )
    buffer = io.BytesIO()
    if pil_format in ("JPEG", "WEBP"):
        image.save(buffer, format=pil_format, quality=quality)
    else:
        image.save(buffer, format="PNG")
    return buffer.getvalue(), canonical, media_type


def build_target_descriptor_from_dom(raw: dict[str, Any]) -> tuple[TargetDescriptor, str, dict[str, float]]:
    tag = str(raw.get("tag") or "element")
    role = str(raw["role"]) if raw.get("role") else None
    is_password = bool(raw.get("is_password", False))
    name_raw = str(raw.get("name") or "").strip()
    name = "[REDACTED]" if is_password else (name_raw or None)
    test_id = str(raw["test_id"]) if raw.get("test_id") else None
    css_selector = str(raw.get("css_selector") or tag)
    locators: list[LocatorAlternative] = []
    if test_id:
        locators.append(LocatorAlternative(kind=LocatorKind.TEST_ID, value=test_id))
    if role and name and not is_password:
        locators.append(LocatorAlternative(kind=LocatorKind.ROLE, value=f"{role}[name={name}]"))
    if name and not is_password:
        locators.append(LocatorAlternative(kind=LocatorKind.TEXT, value=name))
    if css_selector:
        locators.append(LocatorAlternative(kind=LocatorKind.CSS, value=css_selector))
    intent_parts = [part for part in (role or tag, name if not is_password else "password_field") if part]
    intent = ": ".join(intent_parts) if intent_parts else tag
    attributes: dict[str, str] = {"tag": tag}
    if test_id:
        attributes["data-testid"] = test_id
    descriptor = TargetDescriptor(
        intent=intent,
        role=role,
        name=name,
        attributes=attributes,
        locators=locators,
    )
    box_raw = raw.get("box") or {}
    box = {
        "x": float(box_raw.get("x", 0.0)),
        "y": float(box_raw.get("y", 0.0)),
        "w": float(box_raw.get("w", 0.0)),
        "h": float(box_raw.get("h", 0.0)),
    }
    preview_text = f"{role or tag} · {name}" if name else (role or tag)
    return descriptor, preview_text, box


class CdpScreencastController:
    def __init__(
        self,
        *,
        image_format: str = "jpeg",
        quality: int = 75,
        max_fps: int = 12,
    ) -> None:
        self._format = image_format.lower() if image_format.lower() in ("jpeg", "webp", "png") else "jpeg"
        self._quality = max(30, min(95, quality))
        self._max_fps = max(1, min(15, max_fps))
        self._min_interval = 1.0 / float(self._max_fps)
        self._sessions: dict[str, Any] = {}
        self._session_pages: dict[str, Any] = {}
        self._tasks: set[asyncio.Task[Any]] = set()
        self._frames: dict[str, dict[str, Any]] = {}
        self._last_sent_at: dict[str, float] = {}
        self._seq: dict[str, int] = {}
        self._active_tab: dict[str, str] = {}

    @property
    def image_format(self) -> str:
        return self._format

    @property
    def max_fps(self) -> int:
        return self._max_fps

    def set_active_tab(self, context_key: str, tab_id: str) -> None:
        self._active_tab[context_key] = tab_id

    def active_tab(self, context_key: str) -> str:
        return self._active_tab.get(context_key, "main")

    async def ensure_started(self, context_key: str, page: Any) -> bool:
        if context_key in self._sessions:
            if self._session_pages.get(context_key) is page:
                return True
            await self.stop(context_key)
        context = getattr(page, "context", None)
        new_cdp = getattr(context, "new_cdp_session", None)
        if not callable(new_cdp):
            return False
        try:
            cdp = await new_cdp(page)
        except Exception:
            return False
        self._sessions[context_key] = cdp
        self._session_pages[context_key] = page

        def _dispatch(event: dict[str, Any]) -> None:
            task = asyncio.create_task(self._on_screencast_frame(context_key, page, cdp, event))
            self._tasks.add(task)
            task.add_done_callback(self._tasks.discard)

        cdp.on("Page.screencastFrame", _dispatch)
        cdp_format = "jpeg" if self._format != "png" else "png"
        try:
            await cdp.send(
                "Page.startScreencast",
                {
                    "format": cdp_format,
                    "quality": self._quality,
                    "everyNthFrame": 1,
                },
            )
            return True
        except Exception:
            self._sessions.pop(context_key, None)
            self._session_pages.pop(context_key, None)
            return False

    async def stop(self, context_key: str) -> None:
        cdp = self._sessions.pop(context_key, None)
        self._session_pages.pop(context_key, None)
        if cdp is not None:
            with contextlib.suppress(Exception):
                await cdp.send("Page.stopScreencast")
            with contextlib.suppress(Exception):
                await cdp.detach()
        self._frames.pop(context_key, None)
        self._last_sent_at.pop(context_key, None)

    async def _on_screencast_frame(self, context_key: str, page: Any, cdp: Any, event: dict[str, Any]) -> None:
        session_id = event.get("sessionId")
        try:
            now = time.monotonic()
            last = self._last_sent_at.get(context_key, 0.0)
            if now - last < self._min_interval:
                return
            self._last_sent_at[context_key] = now
            raw_b64 = str(event.get("data", ""))
            if not raw_b64:
                return
            raw_bytes = base64.b64decode(raw_b64)
            regions = await self._sensitive_regions(page)
            masked_bytes, fmt, media_type = mask_encoded_frame(
                raw_bytes, regions, output_format=self._format, quality=self._quality
            )
            metadata = event.get("metadata") or {}
            viewport = page.viewport_size or {
                "width": int(metadata.get("deviceWidth", 0)),
                "height": int(metadata.get("deviceHeight", 0)),
            }
            tabs, active_tab_id = await self._collect_tabs(context_key, page)
            self._seq[context_key] = self._seq.get(context_key, 0) + 1
            encoded = base64.b64encode(masked_bytes).decode("ascii")
            self._frames[context_key] = {
                "seq": self._seq[context_key],
                "format": fmt,
                "media_type": media_type,
                "data_b64": encoded,
                "png_b64": encoded if fmt == "png" else "",
                "viewport": {"width": int(viewport.get("width", 0)), "height": int(viewport.get("height", 0))},
                "dpr": float(metadata.get("pageScaleFactor", 1.0) or 1.0),
                "url": str(getattr(page, "url", "") or ""),
                "title": await self._safe_title(page),
                "tabs": tabs,
                "active_tab_id": active_tab_id,
            }
        finally:
            if session_id is not None:
                with contextlib.suppress(Exception):
                    await cdp.send("Page.screencastFrameAck", {"sessionId": session_id})

    async def capture_frame(self, context_key: str, page: Any) -> dict[str, Any] | None:
        await self.ensure_started(context_key, page)
        cached = self._frames.get(context_key)
        if cached is not None:
            return cached
        try:
            shot_type = "png" if self._format == "png" else "jpeg"
            shot_kwargs: dict[str, Any] = {"type": shot_type}
            if shot_type == "jpeg":
                shot_kwargs["quality"] = self._quality
            raw_bytes = await page.screenshot(**shot_kwargs)
            regions = await self._sensitive_regions(page)
            masked_bytes, fmt, media_type = mask_encoded_frame(
                raw_bytes, regions, output_format=self._format, quality=self._quality
            )
        except Exception:
            return None
        self._seq[context_key] = self._seq.get(context_key, 0) + 1
        viewport = page.viewport_size or {}
        tabs, active_tab_id = await self._collect_tabs(context_key, page)
        encoded = base64.b64encode(masked_bytes).decode("ascii")
        frame = {
            "seq": self._seq[context_key],
            "format": fmt,
            "media_type": media_type,
            "data_b64": encoded,
            "png_b64": encoded if fmt == "png" else "",
            "viewport": {"width": int(viewport.get("width", 0)), "height": int(viewport.get("height", 0))},
            "dpr": 1.0,
            "url": str(getattr(page, "url", "") or ""),
            "title": await self._safe_title(page),
            "tabs": tabs,
            "active_tab_id": active_tab_id,
        }
        self._frames[context_key] = frame
        return frame

    async def _sensitive_regions(self, page: Any) -> list[MaskRegion]:
        try:
            boxes = await page.evaluate(SENSITIVE_REGION_JS)
        except Exception:
            return []
        if not isinstance(boxes, list):
            return []
        return [
            MaskRegion(x=int(box["x"]), y=int(box["y"]), width=int(box["width"]), height=int(box["height"]))
            for box in boxes
            if isinstance(box, dict)
        ]

    async def _safe_title(self, page: Any) -> str:
        try:
            return str(await page.title())
        except Exception:
            return ""

    async def _collect_tabs(self, context_key: str, active_page: Any) -> tuple[list[dict[str, Any]], str]:
        context = getattr(active_page, "context", None)
        pages = list(getattr(context, "pages", None) or [active_page])
        active_id = self._active_tab.get(context_key, "tab-0")
        tabs: list[dict[str, Any]] = []
        matched_active: str | None = None
        for index, page in enumerate(pages):
            tab_id = f"tab-{index}"
            is_active = page is active_page
            if is_active:
                matched_active = tab_id
            tabs.append(
                {
                    "tab_id": tab_id,
                    "url": str(getattr(page, "url", "") or ""),
                    "title": await self._safe_title(page),
                    "active": is_active,
                }
            )
        resolved_active = matched_active or (tabs[0]["tab_id"] if tabs else active_id)
        return tabs, resolved_active


class SupervisorRuntime:
    def __init__(
        self,
        journal: Any,
        executor: ActionExecutor,
        config: RuntimeConfig,
    ) -> None:
        self._journal = journal
        self._executor = executor
        self._config = config
        self._sessions: dict[str, SessionRuntime] = {}
        self._interactive: dict[str, RunInteractiveState] = {}

    @property
    def config(self) -> RuntimeConfig:
        return self._config

    @property
    def journal(self) -> Any:
        return self._journal

    def interactive_state(self, run_key: str) -> RunInteractiveState:
        state = self._interactive.get(run_key)
        if state is None:
            state = RunInteractiveState()
            self._interactive[run_key] = state
        return state

    def set_read_only(self, run_key: str, reason: str | None) -> dict[str, Any]:
        state = self.interactive_state(run_key)
        state.read_only_reason = reason
        return state.snapshot().model_dump(mode="json")

    def control_state(self, run_key: str) -> dict[str, Any]:
        return self.interactive_state(run_key).snapshot().model_dump(mode="json")

    def apply_browser_control(
        self,
        run_key: str,
        op: str,
        *,
        actor: str,
        read_only_reason: str | None = None,
    ) -> dict[str, Any]:
        state = self.interactive_state(run_key)
        effective_reason = state.read_only_reason or read_only_reason
        if effective_reason is not None:
            raise PermissionError(effective_reason)
        command = BrowserControlOp(op)
        intervention: dict[str, Any] | None = None
        if command == BrowserControlOp.PAUSE:
            state.paused = True
            state.resume_event.clear()
        elif command == BrowserControlOp.STEP:
            state.paused = True
            state.step_budget += 1
            state.resume_event.set()
        elif command == BrowserControlOp.TAKE_CONTROL:
            state.paused = True
            state.takeover_active = True
            state.takeover_by = actor
            state.takeover_started_at = datetime.now(UTC)
            state.tainted_by_human = True
            state.resume_event.clear()
            intervention = {
                "phase": "started",
                "actor": actor,
                "started_at": state.takeover_started_at.isoformat(),
                "ended_at": None,
                "action_count": state.intervention_action_count,
                "tainted_by_human": True,
            }
        elif command == BrowserControlOp.RELEASE_CONTROL:
            if state.takeover_active:
                ended_at = datetime.now(UTC)
                intervention = {
                    "phase": "ended",
                    "actor": state.takeover_by or actor,
                    "started_at": (state.takeover_started_at or ended_at).isoformat(),
                    "ended_at": ended_at.isoformat(),
                    "action_count": state.intervention_action_count,
                    "tainted_by_human": True,
                }
            state.takeover_active = False
            state.takeover_by = None
            state.paused = False
            state.resume_event.set()
        elif command == BrowserControlOp.RESUME:
            if state.takeover_active:
                ended_at = datetime.now(UTC)
                intervention = {
                    "phase": "ended",
                    "actor": state.takeover_by or actor,
                    "started_at": (state.takeover_started_at or ended_at).isoformat(),
                    "ended_at": ended_at.isoformat(),
                    "action_count": state.intervention_action_count,
                    "tainted_by_human": True,
                }
                state.takeover_active = False
                state.takeover_by = None
            state.paused = False
            state.resume_event.set()
        return {
            "control_state": state.snapshot().model_dump(mode="json"),
            "intervention": intervention,
        }

    def record_human_input(self, run_key: str) -> int:
        state = self.interactive_state(run_key)
        if state.read_only_reason is not None:
            raise PermissionError(state.read_only_reason)
        if not state.takeover_active:
            raise PermissionError("takeover_not_active")
        state.tainted_by_human = True
        state.intervention_action_count += 1
        return state.intervention_action_count

    async def wait_if_paused(self, run_key: str) -> None:
        state = self._interactive.get(run_key)
        if state is None:
            return
        while state.paused:
            if state.step_budget > 0:
                state.step_budget -= 1
                if state.step_budget == 0:
                    state.resume_event.clear()
                return
            await state.resume_event.wait()

    def publish_overlay(self, run_key: str, overlay: ActionOverlayEvent) -> dict[str, Any]:
        state = self.interactive_state(run_key)
        state.overlay_seq += 1
        payload = overlay.model_dump(mode="json")
        payload["overlay_seq"] = state.overlay_seq
        state.latest_overlay = payload
        return payload

    def latest_overlay(self, run_key: str) -> dict[str, Any] | None:
        state = self._interactive.get(run_key)
        return state.latest_overlay if state is not None else None

    async def receipts(self, attempt_id: UUID) -> list[dict[str, Any]]:
        return [record.as_dict() for record in await self._journal.receipts(attempt_id)]

    async def session_view(self, session_key: str) -> dict[str, Any] | None:
        return await self._journal.session_view(session_key)

    async def open_session(
        self,
        *,
        run_id: UUID,
        attempt_id: UUID,
        session_key: str,
        fence_epoch: int,
        scene_version: int = 1,
    ) -> dict[str, Any]:
        view = await self._journal.open_session(
            run_id=run_id,
            attempt_id=attempt_id,
            session_key=session_key,
            fence_epoch=fence_epoch,
            scene_version=scene_version,
        )
        self._sessions.setdefault(session_key, SessionRuntime(view=view))
        return view

    async def execute(self, request: CommandRequest) -> CommandReceiptRecord:
        try:
            prepared = await self._journal.prepare(request)
        except JournalUnavailable:
            return _local_receipt(request, CommandState.REJECTED, "rejected", "db_unavailable")
        except SessionNotOpen:
            return _local_receipt(request, CommandState.REJECTED, "rejected", "session_not_open")
        if prepared.state != CommandState.PREPARED.value:
            return prepared
        session = self._sessions.get(request.session_key)
        if session is None:
            return _local_receipt(request, CommandState.REJECTED, "rejected", "session_not_registered")
        async with session.lock:
            try:
                admitted = await self._journal.admit(
                    request.command_id,
                    fence_epoch=request.fence_epoch,
                    control_revision=request.control_revision,
                    expected_observation_version=request.expected_observation_version,
                )
            except JournalUnavailable:
                return _local_receipt(request, CommandState.REJECTED, "rejected", "db_unavailable")
            if admitted.state != CommandState.ACCEPTED.value:
                return admitted
            try:
                await self._journal.mark_dispatched(request.command_id, fence_epoch=request.fence_epoch)
            except JournalUnavailable:
                return _local_receipt(request, CommandState.REJECTED, "rejected", "db_unavailable_pre_dispatch")
            except Exception as exc:
                return await self._journal.mark_unknown(
                    request.command_id,
                    fence_epoch=request.fence_epoch,
                    reason=f"dispatch_record_error:{type(exc).__name__}",
                )
            session.inflight_command = request.command_id
            try:
                receipt = await self._executor.dispatch(self._action_command(request))
            except Exception as exc:
                return await self._mark_unknown(request, f"executor_error:{type(exc).__name__}")
            finally:
                session.inflight_command = None
            evidence = list(receipt.evidence_refs)
            if receipt.outcome == ActionOutcome.SUCCEEDED:
                return await self._journal.settle(
                    request.command_id, fence_epoch=request.fence_epoch, outcome="succeeded", evidence=evidence
                )
            if receipt.outcome == ActionOutcome.UNKNOWN:
                return await self._journal.mark_unknown(
                    request.command_id, fence_epoch=request.fence_epoch, reason="outcome_unknown"
                )
            return await self._journal.settle(
                request.command_id,
                fence_epoch=request.fence_epoch,
                outcome="failed",
                evidence=evidence or ["action_failed"],
                reason="action_failed",
            )

    async def heartbeat(self, session_key: str) -> bool:
        session = self._sessions.get(session_key)
        try:
            alive = await self._journal.heartbeat(session_key)
        except JournalUnavailable:
            return False
        if alive and session is not None:
            session.last_heartbeat = time.monotonic()
        return alive

    async def close_session(self, session_key: str, *, reason: str, quarantine: bool = False) -> dict[str, Any]:
        self._sessions.pop(session_key, None)
        return await self._journal.close_session(session_key, reason=reason, quarantine=quarantine)

    async def apply_control(self, control_id: UUID, *, reason: str = "barrier_applied") -> dict[str, Any]:
        uncertain: list[UUID] = []
        for session in list(self._sessions.values()):
            acquired = False
            try:
                await asyncio.wait_for(session.lock.acquire(), timeout=self._config.control_wait_seconds)
                acquired = True
            except TimeoutError:
                if session.inflight_command is not None:
                    command_id = session.inflight_command
                    with contextlib.suppress(Exception):
                        await self._journal.mark_unknown(
                            command_id,
                            fence_epoch=self._config.fence_epoch,
                            reason="cancel_bound_exceeded",
                        )
                    uncertain.append(command_id)
            finally:
                if acquired:
                    session.lock.release()
        await self._journal.mark_control_effective(control_id, reason=reason)
        return {"effective": True, "uncertain_commands": [str(item) for item in uncertain]}

    async def monitor(self, stop: asyncio.Event) -> None:
        while not stop.is_set():
            await asyncio.sleep(0.2)
            now = time.monotonic()
            for session_key, session in list(self._sessions.items()):
                if now - session.last_heartbeat > self._config.lease_seconds:
                    with contextlib.suppress(Exception):
                        await self.close_session(session_key, reason="lease_lost", quarantine=True)

    async def _mark_unknown(self, request: CommandRequest, reason: str) -> CommandReceiptRecord:
        try:
            return await self._journal.mark_unknown(request.command_id, fence_epoch=request.fence_epoch, reason=reason)
        except JournalUnavailable:
            return _local_receipt(request, CommandState.UNKNOWN, "unknown", "db_unavailable_after_dispatch")

    def _action_command(self, request: CommandRequest) -> ActionCommand:
        payload = request.payload
        target = TargetDescriptor.model_validate(payload["target"]) if payload.get("target") else None
        value = VALUE_ADAPTER.validate_python(payload["value"]) if payload.get("value") is not None else None
        return ActionCommand(
            command_id=request.command_id,
            run_id=request.run_id,
            attempt_id=request.attempt_id,
            fence_epoch=request.fence_epoch,
            expected_observation_version=request.expected_observation_version,
            operation=request.operation,
            target=target,
            value=value,
            page_key=str(payload.get("page_key", "main")),
            frame_key=payload.get("frame_key"),
            secret_grant_refs=list(payload.get("secret_grant_refs", [])),
        )


def _local_receipt(request: CommandRequest, state: CommandState, outcome: str, reason: str) -> CommandReceiptRecord:
    return CommandReceiptRecord(
        command_id=request.command_id,
        session_id=None,
        state=state.value,
        outcome=outcome,
        fence_epoch=request.fence_epoch,
        input_digest="",
        evidence=[reason],
        reason=reason,
    )
