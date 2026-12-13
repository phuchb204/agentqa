from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from agentqa.platform.browser_engine import WorkspaceBrowserEngine


@pytest.fixture
def browser_environment(monkeypatch):
    started = asyncio.Event()
    release = asyncio.Event()
    release.set()
    contexts = []
    page_failure = {"value": False}

    async def new_context(**kwargs):
        page = SimpleNamespace(set_default_timeout=Mock())
        context = SimpleNamespace(new_page=AsyncMock(return_value=page), close=AsyncMock())
        if page_failure["value"]:
            page_failure["value"] = False
            context.new_page.side_effect = RuntimeError("Không tạo được trang")
        contexts.append(context)
        await asyncio.sleep(0)
        return context

    browser = SimpleNamespace(new_context=AsyncMock(side_effect=new_context), close=AsyncMock())

    async def launch(**kwargs):
        started.set()
        await release.wait()
        await asyncio.sleep(0)
        return browser

    driver = SimpleNamespace(chromium=SimpleNamespace(launch=AsyncMock(side_effect=launch)), stop=AsyncMock())
    manager = SimpleNamespace(start=AsyncMock(return_value=driver))
    monkeypatch.setattr("playwright.async_api.async_playwright", lambda: manager)
    return SimpleNamespace(
        engine=WorkspaceBrowserEngine(),
        driver=driver,
        manager=manager,
        browser=browser,
        contexts=contexts,
        started=started,
        release=release,
        page_failure=page_failure,
    )


@pytest.mark.asyncio
async def test_parallel_browser_requests_share_startup_and_workspace_session(browser_environment):
    env = browser_environment
    sessions = await asyncio.gather(*(env.engine._ensure_session("workspace-a") for _ in range(8)))
    other = await env.engine._ensure_session("workspace-b")
    assert all(session is sessions[0] for session in sessions)
    assert other is not sessions[0]
    env.manager.start.assert_awaited_once()
    env.driver.chromium.launch.assert_awaited_once()
    assert len(env.contexts) == 2
    await env.engine._close_inner()
    env.browser.close.assert_awaited_once()
    env.driver.stop.assert_awaited_once()
    for context in env.contexts:
        context.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_disconnected_caller_does_not_cancel_shared_browser_startup(browser_environment):
    env = browser_environment
    env.release.clear()
    first = asyncio.create_task(env.engine._ensure_session("workspace-a"))
    await env.started.wait()
    first.cancel()
    with pytest.raises(asyncio.CancelledError):
        await first
    second = asyncio.create_task(env.engine._ensure_session("workspace-a"))
    env.release.set()
    session = await second
    assert session.context is env.contexts[0]
    assert len(env.contexts) == 1
    env.driver.chromium.launch.assert_awaited_once()
    await env.engine._close_inner()
    env.contexts[0].close.assert_awaited_once()
    env.driver.stop.assert_awaited_once()


@pytest.mark.asyncio
async def test_engine_shutdown_waits_for_startup_and_reclaims_frame_tasks(browser_environment):
    env = browser_environment
    env.release.clear()
    request = asyncio.create_task(env.engine._ensure_session("workspace-a"))
    await env.started.wait()
    closing = asyncio.create_task(env.engine._close_inner())
    await asyncio.sleep(0)
    assert not closing.done()
    env.release.set()
    await asyncio.gather(request, closing)
    assert env.engine._sessions == {}
    assert env.engine._session_starts == {}
    env.contexts[0].close.assert_awaited_once()
    env.browser.close.assert_awaited_once()
    env.driver.stop.assert_awaited_once()
    with pytest.raises(RuntimeError, match="Browser engine đã đóng"):
        await env.engine.capture_frame("workspace-a")
    assert env.engine._loop is None


@pytest.mark.asyncio
async def test_failed_page_creation_releases_context_and_allows_retry(browser_environment):
    env = browser_environment
    env.page_failure["value"] = True
    with pytest.raises(RuntimeError, match="Không tạo được trang"):
        await env.engine._ensure_session("workspace-a")
    env.contexts[0].close.assert_awaited_once()
    session = await env.engine._ensure_session("workspace-a")
    assert session.context is env.contexts[1]
    env.driver.chromium.launch.assert_awaited_once()
    frame_task = asyncio.create_task(asyncio.Event().wait())
    session.frame_tasks.add(frame_task)
    await env.engine._close_inner()
    assert frame_task.cancelled()
    assert session.frame_tasks == set()
    env.contexts[1].close.assert_awaited_once()


@pytest.mark.asyncio
async def test_failed_browser_launch_stops_driver_before_retry(browser_environment):
    env = browser_environment
    env.driver.chromium.launch.side_effect = [RuntimeError("Không khởi động được browser"), env.browser]
    with pytest.raises(RuntimeError, match="Không khởi động được browser"):
        await env.engine._ensure_browser()
    env.driver.stop.assert_awaited_once()
    assert await env.engine._ensure_browser() is env.browser
    assert env.manager.start.await_count == 2
    await env.engine._close_inner()
    assert env.driver.stop.await_count == 2
