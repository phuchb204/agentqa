from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from tests.support.postgres import seed_workspace

from agentqa.contracts.agent_runtime import AgentBaseMode, WorkspaceAgentSettings
from agentqa.contracts.chat import (
    ChatAttachment,
    ChatMessagePart,
    ChatMessageRole,
    ChatMessageSpec,
    ChatSessionSpec,
    ContextPin,
    MentionKind,
)
from agentqa.contracts.models import (
    GenerationRequest,
    GenerationResult,
    MessagePurpose,
    ModelCallRecord,
    Usage,
)
from agentqa.platform.artifacts.service import ArtifactService
from agentqa.platform.artifacts.store import FileSystemBlobStore
from agentqa.platform.chat.compaction import CompactionService, should_auto_compact
from agentqa.platform.chat.context import ContextAssembler, HydratedResource, parse_mentions
from agentqa.platform.chat.output_spill import ToolOutputSpiller
from agentqa.platform.chat.profiles import list_builtin_profiles
from agentqa.platform.chat.skills import list_builtin_skills
from agentqa.platform.storage.roles import ROLE_API


class _FakeModel:
    def __init__(self, reply: str) -> None:
        self.reply = reply
        self.requests: list[GenerationRequest] = []

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        self.requests.append(request)
        return GenerationResult(
            model="fake-llm",
            model_resolved="fake-llm",
            raw_text=self.reply,
            usage=Usage(input_tokens=120, output_tokens=45),
        )


class _FakeLedger:
    def __init__(self) -> None:
        self.records: list[ModelCallRecord] = []

    def record(self, call: ModelCallRecord) -> UUID:
        self.records.append(call)
        return call.call_id


def _sample_session(workspace_id: UUID, user_id: UUID, *, limit: int = 128000) -> ChatSessionSpec:
    now = datetime.now(UTC)
    return ChatSessionSpec(
        session_id=uuid4(),
        workspace_id=workspace_id,
        created_by=user_id,
        title="Phiên kiểm thử",
        profile_slug="build",
        mode=AgentBaseMode.BUILD,
        pinned_context=[ContextPin(kind=MentionKind.CASE, ref_id="case-login", label="Đăng nhập")],
        context_tokens_limit=limit,
        created_at=now,
        updated_at=now,
    )


def test_context_assembler_progressive_skills_and_4_layers() -> None:
    ws_id = uuid4()
    user_id = uuid4()
    session = _sample_session(ws_id, user_id)
    settings = WorkspaceAgentSettings(
        workspace_id=ws_id,
        instructions_markdown="Luôn kiểm tra lỗi console trên trang checkout.",
    )
    profile = list_builtin_profiles()[0]
    skills = list_builtin_skills()
    now = datetime.now(UTC)
    history = [
        ChatMessageSpec(
            message_id=uuid4(),
            session_id=session.session_id,
            workspace_id=ws_id,
            seq=1,
            role=ChatMessageRole.USER,
            parts=[ChatMessagePart(type="text", text="Kiểm tra @case:case-login và @skill:smoke-audit")],
            created_at=now,
        )
    ]

    assert parse_mentions("Xem @case:case-login và @skill:smoke-audit") == [
        (MentionKind.CASE, "case-login"),
        (MentionKind.SKILL, "smoke-audit"),
    ]

    assembler = ContextAssembler()
    without_loaded = assembler.assemble(
        session=session,
        settings=settings,
        profile=profile,
        available_skills=skills,
        history=history,
        hydrated_resources=[
            HydratedResource(
                kind=MentionKind.CASE,
                ref_id="case-login",
                label="Đăng nhập",
                summary="Kiểm tra đăng nhập thành công.",
            )
        ],
        attachments=[
            ChatAttachment(
                attachment_id="att-1",
                name="screen.png",
                media_type="image/png",
                size_bytes=1024,
                artifact_id=uuid4(),
                is_image=True,
            )
        ],
        supports_vision=False,
    )
    assert "smoke-audit" in without_loaded.system_prompt
    assert "# Quy trình Smoke Audit" not in without_loaded.system_prompt
    assert "Luôn kiểm tra lỗi console" in without_loaded.system_prompt
    assert len(without_loaded.meter.layers) == 4
    assert any("không hỗ trợ vision" in warning for warning in without_loaded.warnings)

    with_loaded = assembler.assemble(
        session=session,
        settings=settings,
        profile=profile,
        available_skills=skills,
        history=history,
        extra_loaded_skills=["smoke-audit"],
    )
    assert "# Quy trình Smoke Audit" in with_loaded.system_prompt
    assert "smoke-audit" in with_loaded.loaded_skill_slugs


