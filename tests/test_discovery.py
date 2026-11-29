import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from task_factory.discovery import ProposalBatch, propose_campaign
from task_factory.storage import RunStore, StoreError


def test_proposal_batch_requires_five_distinct_families():
    tasks = [{"name": f"task-{n}", "family": f"family-{n}", "public_api": f"click.Feature{n}",
              "brief": "Add a new public behavior", "rationale": "Distinct useful behavior", "context_paths": ["src/click/types.py"]}
             for n in range(5)]
    assert len(ProposalBatch.model_validate_json(json.dumps({"tasks": tasks})).tasks) == 5
    tasks[-1]["family"] = tasks[0]["family"]
    with pytest.raises(ValueError, match="distinct"):
        ProposalBatch.model_validate_json(json.dumps({"tasks": tasks}))


def test_unknown_discovery_call_is_recorded_and_not_reissued(tmp_path, monkeypatch):
    repository = tmp_path / "repository"
    repository.mkdir()
    settings = tmp_path / "settings.json"
    settings.write_text('{}')
    monkeypatch.setattr("task_factory.discovery.read_repository", lambda _: (
        SimpleNamespace(submission=True, report_format="pytest"),
        SimpleNamespace(commit="1"*40, tree_sha256="2"*64), repository))
    monkeypatch.setattr("task_factory.discovery.profile", lambda *args: {"files": [], "sources": {}})
    calls = []
    class Provider:
        def complete(self, *args):
            calls.append(True)
            raise StoreError("connection failed after dispatch")
    store = RunStore(tmp_path / "store")
    output = tmp_path / "output"
    with pytest.raises(StoreError, match="connection failed"):
        propose_campaign(store, repository, settings, output, provider=Provider())
    ledger = json.loads((output / "discovery.json").read_text())
    assert ledger["status"] == "needs_review" and ledger["model_calls"] == 1
    with pytest.raises(StoreError, match="new directory"):
        propose_campaign(store, repository, settings, output, provider=Provider())
    assert len(calls) == 1


def _extension_setup(tmp_path, monkeypatch, sources):
    repository = tmp_path / "repository"
    repository.mkdir()
    settings = tmp_path / "settings.json"
    settings.write_text('{}')
    monkeypatch.setattr("task_factory.discovery.read_repository", lambda _: (
        SimpleNamespace(submission=True, report_format="pytest", repository_id="click"),
        SimpleNamespace(commit="1"*40, tree_sha256="2"*64), repository))
    requested = {}
    def fake_profile(_repository, paths):
        requested["paths"] = paths
        return {"files": [{"path": p} for p in sources], "sources": {p: "" for p in sources}}
    monkeypatch.setattr("task_factory.discovery.profile", fake_profile)
    avoid = tmp_path / "existing.json"
    avoid.write_text(json.dumps({"tasks": [{"name": "old-task", "family": "old-family",
        "public_api": "click.Old", "brief": "Existing", "rationale": "x", "context_paths": ["src/click/types.py"]}]}))
    return repository, settings, avoid, requested


def _batch(modules, family0="new-family-0"):
    return {"tasks": [{"name": f"new-task-{n}", "family": family0 if n == 0 else f"new-family-{n}",
                       "public_api": f"click.New{n}", "brief": "Add a new public behavior",
                       "rationale": "Distinct", "context_paths": [modules[n % len(modules)]]} for n in range(5)]}


def test_extension_proposals_keep_first_n_and_send_existing_tasks(tmp_path, monkeypatch):
    modules = ["src/click/formatting.py", "src/click/shell_completion.py"]
    repository, settings, avoid, requested = _extension_setup(tmp_path, monkeypatch, modules)
    seen = {}
    class Provider:
        def complete(self, stage, request, schema, timeout):
            seen.update(request)
            return _batch(modules), {"call": 1}
    store = RunStore(tmp_path / "store")
    ledger = propose_campaign(store, repository, settings, tmp_path / "out", provider=Provider(), avoid=avoid, take=2)
    assert ledger["status"] == "proposed" and ledger["take"] == 2
    assert "src/click/formatting.py" in requested["paths"]
    assert seen["context"]["existing_tasks"][0]["public_api"] == "click.Old"
    assert "EXTEND an existing accepted task collection" in seen["instructions"]
    campaign = json.loads((tmp_path / "out/campaign.json").read_text())
    assert [t["name"] for t in campaign["tasks"]] == ["new-task-0", "new-task-1"]


def test_extension_proposals_drop_and_record_repeated_families(tmp_path, monkeypatch):
    modules = ["src/click/formatting.py", "src/click/shell_completion.py"]
    repository, settings, avoid, _ = _extension_setup(tmp_path, monkeypatch, modules)
    class Provider:
        def complete(self, *args):
            return _batch(modules, family0="old-family"), {"call": 1}
    ledger = propose_campaign(RunStore(tmp_path / "store"), repository, settings, tmp_path / "out",
                              provider=Provider(), avoid=avoid, take=2)
    assert ledger["rejected_proposals"][0]["name"] == "new-task-0"
    assert "repeat an existing" in ledger["rejected_proposals"][0]["reason"]
    campaign = json.loads((tmp_path / "out/campaign.json").read_text())
    assert [t["name"] for t in campaign["tasks"]] == ["new-task-1", "new-task-2"]


def test_extension_fails_when_too_few_valid_proposals_remain(tmp_path, monkeypatch):
    modules = ["src/click/formatting.py", "src/click/shell_completion.py"]
    repository, settings, avoid, _ = _extension_setup(tmp_path, monkeypatch, modules)
    class Provider:
        def complete(self, *args):
            batch = _batch(modules)
            for item in batch["tasks"][1:]:
                item["context_paths"] = ["src/click/missing.py"]
            return batch, {"call": 1}
    with pytest.raises(StoreError, match="only 1 valid extension proposals remain"):
        propose_campaign(RunStore(tmp_path / "store"), repository, settings, tmp_path / "out",
                         provider=Provider(), avoid=avoid, take=2)


def test_take_must_be_between_one_and_five(tmp_path):
    with pytest.raises(StoreError, match="between one and five"):
        propose_campaign(RunStore(tmp_path / "store"), tmp_path, tmp_path / "s.json", tmp_path / "out", take=0)
