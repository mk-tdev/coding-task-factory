import json
from pathlib import Path
import shutil

import pytest

from task_factory.fixtures import materialize
from task_factory.generation import construct, ReplayProvider, OpenAIProvider, LiveSettings, Implementation, strict_schema
from task_factory.repository import ingest, profile, read_repository, is_regression_path
from task_factory.serialization import canonical_bytes
from task_factory.storage import RunStore, StoreError

CASES = Path(__file__).parent / "fixture_cases"


def test_root_level_test_discovery_and_source_protection(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "library.py").write_text("def public():\n    return 1\n")
    (source / "test_library.py").write_text("import unittest\n")
    destination = tmp_path / "snapshot"
    ingest(source, destination, "root-tests", test_directory=".")
    assert profile(destination)["regression_directory"] == "."
    assert is_regression_path("test_library.py", ".")
    assert is_regression_path("nested/test_library.py", ".")
    assert not is_regression_path("library.py", ".")
    assert is_regression_path("checks/helper.py", "checks")


def test_ingestion_filters_local_files_and_detects_changed_snapshot(tmp_path):
    fixture = tmp_path / "fixture"
    materialize("records-cli", fixture)
    source = fixture / "repo"
    (source / ".env").write_text("PRIVATE=secret")
    (source / "do-not-import.py").write_text("raise RuntimeError('never import repository code on host')\n")
    destination = tmp_path / "snapshot"
    snapshot = ingest(source, destination, "inventory")
    result = profile(destination)
    assert result["base_sha256"] == snapshot.tree_sha256
    assert result["development_fixture"] is False
    assert ".env" not in result["sources"]
    assert "do-not-import.py" in result["sources"]
    assert any(item["name"] == "select_records" for item in result["public_interfaces"])
    (destination / "repo/records.py").write_text("changed\n")
    with pytest.raises(StoreError, match="hash mismatch"):
        profile(destination)


def test_ingestion_rejects_nested_destinations_and_symlinks(tmp_path):
    source = tmp_path / "source"
    (source / "tests").mkdir(parents=True)
    (source / "main.py").write_text("pass\n")
    with pytest.raises(StoreError, match="outside"):
        ingest(source, source / "copy", "example")
    (source / "linked.py").symlink_to(source / "main.py")
    with pytest.raises(StoreError, match="symlink"):
        ingest(source, tmp_path / "snapshot", "example")


@pytest.mark.parametrize("name", ["records-cli", "row-codec"])
def test_replay_construction_records_independent_test_context_and_stales(tmp_path, name):
    fixture = tmp_path / "fixture"
    materialize(name, fixture)
    store = RunStore(tmp_path / "store")
    result = construct(store, fixture, tmp_path / "output", ReplayProvider(CASES / name, fixture), brief="Authored replay")
    ledger = json.loads(Path(result["construction"]).read_text())
    assert ledger["status"] == "constructed"
    assert ledger["model_calls"] == 0
    assert ledger["estimated_usd"] == 0
    assert [item["stage"] for item in ledger["calls"]] == ["contract", "reference", "tests", "controls"]
    request = json.loads((store.root / "blobs" / ledger["calls"][2]["request"]["sha256"]).read_text())
    assert set(request["context"]) == {"repository", "contract"}
    assert "reference" not in request["context"]
    state = store.resume(result["run_id"])
    assert state.stages["construct"].provenance == "construction"
    assert state.stages["construct"].status == "complete"
    (fixture / "repo/new.txt").write_text("changed source")
    assert store.resume(result["run_id"]).stages["construct"].status == "stale"


def test_authored_replay_cannot_be_used_on_an_arbitrary_repository(tmp_path):
    fixture = tmp_path / "fixture"
    materialize("records-cli", fixture)
    ingest(fixture / "repo", tmp_path / "local", "inventory")
    with pytest.raises(StoreError, match="exact development"):
        ReplayProvider(CASES / "records-cli", tmp_path / "local")


def test_live_budget_blocks_request_before_any_provider_call(tmp_path):
    fixture = tmp_path / "fixture"
    materialize("records-cli", fixture)
    config = tmp_path / "budget.toml"
    config.write_text("[budget]\nmax_cost_usd = 0.0\n")
    class Provider:
        mode = "live"
        def reserve(self, request):
            return 1.0
        def complete(self, *args):
            pytest.fail("provider must not be called")
    with pytest.raises(StoreError, match="budget exhausted"):
        construct(RunStore(tmp_path / "store"), fixture, tmp_path / "output", Provider(), brief="brief", config_path=config)
    ledger = json.loads((tmp_path / "output/construction.json").read_text())
    assert ledger["status"] == "failed"
    assert ledger["model_calls"] == 0


def test_failed_live_attempt_retains_cost_reservation(tmp_path):
    fixture = tmp_path / "fixture"
    materialize("records-cli", fixture)
    class Provider:
        mode = "live"
        def reserve(self, request):
            return 1.0
        def complete(self, *args):
            raise StoreError("provider unavailable")
    with pytest.raises(StoreError, match="unavailable"):
        construct(RunStore(tmp_path / "store"), fixture, tmp_path / "output", Provider(), brief="brief")
    ledger = json.loads((tmp_path / "output/construction.json").read_text())
    assert ledger["model_calls"] == 1
    assert ledger["estimated_usd"] == 1.0
    assert ledger["calls"][0]["status"] == "reserved"


def test_openai_transport_uses_strict_schema_and_records_usage(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-only-secret")
    captured = {}
    class Response:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass
        def read(self, limit):
            return canonical_bytes({"status": "completed", "id": "resp_test", "usage": {"input_tokens": 100, "output_tokens": 50},
                "output": [{"type": "message", "content": [{"type": "output_text", "text": '{"files": []}'}]}]})
    def urlopen(request, timeout):
        captured.update(json.loads(request.data))
        return Response()
    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    provider = OpenAIProvider(LiveSettings(model="test-model", input_usd_per_million=1.0, output_usd_per_million=2.0))
    result, receipt = provider.complete("reference", {"instructions": "implementation", "context": {}}, Implementation, 5)
    assert result == {"files": []}
    assert captured["store"] is False
    assert captured["text"]["format"]["strict"] is True
    assert receipt["estimated_usd"] == pytest.approx(0.0002)
    assert "test-only-secret" not in json.dumps(captured)


@pytest.mark.parametrize("response", [
    {"status": "incomplete"},
    {"status": "completed", "output": [{"type": "message", "content": [{"type": "refusal"}]}]},
    {"status": "completed", "output": []},
])
def test_openai_incomplete_refusal_or_missing_output_is_not_construction(monkeypatch, response):
    monkeypatch.setenv("OPENAI_API_KEY", "test-only-secret")
    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def read(self, limit): return canonical_bytes(response)
    monkeypatch.setattr("urllib.request.urlopen", lambda *args, **kwargs: Response())
    provider = OpenAIProvider(LiveSettings(model="test-model", input_usd_per_million=1.0, output_usd_per_million=2.0))
    with pytest.raises(StoreError):
        provider.complete("reference", {"instructions": "implementation", "context": {}}, Implementation, 5)
