from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256

from agentqa.contracts.case import CaseContent
from agentqa.contracts.values import LiteralValue

PLANNER_VERSION = "planner/1"


@dataclass(frozen=True)
class Subgoal:
    subgoal_id: str
    goal: str
    node_ids: tuple[str, ...]
    requirement_refs: tuple[str, ...] = ()
    order: int = 0
    value_hint: str | None = None


@dataclass(frozen=True)
class PlanningPlan:
    plan_id: str
    version: str
    goal: str
    subgoals: tuple[Subgoal, ...] = field(default_factory=tuple)
    required_nodes: tuple[str, ...] = ()
    required_assertions: tuple[str, ...] = ()


def _collect_subgoals(nodes, requirements: tuple[str, ...], subgoals: list[Subgoal]) -> None:
    for node in nodes:
        kind = getattr(node, "kind", "")
        if kind == "action":
            operation = getattr(node, "operation", None)
            target = getattr(node, "target", None)
            intent = getattr(target, "intent", None)
            goal = f"{operation.value if operation else 'action'} {intent or ''}".strip()
            value_hint = None
            node_value = getattr(node, "value", None)
            if isinstance(node_value, LiteralValue) and isinstance(node_value.value, (str, int, float, bool)):
                value_hint = str(node_value.value)
            subgoals.append(
                Subgoal(
                    subgoal_id=f"node:{node.id}",
                    goal=goal,
                    node_ids=(node.id,),
                    requirement_refs=requirements,
                    order=len(subgoals),
                    value_hint=value_hint,
                )
            )
        elif kind == "checkpoint":
            subgoals.append(
                Subgoal(
                    subgoal_id=f"checkpoint:{node.id}",
                    goal=f"xác nhận checkpoint {node.id}",
                    node_ids=(node.id,),
                    requirement_refs=requirements,
                    order=len(subgoals),
                )
            )
        elif kind == "capture":
            subgoals.append(
                Subgoal(
                    subgoal_id=f"capture:{node.id}",
                    goal=f"capture {getattr(node, 'variable', node.id)}",
                    node_ids=(node.id,),
                    requirement_refs=requirements,
                    order=len(subgoals),
                )
            )
        elif kind == "branch":
            _collect_subgoals(getattr(node, "then_nodes", ()), requirements, subgoals)
            _collect_subgoals(getattr(node, "else_nodes", ()), requirements, subgoals)
        elif kind == "loop":
            _collect_subgoals(getattr(node, "body", ()), requirements, subgoals)


def build_plan(case: CaseContent) -> PlanningPlan:
    subgoals: list[Subgoal] = []
    _collect_subgoals(case.nodes, tuple(case.requirements), subgoals)
    plan_digest = sha256(f"{PLANNER_VERSION}|{case.logical_key}".encode()).hexdigest()[:16]
    return PlanningPlan(
        plan_id=f"plan:{plan_digest}",
        version=PLANNER_VERSION,
        goal=case.goal,
        subgoals=tuple(subgoals),
        required_nodes=tuple(case.completion.required_nodes),
        required_assertions=tuple(case.completion.required_assertions),
    )
