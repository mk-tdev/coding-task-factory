import json
from pathlib import Path

import pytest

from task_factory.codex_provider import CodexProvider, CodexSettings
from task_factory.fixtures import materialize
from task_factory.generation import Implementation, ReplayProvider, construct
from task_factory.sandbox import Capture
from task_factory.storage import RunStore, StoreError


def test_codex_is_context_only_with_schema_and_usage(monkeypatch):
    calls = []
    monkeypatch.setattr("task_factory.codex_provider.shutil.which", lambda _: "/test/codex")
    def capture(command, **kwargs):
        calls.append((command, kwargs))
        if command[-1] == "--version":
            return Capture(0, b"codex-cli test-version\n")
        target = Path(command[command.index("--output-last-message") + 1])
        target.write_text('{"files": []}')
        return Capture(0, json.dumps({"type": "turn.completed", "usage": {"input_tokens": 10, "output_tokens": 4}}).encode())
    monkeypatch.setattr("task_factory.codex_provider.capture", capture)
    provider = CodexProvider(CodexSettings())
    output, receipt = provider.complete("reference", {"instructions": "implement", "context": {}}, Implementation, 20)
    assert output == {"files": []}
    assert receipt["usage"]["input_tokens"] == 10
    assert receipt["estimated_usd"] is None
    command, options = calls[-1]
    assert command[command.index("--sandbox") + 1] == "read-only"
    assert "--ignore-user-config" in command
    assert "--ephemeral" in command
    assert 'web_search="disabled"' in command
    for feature in ("shell_tool", "apps", "plugins", "multi_agent"):
        assert any(command[index:index+2] == ["--disable", feature] for index in range(len(command)-1))
    assert options["stdin"].startswith(b"implement")


def test_codex_tool_activity_cannot_be_accepted_as_independent_construction(monkeypatch):
    monkeypatch.setattr("task_factory.codex_provider.shutil.which", lambda _: "/test/codex")
    def capture(command, **kwargs):
        if command[-1] == "--version":
            return Capture(0, b"codex-cli test-version\n")
        return Capture(0, b'{"type":"item.started","item":{"type":"command_execution"}}\n')
    monkeypatch.setattr("task_factory.codex_provider.capture", capture)
    with pytest.raises(StoreError, match="tool operation"):
        CodexProvider(CodexSettings()).complete("reference", {"instructions": "implement", "context": {}}, Implementation, 20)


@pytest.mark.parametrize("scenario", ["recovered", "incomplete", "fatal", "late", "nonzero", "failed-turn"])
def test_codex_reconnect_notice_requires_a_clean_final_completion(monkeypatch, scenario):
    monkeypatch.setattr("task_factory.codex_provider.shutil.which", lambda _: "/test/codex")
    def capture(command, **kwargs):
        if command[-1] == "--version":
            return Capture(0, b"codex-cli test-version\n")
        target = Path(command[command.index("--output-last-message") + 1])
        target.write_text('{"files": []}')
        notice = {"type": "error", "message": "Reconnecting... 2/5 (stream disconnected before completion)"}
        completed = {"type": "turn.completed", "usage": {"input_tokens": 10, "output_tokens": 4}}
        events = [notice, completed]
        if scenario == "incomplete": events = [notice]
        if scenario == "fatal": events[0] = {"type": "error", "message": "Request was rejected"}
        if scenario == "late": events.reverse()
        if scenario == "failed-turn": events.insert(1, {"type": "turn.failed", "error": {"message": "failed"}})
        return Capture(1 if scenario == "nonzero" else 0,
                       b"\n".join(json.dumps(event).encode() for event in events))
    monkeypatch.setattr("task_factory.codex_provider.capture", capture)
    provider = CodexProvider(CodexSettings())
    if scenario == "recovered":
        output, receipt = provider.complete("reference", {"instructions": "implement", "context": {}}, Implementation, 20)
        assert output == {"files": []}
        assert receipt["recovered_error_events"] == 1
        assert receipt["usage"]["input_tokens"] == 10
    else:
        with pytest.raises(StoreError):
            provider.complete("reference", {"instructions": "implement", "context": {}}, Implementation, 20)


def test_unpriced_subscription_calls_are_never_reported_as_free(tmp_path):
    fixture = tmp_path / "fixture"
    materialize("records-cli", fixture)
    replay = ReplayProvider(Path(__file__).parent / "fixture_cases/records-cli", fixture)
    class SubscriptionProvider:
        mode = "live"
        cost_accounting = "subscription-unpriced"
        settings = CodexSettings()
        def reserve(self, request):
            return None
        def complete(self, *args):
            result, receipt = replay.complete(*args)
            return result, {**receipt, "estimated_usd": None, "model_calls": 1}
    result = construct(RunStore(tmp_path / "store"), fixture, tmp_path / "output", SubscriptionProvider(), brief="test")
    ledger = json.loads(Path(result["construction"]).read_text())
    assert ledger["model_calls"] == 4
    assert ledger["estimated_usd"] is None
    assert ledger["usd_budget_enforced"] is False
    assert all(call["estimated_usd"] is None for call in ledger["calls"])
