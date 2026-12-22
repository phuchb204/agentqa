from __future__ import annotations

import asyncio
import base64
import contextlib
import hashlib
import ipaddress
import os
import re
import sys
import threading
import time
import urllib.parse
from collections.abc import Coroutine
from dataclasses import dataclass, field
from typing import Any, TypeVar

from agentqa.platform.security.egress import EgressDenied, EgressPolicy, system_resolver
from agentqa.platform.supervisor.entrypoint import parse_endpoint
from agentqa.platform.supervisor.runtime import (
    SENSITIVE_REGION_JS,
    MaskRegion,
    build_target_descriptor_from_dom,
    mask_encoded_frame,
)

T = TypeVar("T")

INSPECT_ELEMENT_JS = (
    "({x, y}) => {"
    " const el = document.elementFromPoint(x, y);"
    " if (!el) return null;"
    " const r = el.getBoundingClientRect();"
    " const tag = (el.tagName || '').toLowerCase();"
    " const isPassword = tag === 'input' && (el.getAttribute('type') || '').toLowerCase() === 'password';"
    " const explicitRole = el.getAttribute('role');"
    " const roleMap = {button: 'button', a: 'link', textarea: 'textbox',"
    " select: 'combobox', h1: 'heading', h2: 'heading', h3: 'heading',"
    " img: 'img', nav: 'navigation', main: 'main', header: 'banner', footer: 'contentinfo'};"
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
    " let clsPart = '';"
    " if (el.className && typeof el.className === 'string') {"
    "   const parts = el.className.trim().split(/\\s+/).filter(Boolean).slice(0, 2);"
    "   if (parts.length) clsPart = '.' + parts.join('.');"
    " }"
    " const selectorLabel = elId ? `${tag}#${elId}${clsPart}` : `${tag}${clsPart}`;"
    " let css = tag;"
    ' if (testId) css = `[data-testid="${testId}"]`;'
    " else if (elId) css = `#${elId}`;"
    " else if (clsPart) css = `${tag}${clsPart}`;"
    " const focusable = el.tabIndex >= 0 || ['a','button','input','select','textarea'].includes(tag);"
    " return {tag, role, name, test_id: testId, css_selector: css, selector_label: selectorLabel,"
    "   focusable, is_password: isPassword,"
    "   box: {x: r.x, y: r.y, w: r.width, h: r.height}};"
    "}"
)

DEFAULT_VIEWPORT = {"width": 1280, "height": 800}
MAX_TABS_PER_WORKSPACE = 8

SNAPSHOT_PAGE_JS = (
    "() => {"
    " const nodes = Array.from(document.querySelectorAll("
    '\'a, button, input, textarea, select, [role="button"], [role="link"], [role="textbox"], [data-testid]\''
    " ));"
    " const items = [];"
    " for (const el of nodes) {"
    "   if (items.length >= 40) break;"
    "   const r = el.getBoundingClientRect();"
    "   if (r.width < 4 || r.height < 4 || r.bottom < 0 || r.right < 0) continue;"
    "   const tag = (el.tagName || '').toLowerCase();"
    "   const isPwd = tag === 'input' && (el.getAttribute('type') || '').toLowerCase() === 'password';"
    "   const testId = el.getAttribute('data-testid') || null;"
    "   const elId = el.getAttribute('id') || null;"
    "   const role = el.getAttribute('role') || (tag === 'a' ? 'link' : tag === 'button' ? 'button' : tag);"
    "   const rawName = el.getAttribute('aria-label') || el.getAttribute('placeholder')"
    "     || el.getAttribute('title') || (el.innerText || '').trim().slice(0, 60) || '';"
    "   const name = isPwd ? '[REDACTED]' : rawName;"
    "   let selector = tag;"
    '   if (testId) selector = `[data-testid="${testId}"]`;'
    "   else if (elId) selector = `#${elId}`;"
    "   items.push({tag, role, name, selector, test_id: testId,"
    "     box: {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)}});"
    " }"
    " return items;"
    "}"
)


def _is_private_or_local_ip(addr: str) -> bool:
    try:
        ip = ipaddress.ip_address(addr.strip("[]"))
    except ValueError:
        return True
    return ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast


def _looks_like_host_or_url(value: str) -> bool:
    if any(ch.isspace() for ch in value):
        return False
    first_segment = value.split("/", 1)[0].lower()
    if first_segment.startswith(("localhost", "127.0.0.1", "[::1]")):
        return True
    return "." in first_segment and not first_segment.startswith(".") and not first_segment.endswith(".")