@pytest.mark.asyncio
async def test_compaction_preserves_facts_and_records_ledger() -> None:
    ws_id = uuid4()
    user_id = uuid4()
    session = _sample_session(ws_id, user_id, limit=200)
    run_id = str(uuid4())
    now = datetime.now(UTC)
    messages = [
        ChatMessageSpec(
            message_id=uuid4(),
            session_id=session.session_id,
            workspace_id=ws_id,
            seq=1,
            role=ChatMessageRole.USER,
            parts=[ChatMessagePart(type="text", text="Chạy kiểm thử đăng nhập " + "chi tiết " * 40)],
            created_at=now,
        ),
        ChatMessageSpec(
            message_id=uuid4(),
            session_id=session.session_id,
            workspace_id=ws_id,
            seq=2,
            role=ChatMessageRole.ASSISTANT,
            parts=[
                ChatMessagePart(type="run_card", data={"run_id": run_id, "status": "succeeded"}),
                ChatMessagePart(type="verdict_card", data={"run_id": run_id, "verdict": "pass"}),
                ChatMessagePart(
                    type="diff_proposal",
                    data={"proposal_id": "prop-1", "summary": "Thêm bước kiểm tra nút đăng xuất"},
                ),
            ],
            created_at=now,
        ),
        ChatMessageSpec(
            message_id=uuid4(),
            session_id=session.session_id,
            workspace_id=ws_id,
            seq=3,
            role=ChatMessageRole.USER,
            parts=[ChatMessagePart(type="text", text="Tiếp tục kiểm tra thanh toán")],
            created_at=now,
        ),
    ]

    assembler = ContextAssembler()
    assembled = assembler.assemble(
        session=session,
        settings=WorkspaceAgentSettings(workspace_id=ws_id, compaction_threshold_pct=80),
        profile=list_builtin_profiles()[0],
        available_skills=list_builtin_skills(),
        history=messages,
        context_limit=200,
    )
    assert should_auto_compact(assembled.meter, 80) is True

    fake_model = _FakeModel("Đã chạy kiểm thử đăng nhập thành công.")
    fake_ledger = _FakeLedger()
    compactor = CompactionService()
    result = await compactor.compact(
        session=session,
        messages=messages,
        model=fake_model,
        ledger=fake_ledger,
        keep_recent=1,
    )
    assert result.compacted_up_to_seq == 2
    assert run_id in result.summary
    assert "pass" in result.summary
    assert "prop-1" in result.summary
    assert "@case:case-login" in result.summary
    assert len(fake_ledger.records) == 1
    assert fake_ledger.records[0].purpose is MessagePurpose.COMPACTION
    assert result.model_call_id == fake_ledger.records[0].call_id
    messages[1].parts[1].data["gate"] = "refused"
    again = await compactor.compact(
        session=session.model_copy(update={"compacted_up_to_seq": 2, "compacted_summary": result.summary}),
        messages=messages,
        model=_FakeModel("Tiếp tục"),
        keep_recent=0,
    )
    assert run_id in again.summary and "gate=refused" in again.summary and "prop-1" in again.summary


@pytest.mark.asyncio
async def test_tool_output_spiller_spills_over_8kb_to_artifact_store(
    role_engines: dict,
    tmp_path: Path,
) -> None:
    principal, workspace = await seed_workspace(role_engines)
    store = FileSystemBlobStore(tmp_path / "blobs")
    artifacts = ArtifactService(role_engines[ROLE_API], store)
    spiller = ToolOutputSpiller(artifacts)

    small = await spiller.process(
        {"ok": True},
        workspace_id=workspace,
        principal_id=principal,
        tool_name="get_case",
    )
    assert small.truncated is False
    assert small.artifact_id is None

    large_payload = {"log": "X" * 12000}
    spilled = await spiller.process(
        large_payload,
        workspace_id=workspace,
        principal_id=principal,
        tool_name="read_artifact_excerpt",
    )
    assert spilled.truncated is True
    assert spilled.artifact_id is not None
    assert spilled.artifact_ref == f"artifact:{spilled.artifact_id}"
    assert spilled.total_bytes > 8192
    raw = await artifacts.open_bytes(
        workspace_id=workspace,
        principal_id=principal,
        artifact_id=spilled.artifact_id,
    )
    assert len(raw) == spilled.total_bytes
