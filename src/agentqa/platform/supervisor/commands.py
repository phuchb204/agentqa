from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import Field

from agentqa.contracts.actions import Operation
from agentqa.contracts.values import StrictModel


class CommandState(StrEnum):
    PREPARED = "prepared"
    ACCEPTED = "accepted"
    DISPATCHED = "dispatched"
    SETTLED = "settled"
    UNKNOWN = "unknown"
    REJECTED = "rejected"


TERMINAL_COMMAND_STATES = frozenset({CommandState.SETTLED, CommandState.UNKNOWN, CommandState.REJECTED})


class BrowserControlOp(StrEnum):
    PAUSE = "pause"
    RESUME = "resume"
    STEP = "step"
    TAKE_CONTROL = "take_control"
    RELEASE_CONTROL = "release_control"


class BrowserInputKind(StrEnum):
    MOUSE_MOVE = "mouse_move"
    MOUSE_DOWN = "mouse_down"
    MOUSE_UP = "mouse_up"
    WHEEL = "wheel"
    KEY_DOWN = "key_down"
    KEY_UP = "key_up"
    TYPE_TEXT = "type_text"


class BrowserNavigateOp(StrEnum):
    GOTO = "goto"
    BACK = "back"
    FORWARD = "forward"
    RELOAD = "reload"
    SWITCH_TAB = "switch_tab"


class OverlayStatus(StrEnum):
    TARGETING = "targeting"
    ACTING = "acting"
    HEALING = "healing"
    PASSED = "passed"
    FAILED = "failed"


class ActionOverlayEvent(StrictModel):
    step_seq: int = 0
    action_kind: str
    label: str
    cursor: dict[str, float] = Field(default_factory=lambda: {"x": 0.0, "y": 0.0})
    target_box: dict[str, float] | None = None
    status: OverlayStatus = OverlayStatus.TARGETING


class ControlStateSnapshot(StrictModel):
    paused: bool = False
    takeover_active: bool = False
    takeover_by: str | None = None
    read_only_reason: str | None = None
    step_budget: int = 0
    tainted_by_human: bool = False
    intervention_action_count: int = 0


class BrowserInputCommand(StrictModel):
    kind: BrowserInputKind
    x: float | None = None
    y: float | None = None
    button: str = "left"
    delta_x: float = 0.0
    delta_y: float = 0.0
    key: str | None = None
    text: str | None = None


class BrowserNavigateCommand(StrictModel):
    op: BrowserNavigateOp
    url: str | None = None
    tab_id: str | None = None


class ElementPickerRequest(StrictModel):
    enabled: bool = True
    x: float | None = None
    y: float | None = None


class CommandRequest(StrictModel):
    command_id: UUID
    session_key: str
    run_id: UUID
    attempt_id: UUID
    fence_epoch: int
    control_revision: int = 0
    expected_observation_version: int = 0
    operation: Operation
    payload: dict[str, Any] = Field(default_factory=dict)
    side_effect: str = "unknown"


@dataclass(frozen=True)
class CommandReceiptRecord:
    command_id: UUID
    session_id: UUID | None
    state: str
    outcome: str
    fence_epoch: int
    input_digest: str
    evidence: list[str] = field(default_factory=list)
    reason: str | None = None
    recorded_at: datetime | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "command_id": str(self.command_id),
            "session_id": str(self.session_id) if self.session_id else None,
            "state": self.state,
            "outcome": self.outcome,
            "fence_epoch": self.fence_epoch,
            "input_digest": self.input_digest,
            "evidence": list(self.evidence),
            "reason": self.reason,
            "recorded_at": self.recorded_at.isoformat() if self.recorded_at else None,
        }
