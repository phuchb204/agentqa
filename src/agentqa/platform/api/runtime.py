from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Literal

import httpx
from sqlalchemy.ext.asyncio import AsyncEngine

from agentqa.contracts.models import ProviderRoute
from agentqa.contracts.ports import CallLedgerPort, GenerativeModelPort
from agentqa.platform.artifacts.service import ArtifactService
from agentqa.platform.artifacts.store import FileSystemBlobStore
from agentqa.platform.authoring.service import AuthoringService
from agentqa.platform.browser_engine import WorkspaceBrowserEngine
from agentqa.platform.bundles.service import BundleService
from agentqa.platform.cache.service import DecisionCacheService
from agentqa.platform.chat.mcp import McpClientService
from agentqa.platform.chat.output_spill import ToolOutputSpiller
from agentqa.platform.chat.repository import AgentRuntimeRepository
from agentqa.platform.chat.service import ChatOrchestrator
from agentqa.platform.chat.tools import AdhocVerifyHook, ChatToolRuntime
from agentqa.platform.comparison.service import ComparisonService
from agentqa.platform.datasets.service import DatasetService
from agentqa.platform.diagnostics.service import DiagnosticService
from agentqa.platform.events.service import EventService
from agentqa.platform.exploration.service import ExplorationPort, ExplorationService
from agentqa.platform.extraction.service import ExtractionService
from agentqa.platform.frames import (
    BrowserFramePort,
    DynamicSupervisorFrameClient,
    FrameEndpoint,
    SupervisorFrameClient,
)
from agentqa.platform.identity.authorization import AuthorizationService
from agentqa.platform.identity.bootstrap import LocalBootstrapService
from agentqa.platform.identity.sessions import DEFAULT_SESSION_TTL, SessionService, TokenService
from agentqa.platform.identity.users import UserService
from agentqa.platform.providers.oauth import ProviderOAuthManager
from agentqa.platform.providers.resolver import ProviderResolver
from agentqa.platform.providers.service import ProviderService
from agentqa.platform.reports.service import ReportService
from agentqa.platform.requirements.impact import RequirementImpactService
from agentqa.platform.retention import RetentionService
from agentqa.platform.revisions.service import RevisionService
from agentqa.platform.runs.embedded_worker import EmbeddedLocalWorker
from agentqa.platform.runs.service import RunService
from agentqa.platform.scheduler import SchedulerService
from agentqa.platform.security.credentials import CredentialService, EnvelopeService, MasterKeyring
from agentqa.platform.security.egress import Resolver
from agentqa.platform.security.grants import GrantService
from agentqa.platform.security.origin import OriginPolicy
from agentqa.platform.security.redaction import RedactionService
from agentqa.platform.security.taint import TAINT_REGISTRY, TaintRegistry
from agentqa.platform.sources.service import SourceService
from agentqa.platform.storage.database import create_engine
from agentqa.platform.storage.roles import ROLE_API
from agentqa.platform.suites.service import SuiteService
from agentqa.platform.usage.service import UsageLedgerService

DEFAULT_PROVIDER_ENDPOINTS: dict[ProviderRoute, str] = {
    ProviderRoute.OPENCODE_ZEN: "https://opencode.ai/zen/v1",
    ProviderRoute.OPENCODE_GO: "https://opencode.ai/zen/go/v1",
    ProviderRoute.COMMANDCODE_CHAT: "https://api.commandcode.ai/provider/v1",
    ProviderRoute.COMMANDCODE_SYSTEMONE: "https://api.commandcode.ai/provider/v1",
}


@dataclass(frozen=True)
class RuntimeProfile:
    kind: Literal["local", "shared"]
    allowed_origins: frozenset[str] = frozenset()
    auto_login: bool = False
    embedded_worker: bool = False

    @classmethod
    def local(cls, *, auto_login: bool = False, embedded_worker: bool = False) -> RuntimeProfile:
        return cls(kind="local", auto_login=auto_login, embedded_worker=embedded_worker)

    @classmethod
    def shared(cls, allowed_origins: frozenset[str]) -> RuntimeProfile:
        profile = cls(kind="shared", allowed_origins=allowed_origins)
        profile.origin_policy()
        return profile

    def origin_policy(self) -> OriginPolicy:
        if self.kind == "shared":
            return OriginPolicy.shared(self.allowed_origins)
        return OriginPolicy.local()


