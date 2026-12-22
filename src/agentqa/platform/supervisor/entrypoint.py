from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from agentqa.agent.browser import BrowserSession, PlaywrightActionPort, PlaywrightReadPort, SafeEvidenceService
from agentqa.agent.browser.files import DirectoryFileResolver
from agentqa.agent.browser.journals import DownloadJournal, NetworkJournal
from agentqa.agent.replay import PlaywrightSceneProvider
from agentqa.contracts.actions import ActionCommand, ActionReceipt
from agentqa.contracts.values import SensitiveValue
from agentqa.platform.cache.service import DecisionCacheService
from agentqa.platform.fixtures import (
    CanvasdeskFixture,
    FixtureRegistry,
    ShopflowFixture,
    TaskboardFixture,
    canvasdesk_password,
    shopflow_password,
    synthetic_password,
)
from agentqa.platform.runs.composition import AgentModels
from agentqa.platform.runs.coordinator import BridgedFixtureRuns, BridgedRunEventRecorder, RunCoordinator
from agentqa.platform.runs.facts import DirectoryBaselineResolver
from agentqa.platform.security.egress import AllowedEndpoint, EgressPolicy, system_resolver
from agentqa.platform.security.proxy import EgressProxy
from agentqa.platform.security.redaction import RedactionService
from agentqa.platform.security.sandbox import select_profile
from agentqa.platform.security.taint import TaintRegistry
from agentqa.platform.supervisor.commands import (
    BrowserInputCommand,
    BrowserInputKind,
    BrowserNavigateCommand,
    BrowserNavigateOp,
)
from agentqa.platform.supervisor.db_bridge import SelectorJournalBridge
from agentqa.platform.supervisor.runtime import (
    ELEMENT_PICKER_JS,
    CdpScreencastController,
    RuntimeConfig,
    SupervisorRuntime,
    build_target_descriptor_from_dom,
)
from agentqa.platform.supervisor.server import SupervisorServer


class NullRedactor:
    def redact_text(self, text: str) -> str:
        return text

    def redact_structure(self, value: Any) -> Any:
        return value


@dataclass(frozen=True)
class MemoryArtifact:
    data: bytes
    media_type: str


class MemorySink:
    def __init__(self) -> None:
        self.count = 0
        self.records: dict[str, MemoryArtifact] = {}

    def put(self, label: str, payload: bytes, media_type: str) -> str:
        self.count += 1
        ref = f"mem://{label}/{self.count}"
        self.records[ref] = MemoryArtifact(data=payload, media_type=media_type)
        return ref

    def get(self, ref: str) -> MemoryArtifact:
        record = self.records.get(ref)
        if record is None:
            raise KeyError(ref)
        return record


class FaultSink(MemorySink):
    def put(self, label: str, payload: bytes, media_type: str) -> str:
        raise OSError("storage fault injected")


class FixtureSecretBroker:
    def __init__(self) -> None:
        self._namespace: str | None = None

    def set_namespace(self, namespace: str) -> None:
        self._namespace = namespace

    def resolve(self, grant_ref: str) -> SensitiveValue:
        parts = grant_ref.split(".")
        if len(parts) == 3 and self._namespace:
            app, user, field = parts
            password_factory = {
                "taskboard": synthetic_password,
                "shopflow": shopflow_password,
                "canvasdesk": canvasdesk_password,
            }.get(app)
            if password_factory is not None:
                if field == "password":
                    return SensitiveValue(password_factory(self._namespace, user))
                return SensitiveValue(user)
        raise KeyError(f"grant '{grant_ref}' không resolve được")


def register_fixture_endpoint(registry: FixtureRegistry, value: str) -> None:
    parts = value.split("|")
    if len(parts) != 3 or not all(parts):
        raise ValueError(f"fixture endpoint phải là 'fixture_id@version|base_url|control_token': {value!r}")
    ref, base_url, control_token = parts
    fixture_id = ref.partition("@")[0]
    handlers = {
        "taskboard": TaskboardFixture,
        "shopflow": ShopflowFixture,
        "canvasdesk": CanvasdeskFixture,
    }
    handler = handlers.get(fixture_id)
    if handler is None:
        raise ValueError(f"fixture '{fixture_id}' không được hỗ trợ")
    registry.register(handler(base_url, control_token))


