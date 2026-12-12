from __future__ import annotations

import pytest

from agentqa.contracts.agent_runtime import McpTransport
from agentqa.contracts.errors import ErrorCode
from agentqa.platform.chat.mcp import McpClientService, validate_mcp_url
from agentqa.platform.chat.repository import AgentRuntimeRepository
from agentqa.platform.identity.models import IdentityError
from agentqa.platform.security.credentials import CredentialService, EnvelopeService, MasterKeyring
from agentqa.platform.storage.roles import ROLE_API
from tests.support.postgres import seed_workspace


@pytest.mark.parametrize(
    "blocked_url",
    [
        "http://127.0.0.1:8080/mcp",
        "http://localhost:3000/mcp",
        "http://169.254.169.254/latest/meta-data",
        "http://10.0.0.5/mcp",
        "http://192.168.1.10/mcp",
        "http://metadata.google.internal/computeMetadata/v1",
        "file:///etc/passwd",
        "https://user:pass@mcp.example.com/rpc",
    ],
)
def test_validate_mcp_url_blocks_ssrf_targets(blocked_url: str) -> None:
    with pytest.raises(IdentityError) as exc_info:
        validate_mcp_url(blocked_url)
    assert exc_info.value.code is ErrorCode.PERMISSION_DENIED


def test_validate_mcp_url_blocks_dns_rebinding_to_private_ip() -> None:
    with pytest.raises(IdentityError) as exc_info:
        validate_mcp_url(
            "https://rebind.example.com/mcp",
            resolver=lambda host: ["10.20.30.40"],
            resolve_dns=True,
        )
    assert exc_info.value.code is ErrorCode.PERMISSION_DENIED


@pytest.mark.asyncio
async def test_mcp_register_rejects_private_endpoint(role_engines: dict) -> None:
    principal, workspace = await seed_workspace(role_engines)
    repo = AgentRuntimeRepository(role_engines[ROLE_API])
    credentials = CredentialService(EnvelopeService(MasterKeyring.synthetic()))
    mcp = McpClientService(
        role_engines[ROLE_API],
        repository=repo,
        credentials=credentials,
        dns_resolver=lambda host: ["127.0.0.1"],
    )
    with pytest.raises(IdentityError) as exc_info:
        await mcp.register_server(
            workspace_id=workspace,
            principal_id=principal,
            name="Internal",
            transport=McpTransport.STREAMABLE_HTTP,
            url="https://internal-rebind.example.com/mcp",
        )
    assert exc_info.value.code is ErrorCode.PERMISSION_DENIED