@dataclass
class PlatformRuntime:
    profile: RuntimeProfile
    engines: Mapping[str, AsyncEngine]
    users: UserService
    sessions: SessionService
    tokens: TokenService
    authorization: AuthorizationService
    bootstrap: LocalBootstrapService
    taint: TaintRegistry
    redaction: RedactionService
    envelope: EnvelopeService
    credentials: CredentialService
    grants: GrantService
    revisions: RevisionService
    runs: RunService
    events: EventService
    usage: UsageLedgerService
    artifacts: ArtifactService
    extraction: ExtractionService
    sources: SourceService
    requirement_impact: RequirementImpactService
    authoring: AuthoringService
    exploration: ExplorationService
    bundles: BundleService
    suites: SuiteService
    datasets: DatasetService
    cache: DecisionCacheService
    diagnostics: DiagnosticService
    reports: ReportService
    comparison: ComparisonService
    scheduler: SchedulerService
    providers: ProviderService
    provider_oauth: ProviderOAuthManager
    provider_resolver: ProviderResolver
    agent_repo: AgentRuntimeRepository
    mcp: McpClientService
    chat_tools: ChatToolRuntime
    chat: ChatOrchestrator
    browser_frames: BrowserFramePort | None
    browser_engine: WorkspaceBrowserEngine
    retention: RetentionService
    embedded_worker: EmbeddedLocalWorker | None = None

    @classmethod
    def build(
        cls,
        *,
        profile: RuntimeProfile,
        dsn_by_role: Mapping[str, str],
        master_keyring: MasterKeyring | None = None,
        taint: TaintRegistry | None = None,
        session_ttl: timedelta = DEFAULT_SESSION_TTL,
        provider_endpoints: Mapping[ProviderRoute, str] | None = None,
        artifact_store: FileSystemBlobStore | None = None,
        generative_model: GenerativeModelPort | None = None,
        exploration_port: ExplorationPort | None = None,
        browser_frames: BrowserFramePort | None = None,
        provider_http_client: httpx.AsyncClient | None = None,
        provider_dns_resolver: Resolver | None = None,
        allow_private_provider_hosts: bool = False,
        mcp_http_client: httpx.AsyncClient | None = None,
        allow_private_mcp_hosts: bool = False,
        adhoc_verify_hook: AdhocVerifyHook | None = None,
        chat_ledger: CallLedgerPort | None = None,
    ) -> PlatformRuntime:
        engines = {role: create_engine(dsn) for role, dsn in dsn_by_role.items()}
        api_engine = engines[ROLE_API]
        registry = taint or TAINT_REGISTRY
        redaction = RedactionService(registry)
        keyring = master_keyring or MasterKeyring.synthetic()
        envelope = EnvelopeService(keyring)
        credentials = CredentialService(envelope)
        sessions = SessionService(api_engine, ttl=session_ttl)
        bootstrap = LocalBootstrapService(policy=profile.origin_policy(), sessions=sessions)
        grants = GrantService(
            resolver=_grant_resolver(api_engine, credentials),
            provider_origins=provider_endpoints or DEFAULT_PROVIDER_ENDPOINTS,
        )
        events = EventService(api_engine)
        store = artifact_store or FileSystemBlobStore(Path("artifacts") / "store")
        extraction = ExtractionService()
        revisions = RevisionService(api_engine)
        usage = UsageLedgerService()
        artifacts = ArtifactService(api_engine, store, taint=registry)
        runs_service = RunService(api_engine, events=events)
        comparison = ComparisonService(api_engine)
        providers_service = ProviderService(
            api_engine,
            credentials=credentials,
            taint=registry,
            http_client=provider_http_client,
            allow_private_hosts=allow_private_provider_hosts,
            dns_resolver=provider_dns_resolver,
        )
        provider_resolver = ProviderResolver(providers_service, http_client=provider_http_client)
        agent_repo = AgentRuntimeRepository(api_engine)
        mcp_service = McpClientService(
            api_engine,
            repository=agent_repo,
            credentials=credentials,
            taint=registry,
            http_client=mcp_http_client or provider_http_client,
            allow_private_hosts=allow_private_mcp_hosts or allow_private_provider_hosts,
            dns_resolver=provider_dns_resolver,
        )
        spiller = ToolOutputSpiller(artifacts)
        decision_cache = DecisionCacheService(api_engine)
        browser_engine = WorkspaceBrowserEngine(allow_local=profile.kind == "local")
        chat_tools = ChatToolRuntime(
            api_engine,
            repository=agent_repo,
            revisions=revisions,
            runs=runs_service,
            comparison=comparison,
            artifacts=artifacts,
            spiller=spiller,
            mcp=mcp_service,
            adhoc_verify_hook=adhoc_verify_hook,
            browser_engine=browser_engine,
            provider_resolver=provider_resolver,
            ledger=chat_ledger,
            cache=decision_cache,
        )
        chat_orchestrator = ChatOrchestrator(
            repository=agent_repo,
            tools=chat_tools,
            runs=runs_service,
            provider_resolver=provider_resolver,
            default_model=generative_model,
            ledger=chat_ledger,
        )
        env_endpoint = FrameEndpoint.from_environment()
        frame_registry = (
            DynamicSupervisorFrameClient(env_endpoint)
            if browser_frames is None and profile.kind == "local" and profile.embedded_worker
            else None
        )
        resolved_frames: BrowserFramePort | None = (
            browser_frames
            if browser_frames is not None
            else (
                frame_registry
                if frame_registry is not None
                else (SupervisorFrameClient(env_endpoint) if env_endpoint is not None else None)
            )
        )
        embedded_worker = (
            EmbeddedLocalWorker(
                dsn_by_role=dsn_by_role,
                api_engine=api_engine,
                frame_registry=frame_registry,
            )
            if profile.kind == "local" and profile.embedded_worker
            else None
        )
        return cls(
            profile=profile,
            engines=engines,
            users=UserService(api_engine),
            sessions=sessions,
            tokens=TokenService(api_engine),
            authorization=AuthorizationService(api_engine),
            bootstrap=bootstrap,
            taint=registry,
            redaction=redaction,
            envelope=envelope,
            credentials=credentials,
            grants=grants,
            revisions=revisions,
            runs=runs_service,
            events=events,
            usage=usage,
            artifacts=artifacts,
            extraction=extraction,
            sources=SourceService(
                api_engine,
                store=store,
                extraction=extraction,
                redaction=redaction,
                taint=registry,
            ),
            requirement_impact=RequirementImpactService(api_engine),
            authoring=AuthoringService(
                api_engine,
                model=generative_model,
                revisions=revisions,
                usage=usage,
                provider_resolver=provider_resolver,
            ),
            exploration=ExplorationService(
                api_engine,
                port=exploration_port or _BrowserExplorationAdapter(browser_engine),
            ),
            bundles=BundleService(api_engine, revisions=revisions),
            suites=SuiteService(api_engine),
            datasets=DatasetService(api_engine),
            cache=decision_cache,
            diagnostics=DiagnosticService(
                api_engine,
                model=generative_model,
                usage=usage,
                provider_resolver=provider_resolver,
            ),
            reports=ReportService(api_engine, artifacts),
            comparison=comparison,
            scheduler=SchedulerService(api_engine, run_service=runs_service),
            providers=providers_service,
            provider_oauth=ProviderOAuthManager(providers_service),
            provider_resolver=provider_resolver,
            agent_repo=agent_repo,
            mcp=mcp_service,
            chat_tools=chat_tools,
            chat=chat_orchestrator,
            browser_frames=resolved_frames,
            browser_engine=browser_engine,
            retention=RetentionService(api_engine, store),
            embedded_worker=embedded_worker,
        )

    async def aclose(self) -> None:
        if self.embedded_worker is not None:
            await self.embedded_worker.stop()
        await self.provider_oauth.aclose()
        await self.browser_engine.aclose()
        for engine in self.engines.values():
            await engine.dispose()