class LossExecutor:
    def __init__(self, inner: PlaywrightActionPort, trigger_intent: str) -> None:
        self._inner = inner
        self._trigger = trigger_intent

    async def dispatch(self, command: ActionCommand) -> ActionReceipt:
        receipt = await self._inner.dispatch(command)
        if (
            command.target is not None
            and command.target.intent == self._trigger
            and receipt.outcome.value == "succeeded"
        ):
            raise TimeoutError("response lost sau side effect")
        return receipt


class LazyContextExecutor:
    def __init__(self, port: PlaywrightActionPort, contexts: Any) -> None:
        self._port = port
        self._contexts = contexts

    async def dispatch(self, command: ActionCommand) -> ActionReceipt:
        key = str(command.run_id)
        if key not in self._contexts.context_keys():
            await self._contexts.open(key)
        return await self._port.dispatch(command)


def parse_endpoint(value: str) -> AllowedEndpoint:
    if "://" in value:
        from urllib.parse import urlsplit

        parsed = urlsplit(value)
        if (
            parsed.scheme not in ("http", "https")
            or not parsed.hostname
            or parsed.username is not None
            or parsed.path not in ("", "/")
            or parsed.query
            or parsed.fragment
            or parsed.port == 0
        ):
            raise argparse.ArgumentTypeError("Origin HTTP(S) không được chứa thông tin đăng nhập hoặc đường dẫn")
        value = f"{parsed.hostname}:{parsed.port or (443 if parsed.scheme == 'https' else 80)}"
    parts = value.split(":", 2)
    if len(parts) < 2:
        raise argparse.ArgumentTypeError(f"endpoint phải là host:port: {value!r}")
    host = parts[0]
    port = int(parts[1])
    if len(parts) > 2:
        from ipaddress import ip_address

        try:
            addresses = tuple(str(ip_address(addr)) for addr in parts[2].split("|"))
        except ValueError as exc:
            raise argparse.ArgumentTypeError("Danh sách địa chỉ IP không hợp lệ") from exc
    else:
        addresses = (host,) if _is_literal(host) else ("127.0.0.1",)
    return AllowedEndpoint(host=host, port=port, addresses=addresses)


def _is_literal(host: str) -> bool:
    return all(part.isdigit() for part in host.split(".") if part != "")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dsn", required=True)
    parser.add_argument("--workspace-id", required=True)
    parser.add_argument("--principal-id", required=True)
    parser.add_argument("--supervisor-id", required=True)
    parser.add_argument("--fence-epoch", type=int, default=1)
    parser.add_argument("--lease-seconds", type=float, default=30.0)
    parser.add_argument("--control-token", required=True)
    parser.add_argument("--allow-origin", action="append", type=parse_endpoint, default=[])
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--fixture-base-url", default="")
    parser.add_argument("--fixture-control-token", default="")
    parser.add_argument("--fixture-endpoint", action="append", default=[])
    parser.add_argument("--baseline-dir", default="")
    parser.add_argument("--fault-loss-intent", default="")
    parser.add_argument("--fault-storage", action="store_true")
    parser.add_argument("--agent-models", choices=["none", "fake", "live", "byok", "pinned"], default="none")
    parser.add_argument("--provider-dsn", default="")
    parser.add_argument("--llm-provider", default="")
    parser.add_argument("--llm-model", default="")
    parser.add_argument("--decision-provider", default="")
    parser.add_argument("--decision-model", default="")
    parser.add_argument("--decision-mode", default="")
    parser.add_argument("--agent-script", default="")
    parser.add_argument("--upload-dir", default="")
    return parser