def normalize_browser_url(raw_url: str, *, allow_local: bool) -> str:
    trimmed = raw_url.strip()
    if not trimmed or trimmed == "about:blank":
        return "about:blank"
    if "://" not in trimmed:
        lower = trimmed.lower()
        if lower.startswith(("javascript:", "data:", "vbscript:", "file:", "blob:", "chrome:", "about:")):
            raise ValueError("Chỉ hỗ trợ giao thức http:// hoặc https://")
        if not _looks_like_host_or_url(trimmed):
            encoded = urllib.parse.quote_plus(trimmed)
            trimmed = f"https://duckduckgo.com/?q={encoded}"
        else:
            trimmed = (
                f"http://{trimmed}" if lower.startswith(("localhost", "127.0.0.1", "[::1]")) else f"https://{trimmed}"
            )
    parsed = urllib.parse.urlparse(trimmed)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("Chỉ hỗ trợ giao thức http:// hoặc https://")
    try:
        _ = parsed.port
    except ValueError as exc:
        raise ValueError("Cổng URL không hợp lệ") from exc
    host = (parsed.hostname or "").strip().lower()
    if not host:
        raise ValueError("URL không hợp lệ")
    if not allow_local:
        if host in ("localhost", "0.0.0.0", "::1") or host.endswith((".local", ".internal")):
            raise ValueError("URL nội bộ bị chặn trên môi trường dùng chung")
        try:
            addresses = system_resolver(host)
        except OSError as exc:
            raise ValueError(f"Không thể phân giải host {host}") from exc
        if any(_is_private_or_local_ip(addr) for addr in addresses):
            raise ValueError("URL nội bộ hoặc địa chỉ private bị chặn")
    return trimmed


@dataclass
class _TabEntry:
    tab_id: str
    page: Any


@dataclass
class _WorkspaceBrowserSession:
    context: Any
    tabs: list[_TabEntry] = field(default_factory=list)
    active_tab_id: str = "tab-0"
    next_tab_seq: int = 1
    frame_seq: int = 0
    last_frame_hash: str = ""
    viewport: dict[str, int] = field(default_factory=lambda: dict(DEFAULT_VIEWPORT))
    overlay_seq: int = 0
    latest_overlay: dict[str, Any] | None = None
    last_cursor: dict[str, float] = field(default_factory=lambda: {"x": 640.0, "y": 400.0})
    cdp_session: Any = None
    cdp_tab_id: str | None = None
    latest_frame: dict[str, Any] | None = None
    cached_tabs: list[dict[str, Any]] = field(default_factory=list)
    cached_title: str = "Tab mới"
    last_meta_refresh: float = 0.0
    last_cdp_frame_at: float = 0.0
    move_seq: int = 0
    frame_tasks: set[asyncio.Task[Any]] = field(default_factory=set)

    def active_tab(self) -> _TabEntry:
        for tab in self.tabs:
            if tab.tab_id == self.active_tab_id:
                return tab
        return self.tabs[0]