class _BrowserExplorationAdapter:
    def __init__(self, engine: WorkspaceBrowserEngine) -> None:
        self._engine = engine
        self._workspace_key = "exploration-shared"

    async def open(self, base_url: str) -> None:
        await self._engine.navigate(self._workspace_key, "goto", url=base_url)

    async def snapshot(self, url: str) -> dict:
        await self._engine.navigate(self._workspace_key, "goto", url=url)
        raw = await self._engine.agent_snapshot(self._workspace_key)
        elements = raw.get("elements") or []
        return {
            "url": raw.get("url") or url,
            "title": raw.get("title") or "",
            "links": [],
            "controls": [
                {
                    "role": item.get("role") or item.get("tag") or "element",
                    "name": item.get("name") or item.get("selector") or "",
                }
                for item in elements
                if isinstance(item, dict)
            ],
        }

    async def attempt_write(self, url: str) -> bool:
        return False


def _grant_resolver(engine: AsyncEngine, credentials: CredentialService):
    from agentqa.contracts.values import SensitiveValue
    from agentqa.platform.security.grants import SecretGrant
    from agentqa.platform.storage.database import create_session_factory
    from agentqa.platform.storage.scope import set_scope

    factory = create_session_factory(engine)

    async def resolve(grant: SecretGrant) -> SensitiveValue:
        async with factory() as session, session.begin():
            await set_scope(session, principal_id=grant.principal, workspace_id=grant.workspace_id)
            return await credentials.resolve(
                session,
                workspace_id=grant.workspace_id,
                credential_id=grant.credential_id,
                version=grant.credential_version,
            )

    return resolve