async def run(args: argparse.Namespace) -> None:
    policy = EgressPolicy(args.allow_origin, resolver=system_resolver)
    proxy = EgressProxy(policy)
    await proxy.start()
    temp_root = tempfile.mkdtemp(prefix="agentqa-supervisor-")
    profile = select_profile(
        workspace_root=_workspace_root(),
        temp_root=temp_root,
        proxy_url=proxy.url,
    )
    session = BrowserSession(profile.launch)
    await session.start()
    sink = FaultSink() if args.fault_storage else MemorySink()
    taint = TaintRegistry()
    evidence = SafeEvidenceService(redactor=RedactionService(taint), sink=sink, taint=taint)
    broker = FixtureSecretBroker()
    file_resolver = DirectoryFileResolver(args.upload_dir) if args.upload_dir else None
    downloads = DownloadJournal()
    network = NetworkJournal()
    action_port = PlaywrightActionPort(
        session.contexts,
        evidence,
        secret_resolver=broker,
        navigation_guard=policy,
        file_resolver=file_resolver,
        downloads=downloads,
    )
    executor: Any = LazyContextExecutor(action_port, session.contexts)
    if args.fault_loss_intent:
        executor = LossExecutor(action_port, args.fault_loss_intent)
    read_port = PlaywrightReadPort(session.contexts, evidence, network=network, downloads=downloads)
    bridge = SelectorJournalBridge(
        dsn=args.dsn,
        workspace_id=UUID(args.workspace_id),
        principal_id=UUID(args.principal_id),
        supervisor_id=args.supervisor_id,
    )
    bridge.start()
    runtime = SupervisorRuntime(
        bridge,
        executor,
        RuntimeConfig(
            supervisor_id=args.supervisor_id,
            fence_epoch=args.fence_epoch,
            lease_seconds=args.lease_seconds,
        ),
    )
    fixture_registry = FixtureRegistry()
    if args.fixture_base_url:
        fixture_registry.register(TaskboardFixture(args.fixture_base_url, args.fixture_control_token))
    for endpoint in args.fixture_endpoint:
        register_fixture_endpoint(fixture_registry, endpoint)
    baseline_resolver = DirectoryBaselineResolver(Path(args.baseline_dir)) if args.baseline_dir else None
    agent_models = AgentModels()
    agent_models_provider = None
    byok_engine = None
    if args.agent_models == "fake":
        if args.agent_script:
            from importlib import import_module
            from pathlib import Path as _Path

            module = import_module("tests.support.agent_models")
            agent_models = module.load_agent_models(_Path(args.agent_script))
        else:
            from agentqa.models.fakes import FakeGo, FakeJev

            agent_models = AgentModels(generative=FakeGo(), decision=FakeJev())
    if args.agent_models == "live":
        agent_models = _build_live_models(sink)
    if args.agent_models == "pinned":
        agent_models = await _build_pinned_models(args, sink)
    if args.agent_models == "byok":
        byok_engine, resolve_models = _build_byok_models_provider(
            dsn=args.provider_dsn or args.dsn,
            taint=taint,
            sink=sink,
        )

        async def agent_models_provider(spec: Any) -> AgentModels:
            return await bridge.call_factory(lambda: resolve_models(spec))

    fixture_runs = BridgedFixtureRuns(bridge, args.dsn, fixture_registry)
    coordinator = RunCoordinator(
        runtime=runtime,
        contexts=session.contexts,
        read_port=read_port,
        scene_provider=PlaywrightSceneProvider(session.contexts),
        fixtures=fixture_registry,
        recorder=BridgedRunEventRecorder(bridge, args.dsn),
        secret_namespace_hook=broker.set_namespace,
        agent_models=agent_models,
        agent_models_provider=agent_models_provider,
        taint=taint,
        fixture_runs=fixture_runs,
        baseline_resolver=baseline_resolver,
        cache=DecisionCacheService(byok_engine, dispatch=bridge.call_factory) if byok_engine is not None else None,
    )
    screencast = CdpScreencastController(image_format="jpeg", quality=75, max_fps=12)

    async def latest_frame(context_key: str) -> dict[str, Any] | None:
        try:
            page = await session.contexts.page(context_key)
        except Exception:
            return None
        return await screencast.capture_frame(context_key, page)

    async def dispatch_input(context_key: str, command: BrowserInputCommand) -> None:
        page = await session.contexts.page(context_key)
        if command.kind == BrowserInputKind.MOUSE_MOVE and command.x is not None and command.y is not None:
            await page.mouse.move(command.x, command.y)
        elif command.kind == BrowserInputKind.MOUSE_DOWN and command.x is not None and command.y is not None:
            await page.mouse.move(command.x, command.y)
            await page.mouse.down(button=command.button)
        elif command.kind == BrowserInputKind.MOUSE_UP and command.x is not None and command.y is not None:
            await page.mouse.move(command.x, command.y)
            await page.mouse.up(button=command.button)
        elif command.kind == BrowserInputKind.WHEEL:
            await page.mouse.wheel(command.delta_x, command.delta_y)
        elif command.kind == BrowserInputKind.KEY_DOWN and command.key:
            await page.keyboard.down(command.key)
        elif command.kind == BrowserInputKind.KEY_UP and command.key:
            await page.keyboard.up(command.key)
        elif command.kind == BrowserInputKind.TYPE_TEXT and command.text is not None:
            await page.keyboard.insert_text(command.text)

    async def dispatch_navigate(context_key: str, command: BrowserNavigateCommand) -> dict[str, Any]:
        page = await session.contexts.page(context_key)
        if command.op == BrowserNavigateOp.GOTO and command.url:
            policy.check_url(command.url)
            await page.goto(command.url, wait_until="domcontentloaded")
        elif command.op == BrowserNavigateOp.BACK:
            await page.go_back()
        elif command.op == BrowserNavigateOp.FORWARD:
            await page.go_forward()
        elif command.op == BrowserNavigateOp.RELOAD:
            await page.reload()
        elif command.op == BrowserNavigateOp.SWITCH_TAB and command.tab_id:
            lane = session.contexts.lane(context_key)
            pages = list(lane.context.pages)
            if command.tab_id.startswith("tab-"):
                index = int(command.tab_id.split("-", 1)[1])
                if 0 <= index < len(pages):
                    await pages[index].bring_to_front()
                    lane.pages["main"] = pages[index]
                    screencast.set_active_tab(context_key, command.tab_id)
        return {"url": str(page.url)}

    async def pick_element(context_key: str, x: float, y: float) -> dict[str, Any] | None:
        page = await session.contexts.page(context_key)
        raw = await page.evaluate(ELEMENT_PICKER_JS, {"x": x, "y": y})
        if not isinstance(raw, dict):
            return None
        descriptor, preview_text, box = build_target_descriptor_from_dom(raw)
        return {
            "descriptor": descriptor.model_dump(mode="json"),
            "preview_text": preview_text,
            "box": box,
        }

    server = SupervisorServer(
        runtime,
        token=args.control_token,
        port=args.port,
        coordinator=coordinator,
        frame_provider=latest_frame,
        input_handler=dispatch_input,
        navigate_handler=dispatch_navigate,
        picker_handler=pick_element,
    )
    port = await server.start()
    print(json.dumps({"port": port, "proxy": proxy.url}), flush=True)
    try:
        await asyncio.Event().wait()
    finally:
        await server.stop()
        await session.close()
        await proxy.stop()
        if byok_engine is not None:
            await bridge.call_factory(byok_engine.dispose)
        bridge.stop()


