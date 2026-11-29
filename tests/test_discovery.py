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
