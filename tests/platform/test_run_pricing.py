from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
import sqlalchemy as sa
from tests.support.p22 import run_with_calls, terminal_run
from tests.support.postgres import scoped_transaction

from agentqa.contracts.models import MessagePurpose, ModelCallOutcome, ModelCallRecord, Usage
from agentqa.models.usage import parse_provider_usage, parse_zen_usage
from agentqa.platform.runs.read_models import RunReadModel
from agentqa.platform.storage import tables
from agentqa.platform.storage.roles import ROLE_API, ROLE_WORKER
from agentqa.platform.usage.pricing import go_list_cost

AT = datetime(2026, 12, 22, tzinfo=UTC)


@pytest.mark.asyncio
async def test_two_providers_with_different_cost_bases_have_no_complete_total(runtime):
    user, workspace, run = await run_with_calls(
        runtime,
        call_specs=[
            {
                "route": route,
                "purpose": MessagePurpose.DECIDE,
                "requested_model": model,
                "usage": Usage(input_tokens=10, output_tokens=2),
                "cost": amount,
                "basis": basis,
            }
            for route, model, amount, basis in [
                ("opencode_go_decision", "jev-1.16", "0", "provider_report"),
                ("google_gemini_decision", "gemini-decision-1", "0.001", "price_estimate"),
            ]
        ],
    )
    scope = {"workspace_id": workspace, "principal_id": user}
    async with scoped_transaction(runtime.engines[ROLE_API], **scope) as session:
        aggregate = await runtime.usage.aggregate_run(session, workspace_id=workspace, run_id=run)
        assert aggregate.complete_usd is None
    detail = await RunReadModel(runtime.engines[ROLE_API]).run_detail(**scope, run_id=run)
    assert [item["state"] for item in detail["usage"]["cost_breakdown"]] == ["partial", "partial"]


@pytest.mark.parametrize("parse", [parse_provider_usage, parse_zen_usage])
def test_reported_cost_is_separate_from_model_price(parse):
    usage = parse({"cost": 0, "opencode": {"list_cost": 0.00001234}})
    assert usage.provider_cost_usd == 0
    assert usage.list_cost_usd == Decimal("0.00001234")
    estimate = parse({"cost": "0.6", "opencode": {"estimated": True}})
    assert estimate.list_cost_usd == Decimal("0.6")
    assert estimate.provider_cost_usd is None
    for invalid in (True, -1, "NaN", "Infinity", "x", None):
        assert parse({"cost": invalid}) is None


def test_go_rates_cache_peak_context_and_discount():
    usage = Usage(input_tokens=1000, cached_tokens=400, output_tokens=50)
    assert go_list_cost("deepseek-v4.1-flash", usage, AT) == Decimal("0.0001212")
    assert go_list_cost("deepseek-v4.1-flash", usage, AT.replace(hour=1)) == Decimal("0.0002424")
    assert go_list_cost("deepseek-v4.1-flash", usage, AT.replace(day=26, hour=1)) == Decimal("0.0001212")
    assert go_list_cost("gpt-6-luna-decision", Usage(input_tokens=272001), AT) == Decimal("0.0544002")
    assert go_list_cost("jev-1.16", usage, AT) == Decimal("0.000021")
    assert go_list_cost("jev-1.16", usage, datetime(2027, 1, 1, tzinfo=UTC)) == Decimal("0.000042")
    assert go_list_cost("unknown", usage, AT) is None
    assert go_list_cost("deepseek-v4.1-flash", Usage(input_tokens=12), AT) is None
    assert go_list_cost("deepseek-v4.1-flash", Usage(input_tokens=1, cached_tokens=2, output_tokens=3), AT) is None


@pytest.mark.asyncio
async def test_costs_persist_per_call_and_do_not_double_count(runtime):
    user, workspace, run = await terminal_run(runtime)
    scope = {"workspace_id": workspace, "principal_id": user}
    reader = RunReadModel(runtime.engines[ROLE_API])
    async with scoped_transaction(runtime.engines[ROLE_WORKER], **scope) as session:
        execution = await session.scalar(sa.select(tables.executions.c.id).where(tables.executions.c.run_id == run))
        for payload in [
            {"input_tokens": 1000, "output_tokens": 10, "cost": 0},
            {"input_tokens": 100, "output_tokens": 10, "cost": 0.001, "opencode": {"list_cost": 0.002}},
        ]:
            route = "opencode_go_decision"
            kwargs = {"workspace_id": workspace, "run_id": run, "execution_id": execution}
            call = await runtime.usage.start_call(
                session, **kwargs, route=route, purpose=MessagePurpose.DECIDE, requested_model="jev-1.16"
            )
            usage = parse_zen_usage(payload)
            await runtime.usage.settle_call(
                session, workspace_id=workspace, call_id=call, outcome=ModelCallOutcome.SUCCEEDED, usage=usage
            )
            record = ModelCallRecord(
                call_id=uuid4(),
                purpose=MessagePurpose.DECIDE,
                provider_id=route,
                requested_model="jev-1.16",
                usage=usage,
                started_at=AT,
            )
            await runtime.usage.record_call_costs(session, **kwargs, call_id=call, record=record)
    usage = (await reader.run_detail(**scope, run_id=run))["usage"]
    assert usage["cost_total"] == "0.001"
    assert usage["cost_breakdown"] == [
        {"basis": "provider_report", "total": "0.001", "state": "complete", "currency": "USD"},
        {"basis": "price_estimate", "total": "0.002021", "state": "complete", "currency": "USD"},
    ]
    async with scoped_transaction(runtime.engines[ROLE_WORKER], **scope) as session:
        await runtime.usage.start_call(
            session,
            workspace_id=workspace,
            run_id=run,
            route="byok",
            purpose=MessagePurpose.DECIDE,
            requested_model="other",
        )
    assert (await reader.run_detail(**scope, run_id=run))["usage"]["cost_state"] == "partial"
