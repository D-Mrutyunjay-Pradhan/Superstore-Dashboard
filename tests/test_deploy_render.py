import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import deploy_render


@pytest.fixture
def deploy_env(monkeypatch):
    for key, value in {
        "RENDER_API_KEY": "mock-key",
        "RENDER_SERVICE_ID": "srv-test",
        "GITHUB_SHA": "a" * 40,
        "RENDER_APP_URL": "https://example.onrender.com",
        "TARGET_ENV": "dev",
    }.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(deploy_render.time, "sleep", lambda _: None)


def test_deploy_uses_exact_commit_and_checks_status(deploy_env, monkeypatch):
    api = MagicMock(side_effect=[
        {"id": "dep-test"},
        {"status": "build_in_progress"},
        {"status": "live", "commit": {"id": "a" * 40}},
    ])
    monkeypatch.setattr(deploy_render, "api_request", api)
    response = MagicMock()
    response.__enter__.return_value.read.return_value = b'{"status":"ok","database":"reachable","environment":"dev"}'
    monkeypatch.setattr(deploy_render, "urlopen", MagicMock(return_value=response))
    deploy_render.deploy()
    api.assert_any_call("mock-key", "/services/srv-test/deploys", {"commitId": "a" * 40})


def test_deploy_failed_status_stops_pipeline(deploy_env, monkeypatch):
    api = MagicMock(side_effect=[{"id": "dep-test"}, {"status": "build_failed"}])
    monkeypatch.setattr(deploy_render, "api_request", api)
    with pytest.raises(RuntimeError, match="build_failed"):
        deploy_render.deploy()


def test_wrong_commit_is_rejected(deploy_env, monkeypatch):
    api = MagicMock(side_effect=[{"id": "dep-test"}, {"status": "live", "commit": {"id": "b" * 40}}])
    monkeypatch.setattr(deploy_render, "api_request", api)
    with pytest.raises(RuntimeError, match="does not match"):
        deploy_render.deploy()


def test_missing_key_is_rejected(deploy_env, monkeypatch):
    monkeypatch.delenv("RENDER_API_KEY")
    with pytest.raises(RuntimeError, match="Missing RENDER_API_KEY"):
        deploy_render.deploy()