LIVE_ROUTE_DEFAULTS = {
    "opencode_go": ("AGENTQA_LLM_API_KEY", "AGENTQA_LLM_BASE_URL", "AGENTQA_LLM_MODEL"),
    "opencode_zen": ("AGENTQA_JEV_API_KEY", "AGENTQA_JEV_BASE_URL", "AGENTQA_JEV_MODEL"),
    "commandcode_chat": ("AGENTQA_CMD_API_KEY", "AGENTQA_CMD_BASE_URL", "AGENTQA_CMD_CHAT_MODEL"),
    "commandcode_systemone": ("AGENTQA_CMD_API_KEY", "AGENTQA_CMD_BASE_URL", "AGENTQA_CMD_DECISION_MODEL"),
}
LIVE_BASE_DEFAULTS = {
    "opencode_go": "https://opencode.ai/zen/go/v1",
    "opencode_zen": "https://opencode.ai/zen/v1",
    "commandcode_chat": "https://api.commandcode.ai/provider/v1",
    "commandcode_systemone": "https://api.commandcode.ai/provider/v1",
}
LIVE_MODEL_DEFAULTS = {
    "opencode_go": "deepseek-v4.1-flash",
    "opencode_zen": "jev-1.13-free",
    "commandcode_chat": "deepseek/deepseek-v4.1-flash",
    "commandcode_systemone": "typesafe/jev",
}
MODEL_PAIR_ROUTES = {
    "opencode": ("opencode_go", "opencode_zen"),
    "commandcode": ("commandcode_chat", "commandcode_systemone"),
}


