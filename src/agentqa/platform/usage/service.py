from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from agentqa.contracts.models import MessagePurpose, ModelCallOutcome, ModelCallRecord, ProviderRoute, Usage
from agentqa.platform.storage import tables
from agentqa.platform.usage.pricing import OPENCODE_ROUTES, go_list_cost, token_cost

USAGE_SEMANTICS_VERSION = "usage/1"

COST_BASES = ("provider_report", "price_estimate", "subscription_allocation")


@dataclass(frozen=True)
class CostAggregateEntry:
    basis: str
    currency: str
    total: Decimal | None
    settled_count: int
    unknown_count: int
    complete: bool


@dataclass(frozen=True)
class CostAggregate:
    entries: tuple[CostAggregateEntry, ...]
    state: str
    missing_settled_calls: int
    unknown_calls: int

    @property
    def complete_usd(self) -> CostAggregateEntry | None:
        return next((row for row in self.entries if row.currency == "USD" and row.complete), None)

    @classmethod
    def from_rows(cls, calls, entries) -> CostAggregate:
        settled_calls = {row.id for row in calls if row.record_state == "settled"}
        unknown_calls = sum(1 for row in calls if row.record_state != "settled")
        grouped: dict[tuple[str, str], dict] = {}
        covered_calls: set = set()
        for row in entries:
            key = (row.basis, row.currency or "")
            bucket = grouped.setdefault(
                key,
                {"total": Decimal("0"), "any": False, "settled": 0, "unknown": 0, "covered": set(), "partial": False},
            )
            if row.record_state == "settled":
                bucket["settled"] += 1
                if row.amount is not None:
                    bucket["total"] += row.amount
                    bucket["any"] = True
                if row.call_id is not None and row.amount is not None and row.coverage == "complete":
                    covered_calls.add(row.call_id)
                    bucket["covered"].add(row.call_id)
                else:
                    bucket["partial"] = True
            else:
                bucket["unknown"] += 1

        missing_settled = len(settled_calls - covered_calls)
        aggregate_entries = tuple(
            CostAggregateEntry(
                basis=basis,
                currency=currency,
                total=bucket["total"] if bucket["any"] else None,
                settled_count=bucket["settled"],
                unknown_count=bucket["unknown"],
                complete=not (unknown_calls or bucket["unknown"] or bucket["partial"])
                and settled_calls <= bucket["covered"],
            )
            for (basis, currency), bucket in sorted(
                grouped.items(), key=lambda item: (COST_BASES.index(item[0][0]), item[0][1])
            )
        )
        if (missing_settled or unknown_calls) and not aggregate_entries:
            state = "unknown"
        elif missing_settled or unknown_calls or any(entry.total is None for entry in aggregate_entries):
            state = "partial"
        else:
            state = "complete"
        return cls(
            entries=aggregate_entries,
            state=state,
            missing_settled_calls=missing_settled,
            unknown_calls=unknown_calls,
        )