class WorkspaceBrowserEngine:
    def __init__(self, *, allow_local: bool = True) -> None:
        self._allow_local = allow_local
        self._thread: threading.Thread | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._loop_ready = threading.Event()
        self._start_lock = threading.Lock()
        self._playwright: Any = None
        self._browser: Any = None
        self._browser_start: asyncio.Task[Any] | None = None
        self._sessions: dict[str, _WorkspaceBrowserSession] = {}
        self._session_starts: dict[str, asyncio.Task[_WorkspaceBrowserSession]] = {}
        self._closed = False

    def _ensure_loop(self) -> asyncio.AbstractEventLoop:
        if self._loop is not None and self._loop.is_running():
            return self._loop
        with self._start_lock:
            if self._loop is not None and self._loop.is_running():
                return self._loop
            self._loop_ready.clear()

            def _runner() -> None:
                loop = asyncio.ProactorEventLoop() if sys.platform == "win32" else asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                self._loop = loop
                self._loop_ready.set()
                try:
                    loop.run_forever()
                finally:
                    loop.close()

            self._thread = threading.Thread(target=_runner, name="agentqa-browser-loop", daemon=True)
            self._thread.start()
            self._loop_ready.wait(timeout=5.0)
            assert self._loop is not None
            return self._loop

    async def _submit(self, coro: Coroutine[Any, Any, T]) -> T:
        if self._closed:
            coro.close()
            raise RuntimeError("Browser engine đã đóng")
        loop = self._ensure_loop()
        future = asyncio.run_coroutine_threadsafe(coro, loop)
        return await asyncio.wrap_future(future)

    async def _start_browser(self) -> Any:
        from playwright.async_api import async_playwright

        self._playwright = await async_playwright().start()
        try:
            self._browser = await self._playwright.chromium.launch(headless=True)
        except BaseException:
            await self._playwright.stop()
            self._playwright = None
            raise
        return self._browser

    async def explore_page(self, url: str) -> dict:
        return await self._submit(self._explore_page(url))

    async def _explore_page(self, url: str) -> dict:
        safe = normalize_browser_url(url, allow_local=self._allow_local)
        policy = EgressPolicy(
            parse_endpoint(item.strip()) for item in os.getenv("AGENTQA_TEST_ORIGINS", "").split(",") if item.strip()
        )
        base = urllib.parse.urlsplit(safe)

        def permitted(target: str) -> bool:
            parsed = urllib.parse.urlsplit(target)
            return (
                parsed.scheme in ("https", "http")
                and parsed.scheme == base.scheme
                and parsed.hostname == base.hostname
                and (parsed.port or (443 if parsed.scheme == "https" else 80))
                == (base.port or (443 if base.scheme == "https" else 80))
                and parsed.username is None
                and not parsed.query
                and not parsed.fragment
                and not re.search(
                    r"(logout|sign[-_]?out|delete|destroy|remove|reset|unsubscribe|revoke|token|password)",
                    urllib.parse.unquote(parsed.path),
                    re.I,
                )
            )

        if not permitted(safe):
            raise ValueError("Đường dẫn không phù hợp để khảo sát")

        async def inspect_request(route: Any) -> None:
            request = route.request
            if (
                request.method not in ("GET", "HEAD")
                or request.resource_type not in ("document", "stylesheet", "script", "font", "xhr", "fetch")
                or not permitted(request.url)
            ):
                await route.abort()
                return
            try:
                await asyncio.to_thread(policy.check_url, request.url)
                result = await route.fetch(max_redirects=0, timeout=8000)
            except EgressDenied:
                await route.abort()
                return
            if 300 <= result.status < 400:
                await route.abort()
            else:
                await route.fulfill(response=result)

        browser = await self._ensure_browser()
        context = await browser.new_context(service_workers="block", accept_downloads=False)
        try:
            await context.route("**/*", inspect_request)
            await context.route_web_socket("**/*", lambda socket: socket.close())
            page = await context.new_page()
            response = await page.goto(safe, timeout=12000, wait_until="domcontentloaded")
            if not response or not response.ok:
                raise ValueError("Trang không truy cập được")
            data = await page.evaluate("""() => ({
                title:document.title.slice(0,140), forms:document.forms.length,
                links:Array.from(document.links).slice(0,100).map(a=>a.href),
                controls:Array.from(document.querySelectorAll('a[href],button,select,textarea,input:not([type=hidden]):not([type=password])'))
                .filter(e=>e.getClientRects().length).slice(0,40).map(e=>({
                    role:e.getAttribute('role')||({A:'link',BUTTON:'button',SELECT:'combobox'}[e.tagName]||e.type||'textbox'),
                    name:(e.getAttribute('aria-label')||e.labels?.[0]?.innerText||e.innerText||e.placeholder||'').trim().slice(0,90)
                }))
            })""")
            data["links"] = [link for link in data["links"] if permitted(link) and len(link) < 512]
            return data
        finally:
            await context.close()

    async def _ensure_browser(self) -> Any:
        if self._closed:
            raise RuntimeError("Browser engine đã đóng")
        if self._browser is not None:
            return self._browser
        if self._browser_start is None:
            self._browser_start = asyncio.create_task(self._start_browser())
        startup = self._browser_start
        try:
            return await asyncio.shield(startup)
        finally:
            if startup.done() and self._browser_start is startup:
                self._browser_start = None

    async def _ensure_session(self, workspace_key: str) -> _WorkspaceBrowserSession:
        if self._closed:
            raise RuntimeError("Browser engine đã đóng")
        session = self._sessions.get(workspace_key)
        if session is not None and session.tabs:
            return session
        if workspace_key not in self._session_starts:
            self._session_starts[workspace_key] = asyncio.create_task(self._start_session(workspace_key))
        startup = self._session_starts[workspace_key]
        try:
            return await asyncio.shield(startup)
        finally:
            if startup.done() and self._session_starts.get(workspace_key) is startup:
                self._session_starts.pop(workspace_key)

    async def _start_session(self, workspace_key: str) -> _WorkspaceBrowserSession:
        browser = await self._ensure_browser()
        context = await browser.new_context(viewport=dict(DEFAULT_VIEWPORT))
        try:
            page = await context.new_page()
            page.set_default_timeout(15000)
            session = _WorkspaceBrowserSession(
                context=context,
                tabs=[_TabEntry(tab_id="tab-0", page=page)],
                active_tab_id="tab-0",
                next_tab_seq=1,
            )
            await self._ensure_screencast(session)
        except BaseException:
            await context.close()
            raise
        self._sessions[workspace_key] = session
        return session

    async def _detach_screencast(self, session: _WorkspaceBrowserSession) -> None:
        cdp = session.cdp_session
        session.cdp_session = None
        session.cdp_tab_id = None
        if cdp is not None:
            with contextlib.suppress(Exception):
                await cdp.send("Page.stopScreencast")
            with contextlib.suppress(Exception):
                await cdp.detach()

    async def _ensure_screencast(self, session: _WorkspaceBrowserSession) -> None:
        tab = session.active_tab()
        if session.cdp_session is not None and session.cdp_tab_id == tab.tab_id:
            return
        await self._detach_screencast(session)
        new_cdp = getattr(session.context, "new_cdp_session", None)
        if not callable(new_cdp):
            return
        try:
            cdp = await new_cdp(tab.page)
        except Exception:
            return
        session.cdp_session = cdp
        session.cdp_tab_id = tab.tab_id
        tab_id = tab.tab_id
        page = tab.page

        def _handle_frame(event: dict[str, Any]) -> None:
            if session.cdp_session is not cdp or session.cdp_tab_id != tab_id:
                return
            task = asyncio.create_task(self._on_cdp_frame(session, page, cdp, event))
            session.frame_tasks.add(task)
            task.add_done_callback(session.frame_tasks.discard)

        cdp.on("Page.screencastFrame", _handle_frame)
        try:
            await cdp.send(
                "Page.startScreencast",
                {
                    "format": "jpeg",
                    "quality": 65,
                    "maxWidth": int(session.viewport["width"]),
                    "maxHeight": int(session.viewport["height"]),
                    "everyNthFrame": 1,
                },
            )
        except Exception:
            await self._detach_screencast(session)

    async def _refresh_metadata(self, session: _WorkspaceBrowserSession, page: Any) -> None:
        session.last_meta_refresh = time.monotonic()
        session.cached_tabs = await self._tabs_metadata(session)
        with contextlib.suppress(Exception):
            session.cached_title = await page.title() or ""

    async def _on_cdp_frame(
        self,
        session: _WorkspaceBrowserSession,
        page: Any,
        cdp: Any,
        event: dict[str, Any],
    ) -> None:
        sid = event.get("sessionId")
        try:
            now = time.monotonic()
            if now - session.last_cdp_frame_at < 0.04:
                return
            session.last_cdp_frame_at = now
            raw_b64 = str(event.get("data") or "")
            if not raw_b64:
                return
            if now - session.last_meta_refresh >= 0.6 or not session.cached_tabs:
                await self._refresh_metadata(session, page)
            data_b64 = raw_b64
            fmt = "jpeg"
            media_type = "image/jpeg"
            with contextlib.suppress(Exception):
                raw_regions = await page.evaluate(SENSITIVE_REGION_JS)
                if isinstance(raw_regions, list) and raw_regions:
                    regions = [
                        MaskRegion(
                            x=float(item.get("x", 0.0)),
                            y=float(item.get("y", 0.0)),
                            w=float(item.get("w", 0.0)),
                            h=float(item.get("h", 0.0)),
                        )
                        for item in raw_regions
                        if isinstance(item, dict)
                    ]
                    if regions:
                        masked_bytes, fmt, media_type = mask_encoded_frame(
                            base64.b64decode(raw_b64), regions, output_format="jpeg", quality=65
                        )
                        data_b64 = base64.b64encode(masked_bytes).decode("ascii")
            url = ""
            with contextlib.suppress(Exception):
                url = page.url or "about:blank"
            vp = page.viewport_size or session.viewport
            session.frame_seq += 1
            session.latest_frame = {
                "type": "frame",
                "seq": session.frame_seq,
                "format": fmt,
                "media_type": media_type,
                "data_b64": data_b64,
                "viewport": {"width": int(vp["width"]), "height": int(vp["height"])},
                "dpr": 1.0,
                "url": url,
                "title": session.cached_title or url or "Tab mới",
                "tabs": session.cached_tabs,
                "active_tab_id": session.active_tab_id,
            }
        finally:
            if sid is not None:
                with contextlib.suppress(Exception):
                    await cdp.send("Page.screencastFrameAck", {"sessionId": sid})

    def latest_frame_if_newer(self, workspace_key: str, after_seq: int) -> dict[str, Any] | None:
        session = self._sessions.get(workspace_key)
        if session is None or session.latest_frame is None:
            return None
        if int(session.latest_frame.get("seq", 0)) <= after_seq:
            return None
        return session.latest_frame

    async def _tabs_metadata(self, session: _WorkspaceBrowserSession) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = []
        for tab in session.tabs:
            url = ""
            title = ""
            with contextlib.suppress(Exception):
                url = tab.page.url or "about:blank"
            with contextlib.suppress(Exception):
                title = await tab.page.title() or ""
            result.append(
                {
                    "tab_id": tab.tab_id,
                    "url": url,
                    "title": title or url or "Tab mới",
                    "active": tab.tab_id == session.active_tab_id,
                }
            )
        return result

    async def _capture_frame(
        self, workspace_key: str, *, force: bool = False, quality: int = 68
    ) -> dict[str, Any] | None:
        session = await self._ensure_session(workspace_key)
        await self._ensure_screencast(session)
        tab = session.active_tab()
        page = tab.page
        if not force and session.cdp_session is not None and session.latest_frame is not None:
            return None
        await self._refresh_metadata(session, page)
        raw_bytes = await page.screenshot(type="jpeg", quality=quality)
        masked_bytes, fmt, media_type = raw_bytes, "jpeg", "image/jpeg"

        tabs = session.cached_tabs
        url = ""
        with contextlib.suppress(Exception):
            url = page.url or "about:blank"
        title = session.cached_title

        digest = hashlib.blake2b(
            masked_bytes + f"|{url}|{title}|{session.active_tab_id}|{len(tabs)}".encode(),
            digest_size=12,
        ).hexdigest()
        if not force and digest == session.last_frame_hash:
            return None
        session.last_frame_hash = digest
        session.frame_seq += 1
        vp = page.viewport_size or session.viewport
        frame = {
            "type": "frame",
            "seq": session.frame_seq,
            "format": fmt,
            "media_type": media_type,
            "data_b64": base64.b64encode(masked_bytes).decode("ascii"),
            "viewport": {"width": int(vp["width"]), "height": int(vp["height"])},
            "dpr": 1.0,
            "url": url,
            "title": title or url or "Tab mới",
            "tabs": tabs,
            "active_tab_id": session.active_tab_id,
        }
        session.latest_frame = frame
        return frame

    async def _navigate(
        self,
        workspace_key: str,
        op: str,
        *,
        url: str | None = None,
        tab_id: str | None = None,
    ) -> dict[str, Any]:
        session = await self._ensure_session(workspace_key)
        if op == "new_tab":
            if len(session.tabs) >= MAX_TABS_PER_WORKSPACE:
                raise ValueError(f"Tối đa {MAX_TABS_PER_WORKSPACE} tab trong trình duyệt")
            new_id = f"tab-{session.next_tab_seq}"
            session.next_tab_seq += 1
            page = await session.context.new_page()
            page.set_default_timeout(15000)
            session.tabs.append(_TabEntry(tab_id=new_id, page=page))
            session.active_tab_id = new_id
            if url:
                safe_url = normalize_browser_url(url, allow_local=self._allow_local)
                if safe_url != "about:blank":
                    await page.goto(safe_url, wait_until="domcontentloaded", timeout=15000)
        elif op == "close_tab":
            target_id = tab_id or session.active_tab_id
            if len(session.tabs) <= 1:
                await session.active_tab().page.goto("about:blank")
            else:
                for idx, entry in enumerate(session.tabs):
                    if entry.tab_id == target_id:
                        with contextlib.suppress(Exception):
                            await entry.page.close()
                        session.tabs.pop(idx)
                        if session.active_tab_id == target_id:
                            session.active_tab_id = session.tabs[max(0, idx - 1)].tab_id
                        break
        elif op == "switch_tab" and tab_id:
            if any(t.tab_id == tab_id for t in session.tabs):
                session.active_tab_id = tab_id
                with contextlib.suppress(Exception):
                    await session.active_tab().page.bring_to_front()
        elif op == "goto" and url is not None:
            safe_url = normalize_browser_url(url, allow_local=self._allow_local)
            page = session.active_tab().page
            if safe_url == "about:blank":
                await page.goto("about:blank")
            else:
                await page.goto(safe_url, wait_until="domcontentloaded", timeout=15000)
        elif op == "back":
            with contextlib.suppress(Exception):
                await session.active_tab().page.go_back(wait_until="domcontentloaded", timeout=10000)
        elif op == "forward":
            with contextlib.suppress(Exception):
                await session.active_tab().page.go_forward(wait_until="domcontentloaded", timeout=10000)
        elif op == "reload":
            with contextlib.suppress(Exception):
                await session.active_tab().page.reload(wait_until="domcontentloaded", timeout=15000)
        await self._ensure_screencast(session)
        frame = await self._capture_frame(workspace_key, force=True)
        assert frame is not None
        return frame

    async def _send_input(self, workspace_key: str, command: dict[str, Any], move_ticket: int = 0) -> None:
        session = await self._ensure_session(workspace_key)
        page = session.active_tab().page
        kind = str(command.get("kind") or "")
        if kind == "mouse_move":
            if move_ticket and move_ticket < session.move_seq:
                return
            x, y = float(command.get("x", 0)), float(command.get("y", 0))
            await page.mouse.move(x, y)
        elif kind == "mouse_down":
            x, y = float(command.get("x", 0)), float(command.get("y", 0))
            button = str(command.get("button") or "left")
            if button not in ("left", "right", "middle"):
                button = "left"
            await page.mouse.move(x, y)
            await page.mouse.down(button=button)
        elif kind == "mouse_up":
            x, y = float(command.get("x", 0)), float(command.get("y", 0))
            button = str(command.get("button") or "left")
            if button not in ("left", "right", "middle"):
                button = "left"
            await page.mouse.move(x, y)
            await page.mouse.up(button=button)
        elif kind == "wheel":
            dx = float(command.get("delta_x", 0))
            dy = float(command.get("delta_y", 0))
            await page.mouse.wheel(dx, dy)
        elif kind == "key_down":
            key = str(command.get("key") or "")
            if key:
                await page.keyboard.down(key)
        elif kind == "key_up":
            key = str(command.get("key") or "")
            if key:
                await page.keyboard.up(key)
        elif kind == "type_text":
            text = str(command.get("text") or "")
            if text:
                await page.keyboard.insert_text(text)
        elif kind == "resize":
            width = max(360, min(1920, int(command.get("width", 1280))))
            height = max(320, min(1200, int(command.get("height", 800))))
            session.viewport = {"width": width, "height": height}
            await page.set_viewport_size(session.viewport)

    def _publish_overlay(
        self,
        session: _WorkspaceBrowserSession,
        *,
        action_kind: str,
        label: str,
        status: str,
        target_box: dict[str, float] | None = None,
        cursor: dict[str, float] | None = None,
    ) -> dict[str, Any]:
        if cursor is not None:
            resolved_cursor = {"x": float(cursor["x"]), "y": float(cursor["y"])}
            session.last_cursor = resolved_cursor
        elif target_box is not None:
            resolved_cursor = {
                "x": float(target_box["x"]) + float(target_box["w"]) / 2.0,
                "y": float(target_box["y"]) + float(target_box["h"]) / 2.0,
            }
            session.last_cursor = resolved_cursor
        else:
            resolved_cursor = dict(session.last_cursor)
        session.overlay_seq += 1
        payload: dict[str, Any] = {
            "overlay_seq": session.overlay_seq,
            "step_seq": session.overlay_seq,
            "action_kind": action_kind,
            "label": label,
            "cursor": resolved_cursor,
            "target_box": target_box,
            "status": status,
        }
        session.latest_overlay = payload
        return payload

    def latest_overlay(self, workspace_key: str) -> dict[str, Any] | None:
        session = self._sessions.get(workspace_key)
        if session is None or session.latest_overlay is None:
            return None
        return dict(session.latest_overlay)

    def _resolve_locator(
        self,
        page: Any,
        *,
        selector: str | None = None,
        text: str | None = None,
        role: str | None = None,
        name: str | None = None,
        test_id: str | None = None,
    ) -> Any:
        if test_id:
            return page.get_by_test_id(test_id).first
        if role:
            return page.get_by_role(role, name=name).first if name else page.get_by_role(role).first
        if selector:
            return page.locator(selector).first
        if text:
            return page.get_by_text(text).first
        raise ValueError("Cần cung cấp selector, text, role hoặc test_id để thao tác phần tử")

    async def _agent_snapshot(self, workspace_key: str) -> dict[str, Any]:
        session = await self._ensure_session(workspace_key)
        page = session.active_tab().page
        url = ""
        title = ""
        with contextlib.suppress(Exception):
            url = page.url or "about:blank"
        with contextlib.suppress(Exception):
            title = await page.title() or ""
        elements: list[dict[str, Any]] = []
        with contextlib.suppress(Exception):
            raw = await page.evaluate(SNAPSHOT_PAGE_JS)
            if isinstance(raw, list):
                elements = raw
        return {
            "url": url,
            "title": title or url or "Tab mới",
            "active_tab_id": session.active_tab_id,
            "tabs": await self._tabs_metadata(session),
            "elements": elements,
        }

    async def _agent_navigate(self, workspace_key: str, url: str) -> dict[str, Any]:
        session = await self._ensure_session(workspace_key)
        safe_url = normalize_browser_url(url, allow_local=self._allow_local)
        label = f"navigate {safe_url}"
        self._publish_overlay(session, action_kind="navigate", label=label, status="targeting")
        try:
            page = session.active_tab().page
            self._publish_overlay(session, action_kind="navigate", label=label, status="acting")
            if safe_url == "about:blank":
                await page.goto("about:blank")
            else:
                await page.goto(safe_url, wait_until="domcontentloaded", timeout=15000)
            self._publish_overlay(session, action_kind="navigate", label=label, status="passed")
            await self._capture_frame(workspace_key, force=True)
            title = ""
            with contextlib.suppress(Exception):
                title = await page.title() or ""
            return {"ok": True, "url": page.url or safe_url, "title": title}
        except Exception as exc:
            self._publish_overlay(session, action_kind="navigate", label=label, status="failed")
            raise RuntimeError(f"Không thể điều hướng tới {safe_url}: {exc}") from exc

    async def _agent_click(
        self,
        workspace_key: str,
        *,
        selector: str | None = None,
        text: str | None = None,
        role: str | None = None,
        name: str | None = None,
        test_id: str | None = None,
        x: float | None = None,
        y: float | None = None,
    ) -> dict[str, Any]:
        session = await self._ensure_session(workspace_key)
        page = session.active_tab().page
        desc = (
            name
            or text
            or test_id
            or selector
            or (f"({int(x)}, {int(y)})" if x is not None and y is not None else "target")
        )
        label = f"click {desc}"
        target_box: dict[str, float] | None = None
        cursor: dict[str, float] | None = None
        locator = None
        if x is not None and y is not None and not any((selector, text, role, test_id)):
            cursor = {"x": float(x), "y": float(y)}
        else:
            locator = self._resolve_locator(page, selector=selector, text=text, role=role, name=name, test_id=test_id)
            with contextlib.suppress(Exception):
                await locator.scroll_into_view_if_needed(timeout=3000)
            raw_box = await locator.bounding_box(timeout=5000)
            if raw_box:
                target_box = {
                    "x": float(raw_box["x"]),
                    "y": float(raw_box["y"]),
                    "w": float(raw_box["width"]),
                    "h": float(raw_box["height"]),
                }
                cursor = {
                    "x": target_box["x"] + target_box["w"] / 2.0,
                    "y": target_box["y"] + target_box["h"] / 2.0,
                }
        self._publish_overlay(
            session, action_kind="click", label=label, status="targeting", target_box=target_box, cursor=cursor
        )
        if cursor is not None:
            with contextlib.suppress(Exception):
                await page.mouse.move(cursor["x"], cursor["y"], steps=8)
        await asyncio.sleep(0.09)
        self._publish_overlay(
            session, action_kind="click", label=label, status="acting", target_box=target_box, cursor=cursor
        )
        try:
            if locator is not None:
                await locator.click(timeout=8000)
            elif cursor is not None:
                await page.mouse.click(cursor["x"], cursor["y"])
            self._publish_overlay(
                session, action_kind="click", label=label, status="passed", target_box=target_box, cursor=cursor
            )
            await self._capture_frame(workspace_key, force=True)
            return {"ok": True, "action": "click", "target": desc, "url": page.url or "", "target_box": target_box}
        except Exception as exc:
            self._publish_overlay(
                session, action_kind="click", label=label, status="failed", target_box=target_box, cursor=cursor
            )
            raise RuntimeError(f"Không thể click '{desc}': {exc}") from exc

    async def _agent_type(
        self,
        workspace_key: str,
        *,
        value: str,
        selector: str | None = None,
        text: str | None = None,
        role: str | None = None,
        name: str | None = None,
        test_id: str | None = None,
        clear: bool = True,
        submit: bool = False,
    ) -> dict[str, Any]:
        session = await self._ensure_session(workspace_key)
        page = session.active_tab().page
        desc = name or text or test_id or selector or "input"
        label = f"type {desc}"
        locator = self._resolve_locator(page, selector=selector, text=text, role=role, name=name, test_id=test_id)
        with contextlib.suppress(Exception):
            await locator.scroll_into_view_if_needed(timeout=3000)
        target_box: dict[str, float] | None = None
        cursor: dict[str, float] | None = None
        raw_box = await locator.bounding_box(timeout=5000)
        if raw_box:
            target_box = {
                "x": float(raw_box["x"]),
                "y": float(raw_box["y"]),
                "w": float(raw_box["width"]),
                "h": float(raw_box["height"]),
            }
            cursor = {
                "x": target_box["x"] + target_box["w"] / 2.0,
                "y": target_box["y"] + target_box["h"] / 2.0,
            }
        self._publish_overlay(
            session, action_kind="type", label=label, status="targeting", target_box=target_box, cursor=cursor
        )
        if cursor is not None:
            with contextlib.suppress(Exception):
                await page.mouse.move(cursor["x"], cursor["y"], steps=8)
        await asyncio.sleep(0.09)
        self._publish_overlay(
            session, action_kind="type", label=label, status="acting", target_box=target_box, cursor=cursor
        )
        try:
            await locator.click(timeout=8000)
            if clear:
                await locator.fill(value, timeout=8000)
            else:
                await page.keyboard.insert_text(value)
            if submit:
                await page.keyboard.press("Enter")
            self._publish_overlay(
                session, action_kind="type", label=label, status="passed", target_box=target_box, cursor=cursor
            )
            await self._capture_frame(workspace_key, force=True)
            return {"ok": True, "action": "type", "target": desc, "url": page.url or "", "target_box": target_box}
        except Exception as exc:
            self._publish_overlay(
                session, action_kind="type", label=label, status="failed", target_box=target_box, cursor=cursor
            )
            raise RuntimeError(f"Không thể nhập liệu vào '{desc}': {exc}") from exc

    async def _agent_scroll(
        self, workspace_key: str, *, delta_x: float = 0.0, delta_y: float = 400.0
    ) -> dict[str, Any]:
        session = await self._ensure_session(workspace_key)
        page = session.active_tab().page
        label = f"scroll ({int(delta_x)}, {int(delta_y)})"
        self._publish_overlay(session, action_kind="scroll", label=label, status="acting")
        try:
            await page.mouse.wheel(float(delta_x), float(delta_y))
            await asyncio.sleep(0.08)
            self._publish_overlay(session, action_kind="scroll", label=label, status="passed")
            await self._capture_frame(workspace_key, force=True)
            return {"ok": True, "action": "scroll", "delta_x": delta_x, "delta_y": delta_y}
        except Exception as exc:
            self._publish_overlay(session, action_kind="scroll", label=label, status="failed")
            raise RuntimeError(f"Không thể cuộn trang: {exc}") from exc

    async def _inspect_element(self, workspace_key: str, x: float, y: float) -> dict[str, Any] | None:
        session = await self._ensure_session(workspace_key)
        page = session.active_tab().page
        raw = await page.evaluate(INSPECT_ELEMENT_JS, {"x": x, "y": y})
        if not isinstance(raw, dict):
            return None
        descriptor, preview_text, box = build_target_descriptor_from_dom(raw)
        return {
            "descriptor": descriptor.model_dump(mode="json"),
            "preview_text": preview_text,
            "selector_label": str(raw.get("selector_label") or raw.get("tag") or "element"),
            "role": raw.get("role") or "generic",
            "name": raw.get("name") or "",
            "focusable": bool(raw.get("focusable", False)),
            "box": box,
        }

    async def _close_inner(self) -> None:
        self._closed = True
        startups = list(self._session_starts.values())
        if self._browser_start is not None:
            startups.append(self._browser_start)
        await asyncio.gather(*startups, return_exceptions=True)
        self._session_starts.clear()
        self._browser_start = None
        for session in list(self._sessions.values()):
            await self._detach_screencast(session)
            frame_tasks = list(session.frame_tasks)
            for task in frame_tasks:
                task.cancel()
            await asyncio.gather(*frame_tasks, return_exceptions=True)
            session.frame_tasks.clear()
            with contextlib.suppress(Exception):
                await session.context.close()
        self._sessions.clear()
        if self._browser is not None:
            with contextlib.suppress(Exception):
                await self._browser.close()
            self._browser = None
        if self._playwright is not None:
            with contextlib.suppress(Exception):
                await self._playwright.stop()
            self._playwright = None

    async def capture_frame(
        self, workspace_key: str, *, force: bool = False, quality: int = 72
    ) -> dict[str, Any] | None:
        return await self._submit(self._capture_frame(workspace_key, force=force, quality=quality))

    async def navigate(
        self,
        workspace_key: str,
        op: str,
        *,
        url: str | None = None,
        tab_id: str | None = None,
    ) -> dict[str, Any]:
        return await self._submit(self._navigate(workspace_key, op, url=url, tab_id=tab_id))

    async def send_input(self, workspace_key: str, command: dict[str, Any]) -> None:
        move_ticket = 0
        if str(command.get("kind") or "") == "mouse_move":
            session = self._sessions.get(workspace_key)
            if session is not None:
                session.move_seq += 1
                move_ticket = session.move_seq
        await self._submit(self._send_input(workspace_key, command, move_ticket=move_ticket))

    async def inspect_element(self, workspace_key: str, x: float, y: float) -> dict[str, Any] | None:
        return await self._submit(self._inspect_element(workspace_key, x, y))

    async def agent_snapshot(self, workspace_key: str) -> dict[str, Any]:
        return await self._submit(self._agent_snapshot(workspace_key))

    async def agent_navigate(self, workspace_key: str, url: str) -> dict[str, Any]:
        return await self._submit(self._agent_navigate(workspace_key, url))

    async def agent_click(
        self,
        workspace_key: str,
        *,
        selector: str | None = None,
        text: str | None = None,
        role: str | None = None,
        name: str | None = None,
        test_id: str | None = None,
        x: float | None = None,
        y: float | None = None,
    ) -> dict[str, Any]:
        return await self._submit(
            self._agent_click(
                workspace_key,
                selector=selector,
                text=text,
                role=role,
                name=name,
                test_id=test_id,
                x=x,
                y=y,
            )
        )

    async def agent_type(
        self,
        workspace_key: str,
        *,
        value: str,
        selector: str | None = None,
        text: str | None = None,
        role: str | None = None,
        name: str | None = None,
        test_id: str | None = None,
        clear: bool = True,
        submit: bool = False,
    ) -> dict[str, Any]:
        return await self._submit(
            self._agent_type(
                workspace_key,
                value=value,
                selector=selector,
                text=text,
                role=role,
                name=name,
                test_id=test_id,
                clear=clear,
                submit=submit,
            )
        )

    async def agent_scroll(self, workspace_key: str, *, delta_x: float = 0.0, delta_y: float = 400.0) -> dict[str, Any]:
        return await self._submit(self._agent_scroll(workspace_key, delta_x=delta_x, delta_y=delta_y))

    async def aclose(self) -> None:
        self._closed = True
        loop = self._loop
        if loop is None or not loop.is_running():
            return
        with contextlib.suppress(Exception):
            fut = asyncio.run_coroutine_threadsafe(self._close_inner(), loop)
            await asyncio.wrap_future(fut)
        loop.call_soon_threadsafe(loop.stop)
        if self._thread is not None:
            self._thread.join(timeout=3.0)
        self._loop = None
        self._thread = None
