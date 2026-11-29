"""Normalize structured execution evidence, never human-readable log heuristics."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from task_factory.models import ExecutionResult, TestRecord
from task_factory.sandbox import SandboxExecution
from task_factory.serialization import canonical_bytes
from task_factory.storage import RunStore


class UnittestReport(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    version: Literal[1]
    discovered: int = Field(ge=0)
    tests: list[TestRecord]
    discovery_error: str | None


def normalize(raw: SandboxExecution, purpose: str, store: RunStore, *, allow_skips: bool = False) -> ExecutionResult:
    logs = {
        "stdout": store.put_artifact(raw.capture.stdout),
        "stderr": store.put_artifact(raw.capture.stderr),
        "sandbox": store.put_artifact(canonical_bytes({
            "image_id": raw.image_id, "container_id": raw.sandbox_id,
            "isolation": raw.isolation, "infrastructure_error": raw.infrastructure_error,
        })),
    }
    tests = []
    discovered = 0
    issue = raw.infrastructure_error
    if raw.capture.timed_out:
        issue = "command timed out; the container was scheduled for cleanup"
    elif raw.capture.output_limited:
        issue = "command exceeded its output limit"
    elif raw.capture.exit_code in (None, 125, 126, 127, 137):
        issue = issue or "container command could not execute reliably"
    if purpose != "build":
        if raw.report is None:
            issue = issue or "structured test report is missing"
        else:
            logs["test_report"] = store.put_artifact(raw.report)
            try:
                parsed = UnittestReport.model_validate_json(raw.report)
                tests, discovered = parsed.tests, parsed.discovered
                if parsed.discovery_error:
                    issue = "test discovery failed"
                elif discovered == 0:
                    issue = "no tests were discovered"
                elif len(tests) != discovered or len({test.test_id for test in tests}) != len(tests):
                    issue = "test inventory is incomplete or contains duplicate identifiers"
                elif any(test.status == "skipped" for test in tests) and not (allow_skips and purpose == "regression"):
                    issue = "skipped or expected-failure tests cannot establish fixture acceptance"
                else:
                    expected_code = 0 if all(test.status in (("passed", "skipped") if allow_skips and purpose == "regression" else ("passed",)) for test in tests) else 1
                    if raw.capture.exit_code != expected_code:
                        issue = "process exit status disagrees with structured test results"
            except ValidationError:
                issue = "structured test report is malformed"
                tests, discovered = [], 0
    counts = {status: sum(test.status == status for test in tests)
              for status in ("passed", "failed", "error", "skipped")}
    # Preserve invalid reports as raw artifacts, but don't pass impossible counts
    # into the normalized result contract.
    if len(tests) != discovered or len({test.test_id for test in tests}) != len(tests):
        tests, discovered = [], 0
        counts = dict.fromkeys(counts, 0)
    outcome = "infrastructure_error" if issue else (
        "passed" if raw.capture.exit_code == 0 else "failed"
    )
    result = ExecutionResult(
        command=raw.command, purpose=purpose, environment_identity=raw.image_id,
        started_at=raw.started_at, elapsed_seconds=raw.elapsed_seconds,
        exit_code=raw.capture.exit_code, timed_out=raw.capture.timed_out,
        outcome=outcome, discovered=discovered,
        passed=counts["passed"], failed=counts["failed"], errors=counts["error"], skipped=counts["skipped"],
        logs=logs, tests=tests, sandbox_id=raw.sandbox_id,
        failure_reason=issue or ("test or build checks failed" if outcome == "failed" else None),
        output_limited=raw.capture.output_limited,
    )
    return result
