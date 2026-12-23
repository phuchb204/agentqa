from io import StringIO
from types import SimpleNamespace
from uuid import uuid4

from agentqa.platform.runs import worker_daemon
from agentqa.platform.supervisor.entrypoint import build_parser


def test_supervisor_accepts_leading_dashes_in_control_tokens(monkeypatch):
    def launch(command, **kwargs):
        args = build_parser().parse_args(command[3:])
        assert args.control_token == "-supervisor"
        assert args.fixture_control_token == "--fixture"
        return SimpleNamespace(stdout=StringIO('{"port": 8500}'))

    monkeypatch.setattr(worker_daemon.secrets, "token_urlsafe", lambda size: "-supervisor")
    monkeypatch.setattr(worker_daemon.subprocess, "Popen", launch)
    supervisor = worker_daemon.LocalSupervisor(
        supervisor_dsn="test", workspace_id=uuid4(), principal_id=uuid4(), fixture_control_token="--fixture"
    )
    assert supervisor.port == 8500
