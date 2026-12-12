from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID, uuid4

from agentqa.contracts.chat import ChatMessageSpec, ChatSessionSpec, ContextWindowMeter
from agentqa.contracts.models import (
    GenerationMessage,
    GenerationMessageRole,
    GenerationRequest,
    GenerationTextPart,
    MessagePurpose,
    ModelCallOutcome,
    ModelCallRecord,
    OutputFormat,
)
from agentqa.contracts.ports import CallLedgerPort, GenerativeModelPort
from agentqa.platform.chat.context import estimate_tokens

UUID_RE = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")


@dataclass(frozen=True)
class CompactionResult:
    summary: str
    compacted_up_to_seq: int
    preserved_run_ids: list[str] = field(default_factory=list)
    preserved_verdicts: list[str] = field(default_factory=list)
    preserved_diffs: list[str] = field(default_factory=list)
    preserved_pins: list[str] = field(default_factory=list)
    model_call_id: UUID | None = None
    tokens_before: int = 0
    tokens_after: int = 0


def should_auto_compact(meter: ContextWindowMeter, threshold_pct: int | None = None) -> bool:
    target = threshold_pct if threshold_pct is not None else meter.threshold_pct
    return meter.usage_pct >= float(target)


def extract_preserved_facts(
    session: ChatSessionSpec,
    messages: list[ChatMessageSpec],
) -> tuple[list[str], list[str], list[str], list[str]]:
    run_ids: list[str] = []
    verdicts: list[str] = []
    diffs: list[str] = []
    pins = [f"@{pin.kind.value}:{pin.ref_id} ({pin.label})" for pin in session.pinned_context]

    for msg in messages:
        for part in msg.parts:
            if part.type in ("run_card", "verdict_card"):
                rid = str(part.data.get("run_id") or "").strip()
                if rid and rid not in run_ids:
                    run_ids.append(rid)
                verdict = str(part.data.get("verdict") or "").strip()
                if verdict:
                    entry = f"{rid or 'run'}: {verdict}"
                    if entry not in verdicts:
                        verdicts.append(entry)
            elif part.type == "diff_proposal":
                pid = str(part.data.get("proposal_id") or part.data.get("case_id") or "").strip()
                summary = str(part.data.get("summary") or part.text or "").strip()
                entry = f"{pid}: {summary}" if pid else summary
                if entry and entry not in diffs:
                    diffs.append(entry)
            if part.text:
                for match in UUID_RE.findall(part.text):
                    if "run" in part.text.lower() and match not in run_ids:
                        run_ids.append(match)

    return run_ids, verdicts, diffs, pins


class CompactionService:
    async def compact(
        self,
        *,
        session: ChatSessionSpec,
        messages: list[ChatMessageSpec],
        model: GenerativeModelPort | None = None,
        ledger: CallLedgerPort | None = None,
        keep_recent: int = 2,
    ) -> CompactionResult:
        eligible = [msg for msg in messages if msg.seq > session.compacted_up_to_seq]
        if not eligible:
            return CompactionResult(
                summary=session.compacted_summary or "",
                compacted_up_to_seq=session.compacted_up_to_seq,
                preserved_pins=[f"@{p.kind.value}:{p.ref_id} ({p.label})" for p in session.pinned_context],
                tokens_before=0,
                tokens_after=estimate_tokens(session.compacted_summary or ""),
            )

        to_compact = eligible[:-keep_recent] if len(eligible) > keep_recent and keep_recent > 0 else eligible

        run_ids, verdicts, diffs, pins = extract_preserved_facts(session, to_compact)
        transcript_lines: list[str] = []
        if session.compacted_summary:
            transcript_lines.append(f"[Tóm tắt trước đó]\n{session.compacted_summary}")
        for msg in to_compact:
            content = " ".join(part.text for part in msg.parts if part.text).strip()
            transcript_lines.append(f"#{msg.seq} [{msg.role.value}]: {content}")
        transcript = "\n".join(transcript_lines)
        tokens_before = estimate_tokens(transcript)

        model_call_id: UUID | None = None
        narrative_summary = ""
        if model is not None:
            started_at = datetime.now(UTC)
            request = GenerationRequest(
                purpose=MessagePurpose.COMPACTION,
                schema_name="chat_compaction",
                schema_version="1",
                prompt_ref=f"chat:compact:{session.session_id}",
                output_format=OutputFormat.TEXT,
                messages=[
                    GenerationMessage(
                        role=GenerationMessageRole.SYSTEM,
                        parts=[
                            GenerationTextPart(
                                text=(
                                    "Tóm tắt ngắn gọn lịch sử hội thoại QA sau bằng tiếng Việt. "
                                    "Bắt buộc bảo toàn mọi Run ID, Verdict của Verify, Diff Proposal và Pinned Context."
                                )
                            )
                        ],
                    ),
                    GenerationMessage(
                        role=GenerationMessageRole.USER,
                        parts=[GenerationTextPart(text=transcript)],
                    ),
                ],
            )
            result = await model.generate(request)
            ended_at = datetime.now(UTC)
            narrative_summary = (result.raw_text or "").strip()
            if ledger is not None:
                call_id = uuid4()
                ledger.record(
                    ModelCallRecord(
                        call_id=call_id,
                        purpose=MessagePurpose.COMPACTION,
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
                model_call_id = call_id
        else:
            condensed = [line[:200] for line in transcript_lines[-6:]]
            narrative_summary = "Tóm tắt tự động:\n" + "\n".join(f"- {line}" for line in condensed)

        preserved_blocks: list[str] = []
        if run_ids:
            preserved_blocks.append("Run IDs: " + ", ".join(run_ids))
        if verdicts:
            preserved_blocks.append("Verdicts: " + "; ".join(verdicts))
        if diffs:
            preserved_blocks.append("Diff Proposals: " + "; ".join(diffs))
        if pins:
            preserved_blocks.append("Pinned Context: " + ", ".join(pins))

        final_summary = narrative_summary
        if preserved_blocks:
            preserved_section = "\n".join(preserved_blocks)
            if preserved_section not in final_summary:
                final_summary = f"{final_summary}\n\n[Thông tin bảo toàn]\n{preserved_section}".strip()

        compacted_up_to = to_compact[-1].seq
        return CompactionResult(
            summary=final_summary,
            compacted_up_to_seq=compacted_up_to,
            preserved_run_ids=run_ids,
            preserved_verdicts=verdicts,
            preserved_diffs=diffs,
            preserved_pins=pins,
            model_call_id=model_call_id,
            tokens_before=tokens_before,
            tokens_after=estimate_tokens(final_summary),
        )
