import json
from pathlib import Path

import pytest

from task_factory.codex_provider import CodexSettings
from task_factory.fixtures import materialize
from task_factory.generation import RequirementTests, ReplayProvider, construct
from task_factory.repair import TestRepairProvider as RepairProvider, StageRepairProvider
from task_factory.storage import RunStore, StoreError


@pytest.fixture
def parent(tmp_path):
    repository = tmp_path / "repository"
    materialize("records-cli", repository)
    store = RunStore(tmp_path / "store")
    result = construct(store, repository, tmp_path / "output",
        ReplayProvider(Path(__file__).parent / "fixture_cases/records-cli", repository), brief="recorded parent")
    return store, repository, Path(result["construction"])


def test_test_repair_retains_implementations_and_excludes_them_from_writer_context(parent):
    store, _, path = parent
    captured = {}
    class Provider:
        settings = CodexSettings()
        cost_accounting = "subscription-unpriced"
        def complete(self, stage, request, model, timeout):
            captured.update(request)
            tests = request["context"]["previous_tests"]
            return {**tests, "source": tests["source"] + "\n# Revised environment setup\n"}, {"estimated_usd": None}
    provider = RepairProvider(Provider(), store, path, "fix environment setup")
    request = provider.prepare_request("tests", {"context": {"repository": {}, "contract": {}}})
    assert set(request["context"]) == {"repository", "contract", "previous_tests", "repair_feedback"}
    output, _ = provider.complete("tests", request, RequirementTests, 10)
    assert "Revised environment" in output["source"]
    assert captured == request
    retained, receipt = provider.complete("reference", {}, None, 10)
    assert retained == provider.outputs["reference"]
    assert receipt["model_calls"] == 0
    assert provider.is_live_stage("tests") and not provider.is_live_stage("controls")


def test_repair_cannot_change_the_test_ids_used_by_retained_controls(parent):
    store, _, path = parent
    class Provider:
        settings = CodexSettings()
        def complete(self, stage, request, model, timeout):
            tests = json.loads(json.dumps(request["context"]["previous_tests"]))
            tests["mapping"][0]["test_ids"] = ["Other.test_wrong"]
            return tests, {}
    provider = RepairProvider(Provider(), store, path, "feedback")
    request = provider.prepare_request("tests", {"context": {}})
    with pytest.raises(StoreError, match="preserve requirement mapping"):
        provider.complete("tests", request, RequirementTests, 10)


def test_repair_can_correct_compatibility_mapping_while_preserving_control_targets(parent):
    store, _, path = parent
    class Provider:
        settings = CodexSettings()
        def complete(self, stage, request, model, timeout):
            tests = json.loads(json.dumps(request["context"]["previous_tests"]))
            compatibility = next(item for item in tests["mapping"] if item["requirement"] == "C1")
            compatibility["test_ids"].remove("LegacyBehavior.test_cli_output")
            return tests, {}
    provider = RepairProvider(Provider(), store, path, "remove a nonexistent regression reference")
    request = provider.prepare_request("tests", {"context": {}})
    output, _ = provider.complete("tests", request, RequirementTests, 10)
    assert next(item for item in output["mapping"] if item["requirement"] == "C1")["test_ids"] == [
        "Requirements.test_default_preserves_all_records"]


@pytest.mark.parametrize("change", ["missing-requirement", "moved-control-target"])
def test_mapping_corrections_cannot_remove_requirements_or_reassign_controls(parent, change):
    store, _, path = parent
    class Provider:
        settings = CodexSettings()
        def complete(self, stage, request, model, timeout):
            tests = json.loads(json.dumps(request["context"]["previous_tests"]))
            if change == "missing-requirement":
                tests["mapping"].pop()
            else:
                tests["mapping"][0]["test_ids"], tests["mapping"][1]["test_ids"] = (
                    tests["mapping"][1]["test_ids"], tests["mapping"][0]["test_ids"])
            return tests, {}
    provider = RepairProvider(Provider(), store, path, "feedback")
    with pytest.raises(StoreError, match="preserve requirement mapping"):
        provider.complete("tests", provider.prepare_request("tests", {"context": {}}), RequirementTests, 10)


def test_repair_rejects_an_edited_parent_ledger(parent):
    store, _, path = parent
    data = json.loads(path.read_text())
    data["brief"] = "tampered"
    path.write_text(json.dumps(data))
    class Provider:
        settings = CodexSettings()
    with pytest.raises(StoreError, match="exact committed"):
        RepairProvider(Provider(), store, path, "feedback")


def test_zero_repair_budget_blocks_repair_before_any_model_request(parent, tmp_path):
    store, repository, path = parent
    class Provider:
        settings = CodexSettings()
        def complete(self, *args):
            pytest.fail("zero repair budget must block provider calls")
    provider = RepairProvider(Provider(), store, path, "feedback")
    config = tmp_path / "budget.toml"
    config.write_text("[budget]\nmax_repair_cycles = 0\nmax_model_calls = 1\n")
    with pytest.raises(StoreError, match="repair-cycle budget"):
        construct(store, repository, tmp_path / "repair", provider, brief="repair", config_path=config)


def test_reference_repair_retains_tests_and_regenerates_relative_controls(parent):
    store, _, path = parent
    class Provider:
        settings = CodexSettings()
    repair = StageRepairProvider(Provider(), store, path, "fix reference", "reference")
    assert repair.required_calls == 2
    assert json.loads(json.dumps(repair.lineage))["repair_stage"] == "reference"
    assert repair.is_live_stage("reference") and repair.is_live_stage("controls")
    assert not repair.is_live_stage("tests") and not repair.is_live_stage("contract")
    retained, receipt = repair.complete("tests", {}, None, 1)
    assert retained == repair.outputs["tests"]
    assert receipt["model_calls"] == 0
    request = repair.prepare_request("controls", {"context": {"reference": "new-reference", "tests": retained}})
    assert request["context"]["reference"] == "new-reference"
    assert "previous_controls" in request["context"]


def test_controls_cannot_hide_baseline_runtime_errors_by_widening_allowlist(parent):
    store, _, path = parent
    class Provider:
        settings = CodexSettings()
        def complete(self, *args):
            return {"expected_baseline_errors": [{"exception_type": "TypeError"}]}, {}
    repair = StageRepairProvider(Provider(), store, path, "fix control", "controls")
    with pytest.raises(StoreError, match="baseline errors"):
        repair.complete("controls", {}, None, 1)
