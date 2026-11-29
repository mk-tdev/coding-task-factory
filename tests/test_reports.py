import json

import pytest

from task_factory.models import CommandSpec
from task_factory.reports import normalize
from task_factory.sandbox import Capture, SandboxExecution
from task_factory.storage import RunStore, now


def raw_report(report, exit_code=0, **flags):
    return SandboxExecution(CommandSpec(argv=["python", "checks.py"]), "sha256:fixture", "container-id",
                            now(), 0.1, Capture(exit_code, b"arbitrary output", b"", **flags), report)


def payload(tests, discovered=None, error=None):
    return json.dumps({"version": 1, "discovered": len(tests) if discovered is None else discovered,
                       "tests": tests, "discovery_error": error}).encode()


@pytest.mark.parametrize("report,code", [
    (None, 0),
    (b"not-json", 0),
    (payload([]), 0),
    (payload([], error="import failed"), 2),
    (payload([{"test_id": "Case.test_a", "status": "passed"}], discovered=2), 0),
    (payload([{"test_id": "Case.test_a", "status": "passed"}] * 2), 0),
    (payload([{"test_id": "Case.test_a", "status": "skipped"}]), 0),
    (payload([{"test_id": "Case.test_a", "status": "passed"}]), 1),
    (payload([{"test_id": "Case.test_a", "status": "failed"}]), 0),
    (payload([{"test_id": "Case.test_a", "status": "error"}]), 1),
])
def test_invalid_or_missing_test_evidence_never_passes(tmp_path, report, code):
    result = normalize(raw_report(report, code), "requirements", RunStore(tmp_path))
    assert result.outcome == "infrastructure_error"
    assert result.failure_reason


def test_structured_failures_do_not_depend_on_console_text(tmp_path):
    raw = raw_report(payload([{"test_id": "Case.test_a", "status": "failed",
                               "diagnostics": [{"exception_type": "AssertionError", "message": "wrong"}]}]), 1)
    raw.capture.stdout = b"Ran 999 tests\nOK\n"
    result = normalize(raw, "requirements", RunStore(tmp_path))
    assert result.outcome == "failed"
    assert (result.discovered, result.failed) == (1, 1)
    assert result.tests[0].diagnostics[0].exception_type == "AssertionError"


@pytest.mark.parametrize("flag", ["timed_out", "output_limited"])
def test_resource_limit_is_an_infrastructure_outcome(tmp_path, flag):
    result = normalize(raw_report(None, -9, **{flag: True}), "build", RunStore(tmp_path))
    assert result.outcome == "infrastructure_error"


def test_preserves_per_test_runtime_errors(tmp_path):
    report = payload([{"test_id": "Case.test_a", "status": "error", "diagnostics": [
        {"exception_type": "ModuleNotFoundError", "message": "missing dependency"}]}])
    result = normalize(raw_report(report, 1), "requirements", RunStore(tmp_path))
    assert result.outcome == "failed"
    assert result.errors == 1
    assert result.tests[0].diagnostics[0].exception_type == "ModuleNotFoundError"
