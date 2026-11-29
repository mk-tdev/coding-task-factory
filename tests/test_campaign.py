import json
from pathlib import Path

import pytest

from task_factory.campaign import (
    BudgetedProvider, Campaign, CampaignSpec, CampaignBudgetExceeded, load_campaign,
    resolve_manifest, run_campaign, RepairDiagnosis,
)
from task_factory.codex_provider import CodexSettings
from task_factory.fixtures import materialize
from task_factory.serialization import canonical_bytes
from task_factory.storage import RunStore, StoreError, now


def manifest(tmp_path, calls=4):
    repository = tmp_path / "repository"
    snapshot = materialize("records-cli", repository)
    settings = tmp_path / "provider.json"
    settings.write_text('{}')
    spec = {"name": "test-campaign", "provider_settings": "provider.json", "verify_harbor": False,
            "repositories": [{"repository_id": "records-cli", "path": "repository", "tree_sha256": snapshot.tree_sha256}],
            "tasks": [{"name": "records-task", "repository_id": "records-cli", "brief": "authored test"}],
            "limits": {"max_model_calls": calls, "max_repair_cycles_per_task": 1}}
    path = tmp_path / "campaign.json"
    path.write_text(json.dumps(spec))
    return path


def test_manifest_rejects_duplicate_names_and_unknown_repositories(tmp_path):
    path = manifest(tmp_path)
    data = json.loads(path.read_text())
    data["tasks"].append(data["tasks"][0])
    with pytest.raises(ValueError, match="unique"):
        CampaignSpec.model_validate_json(json.dumps(data))
    data["tasks"] = [{"name": "other", "repository_id": "unknown", "brief": "task"}]
    with pytest.raises(ValueError, match="declared repository"):
        CampaignSpec.model_validate_json(json.dumps(data))


def test_pin_mismatch_fails_before_any_provider_call(tmp_path):
    path = manifest(tmp_path)
    data = json.loads(path.read_text())
    data["repositories"][0]["tree_sha256"] = "0" * 64
    path.write_text(json.dumps(data))
    with pytest.raises(StoreError, match="pinned"):
        resolve_manifest(path)


def test_batch_budget_blocks_generation_before_starting_a_partial_candidate(tmp_path):
    path = manifest(tmp_path, calls=3)
    class Provider:
        settings = CodexSettings()
        def complete(self, *args): pytest.fail("budget must block dispatch")
    state = run_campaign(RunStore(tmp_path / "store"), path, tmp_path / "output", provider=Provider())
    assert state["status"] == "budget_exhausted"
    assert not state["calls"]
    assert not state["tasks"]["records-task"]["attempts"]


def test_uncertain_interrupted_generation_is_not_reissued_on_resume(tmp_path, monkeypatch):
    path = manifest(tmp_path)
    attempts = []
    def interrupt(*args, **kwargs):
        attempts.append(True)
        raise KeyboardInterrupt()
    monkeypatch.setattr("task_factory.campaign.construct", interrupt)
    class Provider:
        settings = CodexSettings()
    store = RunStore(tmp_path / "store")
    destination = tmp_path / "output"
    with pytest.raises(KeyboardInterrupt):
        run_campaign(store, path, destination, provider=Provider())
    state = run_campaign(store, path, destination, resume=True, provider=Provider())
    assert len(attempts) == 1
    assert state["tasks"]["records-task"]["status"] == "needs_review"


def test_resume_cannot_launder_a_changed_budget_or_input(tmp_path):
    path = manifest(tmp_path, calls=0)
    class Provider:
        settings = CodexSettings()
    store = RunStore(tmp_path / "store")
    destination = tmp_path / "output"
    run_campaign(store, path, destination, provider=Provider())
    data = json.loads(path.read_text())
    data["limits"]["max_model_calls"] = 100
    path.write_text(json.dumps(data))
    with pytest.raises(StoreError, match="inputs, implementation"):
        run_campaign(store, path, destination, resume=True, provider=Provider())


def test_corrupt_checkpoint_fails_closed(tmp_path):
    path = manifest(tmp_path, calls=0)
    class Provider:
        settings = CodexSettings()
    destination = tmp_path / "output"
    run_campaign(RunStore(tmp_path / "store"), path, destination, provider=Provider())
    envelope = json.loads((destination / "state.json").read_text())
    envelope["state"]["calls"] = [{}]
    (destination / "state.json").write_text(json.dumps(envelope))
    with pytest.raises(StoreError, match="corrupt"):
        load_campaign(destination)