def _build_live_models(sink: MemorySink) -> AgentModels:
    from agentqa.contracts.values import SensitiveValue
    from agentqa.models.commandcode import CommandCodeChatAdapter, CommandCodeSystemOneAdapter
    from agentqa.models.opencode_go import GoChatAdapter
    from agentqa.models.opencode_zen import ZenSystemOneAdapter
    from agentqa.models.wire import ImagePayload

    def load_image(ref: str) -> ImagePayload:
        artifact = sink.get(ref)
        return ImagePayload(media_type=artifact.media_type, data=artifact.data)

    def route_config(route: str) -> tuple[str, str, str]:
        key_env, base_env, model_env = LIVE_ROUTE_DEFAULTS[route]
        key = os.environ.get(key_env, "")
        if not key:
            raise SystemExit(f"live models cần biến môi trường {key_env}")
        base = os.environ.get(base_env) or LIVE_BASE_DEFAULTS[route]
        model = os.environ.get(model_env) or LIVE_MODEL_DEFAULTS[route]
        return key, base, model

    pair = os.environ.get("AGENTQA_MODEL_PAIR", "opencode")
    if pair not in MODEL_PAIR_ROUTES:
        raise SystemExit(f"AGENTQA_MODEL_PAIR không hỗ trợ: {pair} (chọn {sorted(MODEL_PAIR_ROUTES)})")
    chat_route, decision_route = MODEL_PAIR_ROUTES[pair]
    chat_key, chat_base, chat_model = route_config(chat_route)
    jev_key, jev_base, jev_model = route_config(decision_route)
    if chat_route == "commandcode_chat":
        generative = CommandCodeChatAdapter(
            base_url=chat_base,
            model=chat_model,
            api_key=SensitiveValue(chat_key),
            image_loader=load_image,
            structured_output=True,
        )
    else:
        generative = GoChatAdapter(
            base_url=chat_base,
            model=chat_model,
            api_key=SensitiveValue(chat_key),
            session_id=f"live-{uuid4().hex[:12]}",
            image_loader=load_image,
            structured_output=True,
        )
    if decision_route == "commandcode_systemone":
        decision = CommandCodeSystemOneAdapter(
            base_url=jev_base,
            model=jev_model,
            api_key=SensitiveValue(jev_key),
        )
    else:
        decision = ZenSystemOneAdapter(
            base_url=jev_base,
            model=jev_model,
            api_key=SensitiveValue(jev_key),
        )
    return AgentModels(generative=generative, decision=decision)