class UsageLedgerService:
    async def start_call(
        self,
        session: AsyncSession,
        *,
        workspace_id: UUID,
        route: ProviderRoute | str | None,
        purpose: MessagePurpose,
        requested_model: str,
        provider_id: str | None = None,
        run_id: UUID | None = None,
        execution_id: UUID | None = None,
        group_id: UUID | None = None,
        attempt: int = 1,
        payload_month=None,
        started_at: datetime | None = None,
    ) -> UUID:
        call_id = uuid4()
        route_value = (
            route.value
            if isinstance(route, ProviderRoute)
            else (route.strip() if isinstance(route, str) and route.strip() else (provider_id or "byok"))
        )
        values: dict = {
            "id": call_id,
            "workspace_id": workspace_id,
            "run_id": run_id,
            "execution_id": execution_id,
            "group_id": group_id,
            "attempt": attempt,
            "purpose": purpose.value,
            "requested_model": requested_model,
            "route": route_value,
            "record_state": "started",
            "payload_month": payload_month or _current_month(),
        }
        if started_at is not None:
            values["started_at"] = started_at
        await session.execute(sa.insert(tables.model_calls).values(**values))
        return call_id

    async def settle_call(
        self,
        session: AsyncSession,
        *,
        workspace_id: UUID,
        call_id: UUID,
        outcome: ModelCallOutcome,
        usage: Usage | None,
        resolved_model: str | None = None,
        error_code: str | None = None,
        ended_at: datetime | None = None,
    ) -> None:
        values: dict = {
            "record_state": "settled",
            "outcome": outcome.value,
            "ended_at": ended_at or datetime.now(UTC),
            "resolved_model": resolved_model,
            "error_code": error_code,
        }
        rows = 0
        if usage is not None:
            values.update(
                usage_input=usage.input_tokens,
                usage_output=usage.output_tokens,
                usage_cached=usage.cached_tokens,
                usage_basis="observed" if _has_observed(usage) else None,
            )
        result = await session.execute(
            sa.update(tables.model_calls)
            .where(tables.model_calls.c.id == call_id, tables.model_calls.c.workspace_id == workspace_id)
            .values(**values)
        )
        rows = result.rowcount
        if rows == 0:
            return
        if usage is None:
            await session.execute(
                sa.insert(tables.usage_entries).values(
                    workspace_id=workspace_id,
                    call_id=call_id,
                    semantics_version=USAGE_SEMANTICS_VERSION,
                    basis="null",
                )
            )
        else:
            await session.execute(
                sa.insert(tables.usage_entries).values(
                    workspace_id=workspace_id,
                    call_id=call_id,
                    input_tokens=usage.input_tokens,
                    output_tokens=usage.output_tokens,
                    cached_tokens=usage.cached_tokens,
                    semantics_version=USAGE_SEMANTICS_VERSION,
                    basis="observed" if _has_observed(usage) else "estimated",
                )
            )

    async def mark_unknown(self, session: AsyncSession, *, workspace_id: UUID, call_id: UUID, reason: str) -> None:
        await session.execute(
            sa.update(tables.model_calls)
            .where(tables.model_calls.c.id == call_id, tables.model_calls.c.workspace_id == workspace_id)
            .values(
                record_state="unknown",
                outcome=ModelCallOutcome.UNKNOWN.value,
                error_code=reason,
                ended_at=datetime.now(UTC),
            )
        )

    async def record_call_costs(
        self,
        session: AsyncSession,
        *,
        workspace_id: UUID,
        run_id: UUID,
        execution_id: UUID,
        call_id: UUID,
        record: ModelCallRecord,
    ) -> None:
        usage = record.usage
        if usage is None:
            return
        route = record.route.value if record.route else (record.provider_id or "byok")
        model = record.resolved_model or record.requested_model

        async def save(basis: str, amount: Decimal, currency: str = "USD", snapshot_id: UUID | None = None) -> None:
            await self.record_cost(
                session,
                workspace_id=workspace_id,
                run_id=run_id,
                execution_id=execution_id,
                call_id=call_id,
                basis=basis,
                amount=amount,
                currency=currency,
                price_snapshot_id=snapshot_id,
                coverage="complete",
                record_state="settled",
            )

        if route in OPENCODE_ROUTES:
            if usage.provider_cost_usd is not None:
                await save("provider_report", usage.provider_cost_usd)
            if usage.list_cost_usd is not None:
                await save("price_estimate", usage.list_cost_usd)
                return
        price = await self.price_at(session, route=route, model=model, at=record.started_at)
        if price is not None and price["input_per_million"] is not None and price["output_per_million"] is not None:
            amount = token_cost(usage, price["input_per_million"], price["output_per_million"])
            if amount is not None:
                await save("price_estimate", amount, price["currency"], price["snapshot_id"])
                return
        if route in {"opencode_go", "opencode_go_decision"}:
            amount = go_list_cost(model, usage, record.started_at)
            if amount is not None:
                await save("price_estimate", amount)

    async def record_cost(
        self,
        session: AsyncSession,
        *,
        workspace_id: UUID,
        basis: str,
        coverage: str,
        record_state: str,
        currency: str | None = None,
        amount: Decimal | str | None = None,
        call_id: UUID | None = None,
        run_id: UUID | None = None,
        execution_id: UUID | None = None,
        price_snapshot_id: UUID | None = None,
    ) -> UUID:
        if basis not in COST_BASES:
            raise ValueError(f"basis không hợp lệ: {basis}")
        entry_id = uuid4()
        await session.execute(
            sa.insert(tables.cost_entries).values(
                id=entry_id,
                workspace_id=workspace_id,
                run_id=run_id,
                execution_id=execution_id,
                call_id=call_id,
                amount=amount,
                currency=currency,
                basis=basis,
                price_snapshot_id=price_snapshot_id,
                coverage=coverage,
                record_state=record_state,
                settled_at=datetime.now(UTC) if record_state == "settled" else None,
            )
        )
        return entry_id

    async def aggregate_run(self, session: AsyncSession, *, workspace_id: UUID, run_id: UUID) -> CostAggregate:
        calls = (
            await session.execute(
                sa.select(tables.model_calls.c.id, tables.model_calls.c.record_state).where(
                    tables.model_calls.c.workspace_id == workspace_id,
                    tables.model_calls.c.run_id == run_id,
                )
            )
        ).all()

        entries = (
            await session.execute(
                sa.select(
                    tables.cost_entries.c.basis,
                    tables.cost_entries.c.currency,
                    tables.cost_entries.c.amount,
                    tables.cost_entries.c.record_state,
                    tables.cost_entries.c.call_id,
                    tables.cost_entries.c.coverage,
                ).where(
                    tables.cost_entries.c.workspace_id == workspace_id,
                    tables.cost_entries.c.run_id == run_id,
                )
            )
        ).all()

        return CostAggregate.from_rows(calls, entries)

    async def record_price_snapshot(
        self,
        session: AsyncSession,
        *,
        route: ProviderRoute | str,
        model: str,
        currency: str,
        basis: str,
        input_per_million: Decimal | str | None = None,
        output_per_million: Decimal | str | None = None,
        source: str | None = None,
    ) -> UUID:
        snapshot_id = uuid4()
        route_str = route.value if isinstance(route, ProviderRoute) else str(route)
        await session.execute(
            sa.insert(tables.price_snapshots).values(
                id=snapshot_id,
                provider_route=route_str,
                model=model,
                currency=currency,
                input_per_million=input_per_million,
                output_per_million=output_per_million,
                basis=basis,
                source=source,
            )
        )
        return snapshot_id

    async def price_at(
        self,
        session: AsyncSession,
        *,
        route: ProviderRoute | str,
        model: str,
        at: datetime,
    ) -> dict | None:
        route_str = route.value if isinstance(route, ProviderRoute) else str(route)
        row = (
            await session.execute(
                sa.select(tables.price_snapshots)
                .where(
                    tables.price_snapshots.c.provider_route == route_str,
                    tables.price_snapshots.c.model == model,
                    tables.price_snapshots.c.created_at <= at,
                )
                .order_by(tables.price_snapshots.c.created_at.desc(), tables.price_snapshots.c.id.desc())
                .limit(1)
            )
        ).one_or_none()
        if row is None:
            return None
        return {
            "snapshot_id": row.id,
            "currency": row.currency,
            "input_per_million": row.input_per_million,
            "output_per_million": row.output_per_million,
            "basis": row.basis,
            "created_at": row.created_at,
        }

    async def usage_by_phase(self, session: AsyncSession, *, workspace_id: UUID, run_id: UUID) -> dict[str, dict]:
        rows = (
            await session.execute(
                sa.select(
                    tables.model_calls.c.purpose,
                    tables.model_calls.c.record_state,
                    tables.model_calls.c.usage_input,
                    tables.model_calls.c.usage_output,
                    tables.model_calls.c.usage_cached,
                ).where(
                    tables.model_calls.c.workspace_id == workspace_id,
                    tables.model_calls.c.run_id == run_id,
                )
            )
        ).all()
        phases: dict[str, dict] = {}
        for row in rows:
            bucket = phases.setdefault(
                row.purpose,
                {"calls": 0, "settled": 0, "unknown": 0, "input_tokens": 0, "output_tokens": 0, "cached_tokens": 0},
            )
            bucket["calls"] += 1
            if row.record_state == "settled":
                bucket["settled"] += 1
                bucket["input_tokens"] += row.usage_input or 0
                bucket["output_tokens"] += row.usage_output or 0
                bucket["cached_tokens"] += row.usage_cached or 0
            else:
                bucket["unknown"] += 1
        return phases

    async def wall_time_seconds(self, session: AsyncSession, *, workspace_id: UUID, run_id: UUID) -> dict:
        rows = (
            await session.execute(
                sa.select(tables.model_calls.c.started_at, tables.model_calls.c.ended_at).where(
                    tables.model_calls.c.workspace_id == workspace_id,
                    tables.model_calls.c.run_id == run_id,
                )
            )
        ).all()
        intervals = [
            (row.started_at, row.ended_at)
            for row in rows
            if row.started_at is not None and row.ended_at is not None and row.ended_at >= row.started_at
        ]
        unknown_intervals = sum(1 for row in rows if row.ended_at is None)
        intervals.sort(key=lambda item: item[0])
        total = 0.0
        current_start = None
        current_end = None
        for start, end in intervals:
            if current_start is None:
                current_start, current_end = start, end
                continue
            if start <= current_end:
                current_end = max(current_end, end)
            else:
                total += (current_end - current_start).total_seconds()
                current_start, current_end = start, end
        if current_start is not None and current_end is not None:
            total += (current_end - current_start).total_seconds()
        return {"wall_time_seconds": round(total, 3), "unknown_intervals": unknown_intervals}


def _has_observed(usage: Usage) -> bool:
    return any(value is not None for value in (usage.input_tokens, usage.output_tokens, usage.cached_tokens))


def _current_month():
    today = datetime.now(UTC).date()
    return today.replace(day=1)
