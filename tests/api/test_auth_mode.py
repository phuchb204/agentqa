from types import SimpleNamespace

import httpx
import pytest
from fastapi import FastAPI

from agentqa.platform.api.auth import router
from agentqa.platform.api.runtime import RuntimeProfile


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "auto_login,host,expected",
    [
        (False, "127.0.0.1", False),
        (True, "127.0.0.1", True),
        (True, "192.0.2.5", False),
    ],
)
async def test_auth_mode_is_public_and_loopback_scoped(auto_login, host, expected):
    app = FastAPI()
    app.include_router(router)
    app.state.runtime = SimpleNamespace(profile=RuntimeProfile.local(auto_login=auto_login))
    transport = httpx.ASGITransport(app=app, client=(host, 1234))
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8000") as client:
        response = await client.get("/api/v1/auth/mode")
    assert response.status_code == 200
    assert response.json() == {"local_auto_login": expected}


@pytest.mark.asyncio
async def test_auth_mode_does_not_enable_local_session(api_client):
    mode = await api_client.get("/api/v1/auth/mode")
    assert mode.json() == {"local_auto_login": False}
    response = await api_client.post("/api/v1/auth/local-session")
    assert response.status_code == 403