def _resolve_pinned_env_credentials(provider_id: str, *, is_decision: bool) -> tuple[str, str]:
    from agentqa.models.catalog import get_provider

    definition = get_provider(provider_id)
    key = (os.environ.get(definition.key_env) or "").strip() if definition.key_env else ""
    base = (
        (os.environ.get(definition.base_url_env) if definition.base_url_env else None)
        or definition.default_base_url
        or ""
    ).strip()
    if is_decision and not key:
        jev_provider = (os.environ.get("AGENTQA_JEV_PROVIDER") or "").strip()
        if jev_provider == provider_id or (not jev_provider and os.environ.get("AGENTQA_JEV_API_KEY")):
            key = (os.environ.get("AGENTQA_JEV_API_KEY") or "").strip()
            jev_base = (os.environ.get("AGENTQA_JEV_BASE_URL") or "").strip()
            if jev_base:
                base = jev_base
    if not is_decision and not key:
        llm_provider = (os.environ.get("AGENTQA_LLM_PROVIDER") or "").strip()
        if llm_provider == provider_id or (not llm_provider and os.environ.get("AGENTQA_LLM_API_KEY")):
            key = (os.environ.get("AGENTQA_LLM_API_KEY") or "").strip()
            llm_base = (os.environ.get("AGENTQA_LLM_BASE_URL") or "").strip()
            if llm_base:
                base = llm_base
    if not key:
        raise SystemExit(f"pinned provider '{provider_id}' thiếu khóa API trong biến môi trường")
    if not base:
        raise SystemExit(f"pinned provider '{provider_id}' thiếu base_url")
    return key, base


async def _resolve_pinned_db_credentials(provider_id: str, dsn: str) -> tuple[str, str]:
    import sqlalchemy as sa

    from agentqa.platform.providers.service import ProviderService
    from agentqa.platform.security.credentials import CredentialService, EnvelopeService, MasterKeyring
    from agentqa.platform.storage import tables
    from agentqa.platform.storage.database import create_engine

    def _query_sync() -> tuple[str, str]:
        async def _inner() -> tuple[str, str]:
            engine = create_engine(dsn)
            try:
                async with engine.connect() as conn:
                    row = (
                        await conn.execute(
                            sa.select(
                                tables.provider_connections.c.id,
                                tables.provider_connections.c.workspace_id,
                            )
                            .where(
                                tables.provider_connections.c.provider_id == provider_id,
                                tables.provider_connections.c.status == "active",
                            )
                            .order_by(tables.provider_connections.c.updated_at.desc())
                            .limit(1)
                        )
                    ).first()
                    if row is None:
                        return "", ""
                    member = (
                        await conn.execute(
                            sa.select(tables.memberships.c.user_id)
                            .where(tables.memberships.c.workspace_id == row.workspace_id)
                            .limit(1)
                        )
                    ).first()
                    if member is None:
                        return "", ""
                envelope = EnvelopeService(MasterKeyring.synthetic())
                service = ProviderService(engine, credentials=CredentialService(envelope))
                spec, secret = await service.resolve_connection_secret(
                    workspace_id=row.workspace_id,
                    principal_id=member.user_id,
                    connection_id=row.id,
                )
                return secret.reveal(), spec.base_url
            finally:
                await engine.dispose()

        loop = asyncio.SelectorEventLoop() if sys.platform == "win32" else asyncio.new_event_loop()
        try:
            return loop.run_until_complete(_inner())
        finally:
            loop.run_until_complete(loop.shutdown_asyncgens())
            loop.close()

    return await asyncio.to_thread(_query_sync)


