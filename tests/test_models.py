from datetime import datetime, timezone
import json

import pytest
from pydantic import ValidationError

from task_factory.models import (
    ExecutionResult, FactoryConfig,
    TaskContract, ValidationReport,
)


@pytest.mark.parametrize("mutation", [
    {"revision": "1"},
    {"revision": True},
    {"revision": 0},
    {"requirements": []},
    {"repository_evidence": []},
    {"task_kind": "feature-ish"},
    {"surprise_field": "ignored?"},
    {"allowed_change_scope": ["../outside.py"]},
    {"allowed_change_scope": ["source\x00.py"]},
])
def test_malformed_contract_is_rejected(contract, mutation):
    data = contract.model_dump(mode="json")
    data.update(mutation)
    with pytest.raises(ValidationError):
        TaskContract.model_validate_json(json.dumps(data))


def test_duplicate_requirement_and_wrong_namespace_are_rejected(contract):
    data = contract.model_dump(mode="json")
    data["requirements"].append(data["requirements"][0])
    with pytest.raises(ValidationError, match="unique"):
        TaskContract.model_validate_json(json.dumps(data))
    data = contract.model_dump(mode="json")
    data["requirements"][0]["id"] = "C4"
    with pytest.raises(ValidationError, match="R identifiers"):
        TaskContract.model_validate_json(json.dumps(data))


def test_wire_roundtrip_and_frozen_fields(contract):
    assert TaskContract.model_validate_json(contract.model_dump_json()) == contract
    with pytest.raises(ValidationError):
        contract.revision = 2


def test_rejects_non_finite_budget():
    with pytest.raises(ValidationError):
        FactoryConfig.model_validate({"budget": {"max_cost_usd": float("inf")}})


def test_acceptance_is_not_an_unsubstantiated_boolean():
    with pytest.raises(ValidationError, match="V0-V9"):
        ValidationReport.model_validate({
            "task_id": "example", "contract_sha256": "a" * 64,
            "artifacts_sha256": "b" * 64, "decision": "accepted",
            "gates": {"V0": {"outcome": "pass", "explanation": "looks fine"}},
        })


@pytest.mark.parametrize("changes", [
    {"discovered": 0, "passed": 0},
    {"exit_code": 1},
    {"timed_out": True},
    {"passed": 2, "discovered": 1},
    {"passed": 0, "errors": 1},
])
def test_passing_test_results_need_nonempty_consistent_execution(changes):
    data = {
        "command": {"argv": ["python", "-m", "unittest"]},
        "purpose": "requirements", "environment_identity": "fixture-only",
        "started_at": datetime.now(timezone.utc), "elapsed_seconds": 1.0,
        "exit_code": 0, "outcome": "passed", "discovered": 1, "passed": 1,
        "logs": {"stdout": {"sha256": "a" * 64, "size_bytes": 0}},
    }
    data.update(changes)
    with pytest.raises(ValidationError):
        ExecutionResult.model_validate(data)


def test_build_success_does_not_require_tests():
    result = ExecutionResult.model_validate({
        "command": {"argv": ["make"]}, "purpose": "build",
        "environment_identity": "fixture-only", "started_at": datetime.now(timezone.utc),
        "elapsed_seconds": 1.0, "exit_code": 0, "outcome": "passed",
        "logs": {"stdout": {"sha256": "a" * 64, "size_bytes": 0}},
    })
    assert result.discovered == 0
