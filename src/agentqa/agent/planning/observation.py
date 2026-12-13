from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

from agentqa.contracts.observation import Modality, ModalityAudit, SemanticCandidate


@dataclass(frozen=True)
class AgentObservation:
    observation_id: UUID
    scene_version: int
    modality: Modality
    candidates: list[SemanticCandidate] = field(default_factory=list)
    payload: dict = field(default_factory=dict)
    truncated: bool = False
    none_context_sentinel: bool = False
    audit: ModalityAudit | None = None
    url: str = ""
    title: str | None = None
    image_ref: str | None = None
    image_media_type: str | None = None
    image_sha256: str | None = None
    image_escalated: bool = False
    escalation_reasons: list[str] = field(default_factory=list)
    vision_marks: dict[str, str] = field(default_factory=dict)

    def candidate(self, candidate_id: str) -> SemanticCandidate | None:
        resolved_id = self.vision_marks.get(candidate_id, candidate_id)
        return next((item for item in self.candidates if item.candidate_id == resolved_id), None)
