import json
from pathlib import Path

import pytest

from task_factory.acceptance import FixtureCase, assess
from task_factory.models import CommandSpec, ExecutionResult, TestRecord as CaseRecord, TestDiagnostic as Diagnostic
from task_factory.storage import RunStore, now, updated

CASE = Path(__file__).parent / "fixture_cases/records-cli"


@pytest.fixture
def matrix(tmp_path):
    store = RunStore(tmp_path / "store")
    ref = store.put_artifact(b"evidence")
    case = FixtureCase.model_validate_json((CASE / "case.json").read_bytes())
    mapping = json.loads((CASE / "requirement-test-map.json").read_text())
    regression_ids = ["LegacyBehavior.test_cli_output", "LegacyBehavior.test_category_filter"]
    feature_ids = [test for values in mapping.values() for test in values if test.startswith("Requirements.")]
    results = {}
    def observation(key, failing=None, error=False, build=False):
        ids = [] if build else (regression_ids if key.endswith("/regression") else feature_ids)
        tests = [CaseRecord(test_id=test, status=("error" if error else "failed") if test == failing else "passed",
                            diagnostics=[Diagnostic(exception_type="ModuleNotFoundError" if error else "AssertionError",
                                                        message="wrong")] if test == failing else []) for test in ids]
        failures, errors = sum(test.status == "failed" for test in tests), sum(test.status == "error" for test in tests)
        return ExecutionResult(command=CommandSpec(argv=["python"]), purpose="build" if build else "requirements",
                               environment_identity="image", sandbox_id=key, started_at=now(), elapsed_seconds=0.1,
                               exit_code=1 if failing else 0, outcome="failed" if failing else "passed",
                               discovered=len(tests), passed=len(tests)-failures-errors, failed=failures, errors=errors,
                               tests=tests, logs={"stdout": ref})
    for state in ("baseline-0", "baseline-1", "reference-0", "reference-1", "removal", "alternative"):
        results[state + "/regression"] = observation(state + "/regression")
        results[state + "/requirements"] = observation(state + "/requirements",
            "Requirements.test_status_filter" if state.startswith("baseline") or state == "removal" else None)
    for variant in case.variants:
        key = "variant-" + variant.name
        results[key + "/build"] = observation(key + "/build", build=True)
        results[key + "/requirements"] = observation(key + "/requirements", "Requirements." + variant.expected_failed_test)
    return store, ref, case, mapping, results, observation


def evaluate(contract, matrix, **kwargs):
    store, ref, case, mapping, results, _ = matrix
    options = dict(provenance_ok=True, distinct_changes=True, removal_restores_base=True, repetitions=2)
    options.update(kwargs)
    return assess(contract, case, mapping, results, evidence=ref, store=store,
                  artifacts_sha256=ref.sha256, **options)


def test_complete_policy_is_explicitly_development_only(contract, matrix):
    report = evaluate(contract, matrix)
    assert report.decision == "accepted"
    assert report.policy == "fixture-v1"
    assert report.scope == "development_fixture"
    assert set(report.gates) == {f"F{i}" for i in range(9)}


@pytest.mark.parametrize("exception_type,expected", [
    ("RuntimeError", "fail"), ("ValueError", "fail"),
    ("AttributeError", "fail"), ("Failed", "pass"),
])
def test_pytest_failed_disposition_does_not_make_runtime_errors_useful_gaps(
        contract, matrix, exception_type, expected):
    results = matrix[4]
    execution = results["baseline-0/requirements"]
    records = [updated(test, diagnostics=[Diagnostic(exception_type=exception_type,
                message="unrelated failure, not a declared API gap")]) if test.status == "failed" else test
               for test in execution.tests]
    results["baseline-0/requirements"] = updated(execution, tests=records)
    assert evaluate(contract, matrix).gates["F3"].outcome == expected


def test_variant_target_accepts_the_canonical_test_id(contract, matrix):
    items = list(matrix)
    items[2] = updated(items[2], variants=[updated(item, expected_failed_test="Requirements." + item.expected_failed_test)
                                         for item in items[2].variants])
    assert evaluate(contract, items).decision == "accepted"


def test_mixed_unittest_subtests_preserve_the_observed_assertion_evidence(contract, matrix):
    results = matrix[4]
    key = "variant-" + matrix[2].variants[0].name + "/requirements"
    execution = results[key]
    records = [updated(test, status="error", diagnostics=[
        Diagnostic(exception_type="TypeError", message="another subtest failed"),
        Diagnostic(exception_type="AssertionError", message="intended behavior assertion")])
        if test.status == "failed" else test for test in execution.tests]
    results[key] = updated(execution, tests=records, failed=0, errors=1)
    assert evaluate(contract, matrix).gates["F6"].outcome == "pass"


