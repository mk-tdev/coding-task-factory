"""One bounded, explicit test repair retaining immutable parent artifacts."""

import json
from pathlib import Path

from task_factory.generation import RequirementTests
from task_factory.serialization import digest
from task_factory.models import ArtifactRef
from task_factory.storage import StoreError


class StageRepairProvider:
    mode = "live"
    requires_preflight = True

    def __init__(self, base_provider, store, parent: Path, feedback: str, stage: str = "tests"):
        if stage not in ("tests", "reference", "controls", "retain"):
            raise StoreError("unsupported repair stage")
        self.stage = stage
        self.live_stages = {"reference", "controls"} if stage == "reference" else ({stage} if stage != "retain" else set())
        self.required_calls = len(self.live_stages)
        self.mode = "live" if self.live_stages else "replay"
        self.base_provider = base_provider
        self.settings = base_provider.settings
        self.cost_accounting = getattr(base_provider, "cost_accounting", "configured-token-rates")
        self.parent = parent.resolve()
        ledger = json.loads(self.parent.read_bytes())
        if not isinstance(ledger, dict) or not isinstance(ledger.get("run_id"), str) or not isinstance(ledger.get("calls"), list):
            raise StoreError("repair requires a valid construction ledger")
        state = store.load(ledger["run_id"])
        committed_stage = state.stages.get("construct")
        if (ledger.get("status") != "constructed" or committed_stage is None or committed_stage.provenance != "construction"
                or committed_stage.outputs["construction"].sha256 != digest(self.parent.read_bytes())):
            raise StoreError("repair requires an exact committed construction ledger")
        self.outputs = {}
        for entry in ledger["calls"]:
            if entry["status"] != "validated":
                raise StoreError("repair parent contains an incomplete construction stage")
            ref = ArtifactRef.model_validate(entry["response"])
            self.outputs[entry["stage"]] = json.loads(store.read_artifact(ref))
        if set(self.outputs) != {"contract", "reference", "tests", "controls"}:
            raise StoreError("repair parent must contain all four construction stages")
        self.repair_cycle = ledger.get("repair_cycle", 0) + int(bool(self.live_stages))
        self.context_paths = ledger.get("context_paths")
        self.lineage = {"parent_run_id": ledger["run_id"], "parent_ledger_sha256": digest(self.parent.read_bytes()),
                        "retained_stages": [item for item in ("contract", "reference", "tests", "controls") if item not in self.live_stages],
                        "repair_stage": stage,
                        "feedback": feedback,
                        "prior_model_calls": ledger.get("lineage", {}).get("prior_model_calls", 0) + ledger["model_calls"]}
        self.feedback = feedback
        self.additional_inputs = {"repair-parent": self.parent}

    def is_live_stage(self, stage):
        return stage in self.live_stages

    def reserve_for_stage(self, stage, request):
        return self.base_provider.reserve(request) if stage in self.live_stages else 0.0

    def prepare_request(self, stage, request):
        if stage not in self.live_stages:
            return request
        if stage == "tests":
            return {**request, "context": {**request["context"], "previous_tests": self.outputs["tests"],
                                           "repair_feedback": self.feedback}}
        previous = "previous_reference" if stage == "reference" else "previous_controls"
        return {**request, "context": {**request["context"], previous: self.outputs[stage],
                                       "repair_feedback": self.feedback}}

    def complete(self, stage, request, model, timeout):
        if stage not in self.live_stages:
            return self.outputs[stage], {"provider": "retained-parent-artifact", "model_calls": 0,
                                         "estimated_usd": 0.0, "parent_run_id": self.lineage["parent_run_id"]}
        # Deliberately exclude reference and control artifacts from repair context.
        try:
            output, receipt = self.base_provider.complete(stage, request, model, timeout)
        finally:
            self.last_diagnostics = getattr(self.base_provider, "last_diagnostics", {})
            self.base_provider.last_diagnostics = {}
        if stage == "tests":
            previous = RequirementTests.model_validate_json(json.dumps(self.outputs["tests"]))
            repaired = RequirementTests.model_validate_json(json.dumps(output))
            def mapping(tests):
                return {item.requirement: sorted(item.test_ids) for item in tests.mapping}
            before, after = mapping(previous), mapping(repaired)
            valid = (set(before) == set(after) and len(repaired.mapping) == len(previous.mapping)
                     and len(after) == len(repaired.mapping) and all(after.values()))
            for variant in self.outputs["controls"]["variants"]:
                requirement, target = variant["requirement"], variant["expected_failed_test"]
                def matches(identity):
                    method = identity.split("::")[-1].split("[")[0].split(".")[-1]
                    return target in (identity, method)
                protected = {identity for identity in before.get(requirement, []) if matches(identity)}
                retained = {identity for identity in after.get(requirement, []) if matches(identity)}
                valid = valid and bool(protected) and protected == retained
            if not valid:
                raise StoreError("test repair must preserve requirement mapping and public test IDs for retained controls")
        if stage == "controls" and output.get("expected_baseline_errors", []) != self.outputs["controls"].get("expected_baseline_errors", []):
            raise StoreError("control repair cannot broaden or change expected baseline errors")
        return output, receipt


class TestRepairProvider(StageRepairProvider):
    """Backward-compatible explicit test-only repair."""
