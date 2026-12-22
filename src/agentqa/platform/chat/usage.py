from dataclasses import dataclass
from datetime import datetime
from uuid import UUID, uuid4

from agentqa.contracts.models import GenerationResult, MessagePurpose, ModelCallOutcome, ModelCallRecord
from agentqa.contracts.ports import CallLedgerPort


@dataclass
class ChatUsage:
    ledger: CallLedgerPort | None
    completed: UUID | None = None

    def record(self, call: ModelCallRecord) -> UUID:
        call_id = self.ledger.record(call) if self.ledger is not None else call.call_id
        if call.outcome is ModelCallOutcome.SUCCEEDED:
            self.completed = call_id
        return call_id

    def finish(
        self,
        result: GenerationResult,
        purpose: MessagePurpose,
        session_id: UUID,
        started_at: datetime,
        ended_at: datetime,
    ) -> UUID | None:
        if self.ledger is None:
            return None
        if self.completed is not None:
            call_id, self.completed = self.completed, None
            return call_id
        return self.ledger.record(
            ModelCallRecord(
                call_id=uuid4(),
                purpose=purpose,
                requested_model=result.model,
                resolved_model=result.model_resolved,
                route=result.route,
                provider_id=result.provider_id,
                connection_id=result.connection_id,
                driver=result.driver,
                session_id=str(session_id),
                usage=result.usage,
                outcome=ModelCallOutcome.SUCCEEDED,
                started_at=started_at,
                ended_at=ended_at,
            )
        )