async def _build_pinned_models(args: argparse.Namespace, sink: MemorySink) -> AgentModels:
    from agentqa.contracts.models import ProviderRoute
    from agentqa.contracts.providers import DecisionMode, WireProtocol
    from agentqa.contracts.values import SensitiveValue
    from agentqa.models.catalog import default_decision_mode, get_provider
    from agentqa.models.drivers import is_google_native_decision_model
    from agentqa.models.factory import create_decision_model, create_generative_model
    from agentqa.models.wire import ImagePayload

    def load_image(ref: str) -> ImagePayload:
        artifact = sink.get(ref)
        return ImagePayload(media_type=artifact.media_type, data=artifact.data)

    generative = None
    decision = None
    if args.llm_provider:
        llm_def = get_provider(args.llm_provider)
        llm_key, llm_base = ("", "")
        if args.provider_dsn:
            llm_key, llm_base = await _resolve_pinned_db_credentials(args.llm_provider, args.provider_dsn)
        if not llm_key:
            llm_key, llm_base = _resolve_pinned_env_credentials(args.llm_provider, is_decision=False)
        llm_model = args.llm_model or (
            llm_def.curated_models[0].model_id if llm_def.curated_models else "deepseek-v4.1-flash"
        )
        llm_route = ProviderRoute(llm_def.legacy_route) if llm_def.legacy_route else None
        generative = create_generative_model(
            driver=llm_def.default_driver,
            base_url=llm_base,
            model=llm_model,
            api_key=SensitiveValue(llm_key),
            provider_id=llm_def.provider_id,
            route=llm_route,
            session_id=f"live-{uuid4().hex[:12]}" if llm_def.provider_id == "opencode_go" else None,
            auth_scheme=llm_def.auth_scheme,
            image_loader=load_image,
            structured_output=True,
        )
    if args.decision_provider:
        dec_def = get_provider(args.decision_provider)
        dec_key, dec_base = ("", "")
        if args.provider_dsn:
            dec_key, dec_base = await _resolve_pinned_db_credentials(args.decision_provider, args.provider_dsn)
        if not dec_key:
            dec_key, dec_base = _resolve_pinned_env_credentials(args.decision_provider, is_decision=True)
        dec_model = args.decision_model or (
            dec_def.curated_models[0].model_id if dec_def.curated_models else "gemini-decision-1"
        )
        dec_route = ProviderRoute(dec_def.legacy_route) if dec_def.legacy_route else None
        if args.decision_mode:
            dec_mode = DecisionMode(args.decision_mode)
        elif dec_def.default_driver is WireProtocol.GOOGLE_GEMINI and is_google_native_decision_model(dec_model):
            dec_mode = DecisionMode.NATIVE_SYSTEMONE
        else:
            dec_mode = dec_def.decision_mode or default_decision_mode(dec_def.default_driver)
        decision = create_decision_model(
            driver=dec_def.default_driver,
            base_url=dec_base,
            model=dec_model,
            api_key=SensitiveValue(dec_key),
            provider_id=dec_def.provider_id,
            route=dec_route,
            decision_mode=dec_mode,
            auth_scheme=dec_def.auth_scheme,
        )
    return AgentModels(generative=generative, decision=decision)


def _build_byok_models_provider(*, dsn: str, taint: TaintRegistry, sink: MemorySink | None = None):
    from agentqa.models.wire import ImagePayload
    from agentqa.platform.providers.resolver import ProviderResolver
    from agentqa.platform.providers.service import ProviderService
    from agentqa.platform.runs.composition import resolve_agent_models
    from agentqa.platform.security.credentials import CredentialService, EnvelopeService, MasterKeyring
    from agentqa.platform.storage.database import create_engine

    engine = create_engine(dsn)
    session_key = os.environ.pop("AGENTQA_DEMO_MASTER_KEY", None)
    keyring = MasterKeyring({1: bytes.fromhex(session_key)}, 1) if session_key else MasterKeyring.synthetic()
    envelope = EnvelopeService(keyring)
    credentials = CredentialService(envelope)
    service = ProviderService(engine, credentials=credentials, taint=taint)
    resolver = ProviderResolver(service)

    def load_image(ref: str) -> ImagePayload:
        assert sink is not None
        artifact = sink.get(ref)
        return ImagePayload(media_type=artifact.media_type, data=artifact.data)

    async def provider(spec: Any) -> AgentModels:
        return await resolve_agent_models(
            resolver,
            workspace_id=spec.workspace_id,
            principal_id=spec.principal_id,
            image_loader=load_image if sink is not None else None,
        )

    return engine, provider


def _workspace_root() -> str:
    return os.environ.get("AGENTQA_WORKSPACE_ROOT", os.getcwd())


def main(argv: list[str] | None = None) -> int:
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    args = build_parser().parse_args(argv)
    try:
        asyncio.run(run(args))
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