def test_failed_provider_call_keeps_its_durable_shared_reservation(tmp_path):
    path = manifest(tmp_path)
    spec, repos, _, _, hashes = resolve_manifest(path)
    root = tmp_path / "output"
    root.mkdir()
    state = {"status": "running", "active_task": "records-task", "deadline_at": "2099-01-01T00:00:00+00:00",
             "calls": [], "tasks": {"records-task": {"status": "running", "attempts": []}}}
    campaign = Campaign(RunStore(tmp_path / "store"), root, spec, repos, hashes, state)
    class Provider:
        settings = CodexSettings()
        def reserve(self, request): return None
        def complete(self, *args): raise StoreError("provider disconnected")
    wrapped = BudgetedProvider(Provider(), campaign)
    with pytest.raises(StoreError, match="disconnected"):
        wrapped.complete("diagnose", {"context": {}}, RepairDiagnosis, 10)
    assert len(state["calls"]) == 1
    assert state["calls"][0]["status"] == "reserved"
    assert state["calls"][0]["estimated_usd"] is None
    assert campaign.accounting() is None
    envelope = json.loads((root / "state.json").read_text())
    assert len(envelope["state"]["calls"]) == 1


def test_global_usd_and_elapsed_limits_prevent_dispatch(tmp_path):
    path = manifest(tmp_path)
    spec, repos, _, _, hashes = resolve_manifest(path)
    root = tmp_path / "output"
    root.mkdir()
    state = {"status": "running", "active_task": "records-task", "deadline_at": "2099-01-01T00:00:00+00:00",
             "calls": [], "tasks": {"records-task": {"status": "running", "attempts": []}}}
    campaign = Campaign(RunStore(tmp_path / "store"), root, spec, repos, hashes, state)
    class Provider:
        settings = CodexSettings()
        def reserve(self, request): return 100.0
        def complete(self, *args): pytest.fail("USD cap must prevent dispatch")
    with pytest.raises(CampaignBudgetExceeded, match="USD"):
        BudgetedProvider(Provider(), campaign).complete("tests", {}, RepairDiagnosis, 10)
    assert state["calls"] == []
    state["deadline_at"] = "2000-01-01T00:00:00+00:00"
    with pytest.raises(CampaignBudgetExceeded, match="wall-clock"):
        BudgetedProvider(Provider(), campaign).complete("tests", {}, RepairDiagnosis, 10)
    assert state["calls"] == []


def test_reference_diagnostic_text_is_withheld_from_independent_test_repair(tmp_path):
    from task_factory.campaign import test_failure_context as writer_context
    from task_factory.acceptance import TaskReport
    from task_factory.models import CommandSpec, ExecutionResult, TestRecord as Outcome, TestDiagnostic, ValidationReport, GateResult
    store = RunStore(tmp_path / "store")
    evidence = store.put_artifact(b"raw evidence")
    execution = ExecutionResult(command=CommandSpec(argv=["python"]), purpose="requirements",
        environment_identity="image", started_at=now(), elapsed_seconds=0.1, exit_code=1, outcome="failed",
        discovered=1, failed=1, tests=[Outcome(test_id="Case.test_behavior", status="failed",
        diagnostics=[TestDiagnostic(exception_type="AssertionError", message="PRIVATE_REFERENCE_BODY")])],
        logs={"raw": evidence}, failure_reason="PRIVATE_REFERENCE_BODY")
    report = TaskReport(run_id="run-example", fixture="example", image_id="image", development_only=False,
        validation=ValidationReport(task_id="task-example", contract_sha256="0"*64, artifacts_sha256="1"*64,
            decision="rejected", policy="local-v1", scope="repository_task",
            gates={"L4": GateResult(outcome="fail", explanation="reference failed", evidence=[evidence])}),
        executions={"reference-0/requirements": execution}, input_hashes={})
    context = writer_context(report)
    assert "PRIVATE_REFERENCE_BODY" not in json.dumps(context)
    assert context["observations"]["reference-0/requirements"]["tests"][0]["diagnostics"][0]["exception_type"] == "AssertionError"
    assert report.executions["reference-0/requirements"].tests[0].diagnostics[0].message == "PRIVATE_REFERENCE_BODY"
