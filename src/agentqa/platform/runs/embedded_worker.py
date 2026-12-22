from __future__ import annotations

import asyncio
import contextlib
import logging
import os
from collections.abc import Callable, Mapping
from typing import Any
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from agentqa.platform.frames import DynamicSupervisorFrameClient, FrameEndpoint
from agentqa.platform.queue import JobQueue
from agentqa.platform.runs.coordinator import RunEventRecorder
from agentqa.platform.runs.worker import RunWorker
from agentqa.platform.runs.worker_daemon import LocalSupervisor, RemoteCoordinator
from agentqa.platform.storage import tables
from agentqa.platform.storage.database import create_engine, create_session_factory
from agentqa.platform.storage.roles import ROLE_API, ROLE_SUPERVISOR, ROLE_WORKER
from agentqa.platform.storage.scope import set_principal, set_scope

logger = logging.getLogger(__name__)


class EmbeddedLocalWorker:
    def __init__(
        self,
        *,
        dsn_by_role: Mapping[str, str],
        api_engine: AsyncEngine,
        frame_registry: DynamicSupervisorFrameClient | None = None,
        poll_seconds: float = 1.5,
        agent_models: str | None = None,
        supervisor_factory: Callable[..., Any] | None = None,
    ) -> None:
        self._dsn_by_role = dict(dsn_by_role)
        self._api_engine = api_engine
        self._api_factory = create_session_factory(api_engine)
        self._frame_registry = frame_registry
        self._poll_seconds = poll_seconds
        self._agent_models = agent_models or os.environ.get("AGENTQA_AGENT_MODELS", "byok")
        self._supervisor_factory = supervisor_factory or LocalSupervisor
        self._worker_engine: AsyncEngine | None = None
        self._supervisors: dict[tuple[UUID, UUID], Any] = {}
        self._stop = asyncio.Event()
        self._task: asyncio.Task[None] | None = None

    def start(self) -> None:
        if self._task is not None and not self._task.done():
            return
        self._stop.clear()
        self._task = asyncio.create_task(self._loop(), name="agentqa-embedded-worker")

    async def stop(self) -> None:
        self._stop.set()
        if self._task is not None:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
            self._task = None
        for supervisor in self._supervisors.values():
            with contextlib.suppress(Exception):
                supervisor.stop()
        self._supervisors.clear()
        if self._worker_engine is not None:
            await self._worker_engine.dispose()
            self._worker_engine = None

    def _ensure_worker_engine(self) -> AsyncEngine:
        if self._worker_engine is None:
            dsn = self._dsn_by_role.get(ROLE_WORKER) or self._dsn_by_role[ROLE_API]
            self._worker_engine = create_engine(dsn)
        return self._worker_engine

    async def _workspace_principals(self) -> list[tuple[UUID, UUID]]:
        memberships = tables.memberships.c
        pairs: dict[UUID, UUID] = {}
        async with self._api_factory() as session, session.begin():
            users = await session.scalars(
                sa.select(tables.users.c.id)
                .where(tables.users.c.status == "active")
                .order_by(tables.users.c.created_at, tables.users.c.id)
            )
            for user_id in users:
                await set_principal(session, principal_id=user_id)
                workspaces = await session.scalars(
                    sa.select(memberships.workspace_id)
                    .where(memberships.user_id == user_id, memberships.role.in_(("owner", "editor", "runner")))
                    .order_by(memberships.created_at)
                )
                for workspace_id in workspaces:
                    pairs.setdefault(workspace_id, user_id)
        return list(pairs.items())

    async def _next_queued_run_id(self, engine: AsyncEngine, workspace_id: UUID, principal_id: UUID) -> UUID | None:
        factory = create_session_factory(engine)
        async with factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            row = (
                await session.execute(
                    sa.select(tables.jobs.c.run_id)
                    .where(
                        tables.jobs.c.workspace_id == workspace_id,
                        tables.jobs.c.state == "queued",
                    )
                    .order_by(tables.jobs.c.created_at)
                    .limit(1)
                )
            ).one_or_none()
        return row.run_id if row is not None else None

    def _ensure_supervisor(self, workspace_id: UUID, principal_id: UUID) -> Any:
        key = (workspace_id, principal_id)
        existing = self._supervisors.get(key)
        if existing is not None:
            process = getattr(existing, "_process", None)
            if process is None or process.poll() is None:
                return existing
            with contextlib.suppress(Exception):
                existing.stop()
            self._supervisors.pop(key, None)
        supervisor_dsn = self._dsn_by_role.get(ROLE_SUPERVISOR) or self._dsn_by_role[ROLE_API]
        provider_dsn = self._dsn_by_role.get(ROLE_API, supervisor_dsn)
        supervisor = self._supervisor_factory(
            supervisor_dsn=supervisor_dsn,
            provider_dsn=provider_dsn,
            agent_models=self._agent_models,
            workspace_id=workspace_id,
            principal_id=principal_id,
            fixture_base_url=os.environ.get("AGENTQA_FIXTURE_BASE_URL", ""),
            fixture_control_token=os.environ.get("AGENTQA_FIXTURE_CONTROL_TOKEN", ""),
            fixture_origin=os.environ.get("AGENTQA_FIXTURE_ORIGIN", ""),
            workspace_root=os.environ.get("AGENTQA_WORKSPACE_ROOT"),
        )
        self._supervisors[key] = supervisor
        return supervisor

    async def poll_once(self) -> int:
        pairs = await self._workspace_principals()
        if not pairs:
            return 0
        engine = self._ensure_worker_engine()
        processed = 0
        for workspace_id, principal_id in pairs:
            try:
                run_id = await self._next_queued_run_id(engine, workspace_id, principal_id)
                if run_id is None:
                    continue
                supervisor = await asyncio.to_thread(self._ensure_supervisor, workspace_id, principal_id)
                endpoint = FrameEndpoint(host="127.0.0.1", port=supervisor.port, token=supervisor.token)
                if self._frame_registry is not None:
                    self._frame_registry.register(endpoint, session_key=str(run_id))
                queue = JobQueue(
                    create_session_factory(engine),
                    workspace_id=workspace_id,
                    principal_id=principal_id,
                )
                worker = RunWorker(
                    queue=queue,
                    coordinator=RemoteCoordinator(supervisor),
                    recorder=RunEventRecorder(engine),
                    engine=engine,
                    principal_id=principal_id,
                    workspace_id=workspace_id,
                    worker_id="embedded-local-worker",
                )
                summary = await worker.run_once()
                if summary is not None:
                    processed += 1
            except Exception:
                logger.exception("embedded_local_worker_workspace_failed workspace_id=%s", workspace_id)
        return processed

    async def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                processed = await self.poll_once()
                if processed > 0:
                    continue
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("embedded_local_worker_poll_failed")
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(self._stop.wait(), timeout=self._poll_seconds)