@pytest.mark.parametrize("local,exception_type,status,expected", [
    (True, "Failed", "failed", "pass"),
    (False, "Failed", "failed", "fail"),
    (True, "Failed", "error", "fail"),
    (True, "RuntimeError", "failed", "fail"),
])
def test_native_pytest_assertion_failures_remain_distinct_from_runtime_errors(
        contract, matrix, local, exception_type, status, expected):
    results = matrix[4]
    key = "variant-" + matrix[2].variants[0].name + "/requirements"
    execution = results[key]
    records = [updated(test, status=status, diagnostics=[Diagnostic(exception_type=exception_type,
                message="DID NOT RAISE expected exception")]) if test.status == "failed" else test
               for test in execution.tests]
    results[key] = updated(execution, tests=records, failed=int(status == "failed"), errors=int(status == "error"))
    assert evaluate(contract, matrix, local=local).gates["L6" if local else "F6"].outcome == expected


def test_variant_target_cannot_match_a_different_class_with_the_same_method(contract, matrix):
    items = list(matrix)
    variants = items[2].variants
    items[2] = updated(items[2], variants=[updated(variants[0], expected_failed_test="WrongClass." + variants[0].expected_failed_test),
                                         *variants[1:]])
    assert evaluate(contract, items).gates["F6"].outcome == "fail"


@pytest.mark.parametrize("failure", ["survivor", "syntax", "wrong-assertion", "missing-dependency", "duplicate-container", "dropped-test"])
def test_bad_task_or_variant_evidence_is_rejected(contract, matrix, failure):
    _, _, case, _, results, observation = matrix
    prefix = "variant-" + case.variants[0].name
    if failure == "survivor":
        results[prefix + "/requirements"] = observation(prefix + "/requirements")
    elif failure == "syntax":
        results[prefix + "/build"] = updated(results[prefix + "/build"], exit_code=1, outcome="failed")
    elif failure == "wrong-assertion":
        results[prefix + "/requirements"] = observation(prefix + "/requirements", "Requirements.test_empty_result_is_json_array")
    elif failure == "missing-dependency":
        results["baseline-0/requirements"] = observation("baseline-0/requirements", "Requirements.test_status_filter", error=True)
    elif failure == "duplicate-container":
        results["reference-0/regression"] = updated(results["reference-0/regression"], sandbox_id=results["baseline-0/regression"].sandbox_id)
    else:
        previous = results["reference-0/regression"]
        results["reference-0/regression"] = updated(previous, tests=previous.tests[1:], discovered=1, passed=1)
    assert evaluate(contract, matrix).decision == "rejected"


@pytest.mark.parametrize("options", [
    {"provenance_ok": False}, {"distinct_changes": False},
    {"removal_restores_base": False}, {"repetitions": 1},
])
def test_required_controls_cannot_be_omitted(contract, matrix, options):
    assert evaluate(contract, matrix, **options).decision == "rejected"


def test_infrastructure_failure_does_not_become_a_useful_failure(contract, matrix):
    results = matrix[4]
    results["reference-0/requirements"] = updated(results["reference-0/requirements"],
        outcome="infrastructure_error", failure_reason="Docker disconnected")
    report = evaluate(contract, matrix)
    assert report.gates["F4"].outcome == "infrastructure_error"
    assert report.decision != "accepted"


def test_late_infrastructure_failure_keeps_the_task_pending(contract, matrix):
    case, results = matrix[2], matrix[4]
    key = "variant-" + case.variants[0].name + "/requirements"
    results[key] = updated(results[key], outcome="infrastructure_error", sandbox_id=None,
                           exit_code=None, failure_reason="elapsed-time budget exhausted")
    report = evaluate(contract, matrix)
    assert report.gates["F8"].outcome == "infrastructure_error"
    assert report.decision == "pending"


def test_candidate_cannot_skip_an_original_passing_check(contract, matrix):
    results = matrix[4]
    for label in ("reference-0/regression", "reference-1/regression"):
        previous = results[label]
        tests = [updated(previous.tests[0], status="skipped"), previous.tests[1]]
        results[label] = updated(previous, tests=tests, passed=1, skipped=1)
    assert evaluate(contract, matrix).gates["F1"].outcome == "fail"
