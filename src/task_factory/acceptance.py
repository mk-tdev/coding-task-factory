"""Execution-based acceptance for authored development fixture tasks."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import tempfile
import time
import tomllib
from typing import Literal
from uuid import uuid4

from pydantic import Field, field_validator

from task_factory.fixtures import tree_digest
from task_factory.models import (
    ArtifactRef, CommandSpec, ContractModel, ExecutionResult, GateResult, Identifier,
    RepositoryConfig, RepositorySnapshot, RequirementId, SandboxSettings, TaskContract,
    Text, ValidationReport, relative_path,
)
from task_factory.patches import apply_text_patch
from task_factory.repository import is_regression_path
from task_factory.reports import normalize
from task_factory.sandbox import Capture, DockerRunner, SandboxExecution, unittest_command, test_command
from task_factory.serialization import atomic_write, canonical_bytes, digest
from task_factory.storage import RunStore, StoreError, now

VERSION = "fixture-acceptance-v1"


class Variant(ContractModel):
    name: Identifier
    patch: str
    requirement: RequirementId
    expected_failed_test: Text

    @field_validator("patch")
    @classmethod
    def safe_patch(cls, value):
        return relative_path(value)


class ExpectedError(ContractModel):
    test_id: Text
    exception_type: Text
    message_contains: Text


class TaskCase(ContractModel):
    fixture: Identifier
    development_only: bool
    variant_base: Literal["reference"]
    removal_base: Literal["reference"]
    alternative_base: Literal["original"]
    variants: list[Variant] = Field(min_length=3)
    expected_baseline_errors: list[ExpectedError] = Field(default_factory=list)

    @field_validator("expected_baseline_errors")
    @classmethod
    def only_api_gaps(cls, values):
        if any(item.exception_type not in ("TypeError", "AttributeError") for item in values):
            raise ValueError("only narrow TypeError/AttributeError API gaps may be declared")
        return values


class FixtureCase(TaskCase):
    development_only: Literal[True]


class TaskReport(ContractModel):
    run_id: Identifier
    fixture: Identifier
    development_only: bool = True
    image_id: Text
    validation: ValidationReport
    executions: dict[str, ExecutionResult]
    input_hashes: dict[str, str]


class FixtureReport(TaskReport):
    development_only: Literal[True] = True


def _acceptable_gap(result: ExecutionResult, case: FixtureCase) -> bool:
    if result.outcome != "failed":
        return False
    for test in result.tests:
        if test.status in ("failed", "error"):
            for diagnostic in test.diagnostics:
                if (diagnostic.exception_type == "AssertionError"
                        or test.status == "failed" and diagnostic.exception_type == "Failed"):
                    continue
                if not any(
                    expected.test_id == test.test_id
                    and expected.exception_type == diagnostic.exception_type
                    and expected.message_contains in diagnostic.message
                    for expected in case.expected_baseline_errors
                ):
                    return False
    return any(test.status in ("failed", "error") for test in result.tests)


def assess(contract: TaskContract, case: FixtureCase, mapping: dict[str, list[str]],
           executions: dict[str, ExecutionResult], *, provenance_ok: bool,
           distinct_changes: bool, removal_restores_base: bool, repetitions: int,
           evidence: ArtifactRef, store: RunStore, artifacts_sha256: str,
           local: bool = False) -> ValidationReport:
    """Pure gate policy except for preserving evidence objects in the blob store."""
    gates = {}

    def gate(name, condition, explanation, keys=()):
        refs = [evidence]
        observed = [executions[key] for key in keys if key in executions]
        refs.extend(store.put_artifact(canonical_bytes(item)) for item in observed)
        if any(item.outcome == "infrastructure_error" for item in observed):
            outcome = "infrastructure_error"
        else:
            outcome = "pass" if condition else "fail"
        gates[("L" + name[1:]) if local else name] = GateResult(outcome=outcome, explanation=explanation, evidence=refs)

    baseline = [f"baseline-{i}" for i in range(repetitions)]
    reference = [f"reference-{i}" for i in range(repetitions)]
    def keys(states, phase):
        return [f"{state}/{phase}" for state in states]
    def passed(key):
        return key in executions and executions[key].outcome == "passed"
    def gap(key):
        return key in executions and _acceptable_gap(executions[key], case)
    inventory = {test.test_id for key in ("reference-0/requirements", "baseline-0/regression")
                 if key in executions for test in executions[key].tests}
    regression_inventory = {test.test_id for test in executions.get("baseline-0/regression", ()).tests} if "baseline-0/regression" in executions else set()
    requirement_inventory = {test.test_id for test in executions.get("reference-0/requirements", ()).tests} if "reference-0/requirements" in executions else set()
    inventory_keys = (keys(baseline + reference + ["alternative", "removal"], "regression")
                      + keys(baseline + reference + ["alternative", "removal"]
                             + ["variant-" + variant.name for variant in case.variants], "requirements"))
    inventories_preserved = all(
        key in executions and {test.test_id for test in executions[key].tests} == (
            regression_inventory if key.endswith("/regression") else requirement_inventory)
        for key in inventory_keys
    )
    baseline_skips = {test.test_id for test in executions["baseline-0/regression"].tests if test.status == "skipped"} if "baseline-0/regression" in executions else set()
    inventories_preserved = inventories_preserved and all(
        {test.test_id for test in executions[key].tests if test.status == "skipped"} == baseline_skips
        for key in keys(baseline + reference + ["alternative", "removal"], "regression") if key in executions)
    ids = {item.id for item in contract.requirements + contract.compatibility_requirements}
    mapped_ids = {test for tests in mapping.values() for test in tests}
    gate("F0", provenance_ok, "Fixture identity, base hash, and frozen source provenance agree")
    gate("F1", set(mapping) == ids and all(mapping.values()) and mapped_ids <= inventory and inventories_preserved,
         "Requirements map to observed tests and every candidate preserves both test inventories", inventory_keys)
    gate("F2", all(passed(key) for key in keys(baseline, "regression")),
         "Original regression checks pass in clean baseline runs", keys(baseline, "regression"))
    new_tests = {test for item in contract.requirements for test in mapping.get(item.id, [])}
    gaps = keys(baseline, "requirements")
    gate("F3", all(gap(key) and any(test.test_id in new_tests and test.status in ("failed", "error")
                                  for test in executions[key].tests) for key in gaps),
         "Baseline misses required behavior; unrelated runtime errors do not count", gaps)
    reference_keys = keys(reference, "regression") + keys(reference, "requirements")
    gate("F4", all(passed(key) for key in reference_keys),
         "Reference passes requirements and trusted regressions", reference_keys)
    removal_keys = ["removal/regression", "removal/requirements"]
    gate("F5", removal_restores_base and passed(removal_keys[0]) and gap(removal_keys[1]),
         "Undo restores the baseline and requirement checks reject it", removal_keys)
    variant_keys = []
    variants_valid = (len({variant.name for variant in case.variants}) == len(case.variants)
                      and len({variant.requirement for variant in case.variants}) >= 3)
    for variant in case.variants:
        build, check = f"variant-{variant.name}/build", f"variant-{variant.name}/requirements"
        variant_keys += [build, check]
        result = executions.get(check)
        targets = set(mapping.get(variant.requirement, []))
        variants_valid = variants_valid and passed(build) and result is not None and result.outcome == "failed" and any(
            test.test_id in targets
            and variant.expected_failed_test in (test.test_id, test.test_id.split("::")[-1].split("[")[0].split(".")[-1])
            and any(diagnostic.exception_type == "AssertionError"
                    or (local and test.status == "failed" and diagnostic.exception_type == "Failed")
                    for diagnostic in test.diagnostics)
            for test in result.tests
        )
    gate("F6", variants_valid, "Every compiled, distinct variant fails its intended behavioral assertion", variant_keys)
    alternative_keys = ["alternative/regression", "alternative/requirements"]
    gate("F7", distinct_changes and all(passed(key) for key in alternative_keys),
         "A different valid implementation passes the same checks", alternative_keys)
    def signature(result):
        return (result.outcome, tuple(sorted((test.test_id, test.status) for test in result.tests)))
    repeatable = repetitions >= 2 and all(
        len({signature(executions[key]) for key in keys(states, phase) if key in executions}) == 1
        and all(key in executions for key in keys(states, phase))
        for states in (baseline, reference) for phase in ("regression", "requirements")
    )
    sandbox_ids = [result.sandbox_id for result in executions.values()]
    repeatable = repeatable and all(sandbox_ids) and len(set(sandbox_ids)) == len(sandbox_ids)
    gate("F8", repeatable, "Repeated outcomes agree and every observation used a fresh container",
         list(executions))
    decision = "rejected" if any(item.outcome == "fail" for item in gates.values()) else (
        "pending" if any(item.outcome != "pass" for item in gates.values()) else "accepted"
    )
    return ValidationReport(
        task_id=contract.task_id, contract_sha256=digest(canonical_bytes(contract)),
        artifacts_sha256=artifacts_sha256, decision=decision, gates=gates,
        policy="local-v1" if local else "fixture-v1", scope="repository_task" if local else "development_fixture",
    )


def _freeze_tree(store, run_id, root, prefix, destination):
    state = store.bind_input(run_id, prefix + "-tree", root, "directory")
    entries = json.loads(store.read_artifact(state.inputs[prefix + "-tree"].artifact))
    names = {prefix + "-tree": state.inputs[prefix + "-tree"].artifact.sha256}
    for index, entry in enumerate(entries):
        name = f"{prefix}-file-{index}"
        state = store.bind_input(run_id, name, root / entry["path"])
        artifact = state.inputs[name].artifact
        if artifact.sha256 != entry["sha256"]:
            raise StoreError("source changed while taking the validation snapshot")
        target = destination / relative_path(entry["path"])
        atomic_write(target, store.read_artifact(artifact))
        target.chmod(0o755 if entry["executable"] else 0o644)
        names[name] = artifact.sha256
    return names


def validate_fixture(store: RunStore, fixture: Path, case_dir: Path, *,
                     settings: SandboxSettings | None = None, run_id: str | None = None,
                     config_path: Path | None = None, repetitions: int = 2,
                     runner: DockerRunner | None = None, general: bool = False,
                     max_elapsed_seconds: float | None = None) -> tuple[TaskReport, Path]:
    if repetitions < 2:
        raise StoreError("fixture acceptance requires at least two repetitions")
    fixture, case_dir = fixture.resolve(), case_dir.resolve()
    if store.root.is_relative_to(fixture) or store.root.is_relative_to(case_dir):
        raise StoreError("the run store must not be inside validation input directories")
    if run_id and config_path:
        raise StoreError("existing runs retain their original factory configuration")
    state = store.resume(run_id) if run_id else store.create(config_path=config_path, mode="fixture")
    run_id = state.run_id
    with store.execution_lock(run_id):
        attempt = store.run_path(run_id) / "attempts" / uuid4().hex
        attempt.mkdir(parents=True)
        with tempfile.TemporaryDirectory(prefix="inputs-", dir=attempt) as temp:
            frozen = Path(temp)
            config = RepositoryConfig.model_validate(tomllib.loads((fixture / "repository.toml").read_text()))
            prefix = config.repository_id
            names = _freeze_tree(store, run_id, fixture, prefix + "-fixture", frozen / "fixture")
            names.update(_freeze_tree(store, run_id, case_dir, prefix + "-case", frozen / "case"))
            # Fingerprint the implementation as well as the task assets.
            for module in ("acceptance.py", "models.py", "patches.py", "reports.py", "sandbox.py",
                           "serialization.py", "storage.py", "fixtures.py", "repository.py", "harness/unittest_driver.py", "harness/pytest_driver.py"):
                name = "implementation-" + module.replace("/", "-").replace(".", "-")
                bound = store.bind_input(run_id, name, Path(__file__).parent / module)
                names[name] = bound.inputs[name].artifact.sha256
            config = RepositoryConfig.model_validate(tomllib.loads((frozen / "fixture/repository.toml").read_text()))
            repo = frozen / "fixture" / relative_path(config.source)
            snapshot = RepositorySnapshot.model_validate_json((frozen / "fixture/snapshot.json").read_bytes())
            case = (TaskCase if general else FixtureCase).model_validate_json((frozen / "case/case.json").read_bytes())
            contract = TaskContract.model_validate_json((frozen / "case/contract.json").read_bytes())
            mapping = json.loads((frozen / "case/requirement-test-map.json").read_text())
            if not isinstance(mapping, dict) or any(not isinstance(value, list) or not value
                    or any(not isinstance(test, str) for test in value) for value in mapping.values()):
                raise StoreError("invalid requirement-to-test mapping")
            argv = config.regression.argv
            if ((not general and not config.development_fixture) or config.language != "python"
                    or config.install or config.build or config.report_format not in ("unittest", "pytest")
                    or (config.report_format == "unittest" and (len(argv) != 7 or argv[:4] != ["python", "-m", "unittest", "discover"]
                        or argv[4] != "-s" or argv[6] != "-v"))
                    or (config.report_format == "pytest" and (argv != ["python", "-m", "pytest", "tests"] or not config.runtime_image))
                    or config.regression.cwd != "."):
                raise StoreError("this adapter supports dependency-free Python/unittest repositories only")
            if config.development_fixture != case.development_only:
                raise StoreError("case and repository development scope disagree")
            local = general and not config.development_fixture
            if config.submission and (contract.task_kind == "bug_fix" or not snapshot.commit or len(snapshot.commit) != 40):
                raise StoreError("submission tasks require a real Git commit and feature/behavior-change scope")
            test_dir = relative_path("tests" if config.report_format == "pytest" else argv[5], allow_root=True)
            if any(not path.endswith(".py") or is_regression_path(path, test_dir)
                   or not (repo / path).is_file() for path in contract.allowed_change_scope):
                raise StoreError("change scope must contain existing Python implementation files outside regression tests")
            settings = settings or (runner.settings if runner else SandboxSettings(timeout_seconds=state.config.timeouts.command_seconds))
            if config.report_format == "pytest":
                settings = settings.model_copy(update={"image": config.runtime_image, "memory_mb": max(512, settings.memory_mb),
                                                       "pids_limit": max(256, settings.pids_limit)})
            if runner is not None and runner.settings != settings:
                raise StoreError("provided runner settings disagree with the recorded sandbox settings")
            runner = runner or DockerRunner(settings)
            image_id = runner.prepare()
            settings_path = attempt / "sandbox.json"
            atomic_write(settings_path, canonical_bytes({"settings": settings.model_dump(mode="json"),
                                                        "image_id": image_id, "repetitions": repetitions}))
            settings_name = prefix + "-sandbox"
            bound = store.bind_input(run_id, settings_name, settings_path)
            names[settings_name] = bound.inputs[settings_name].artifact.sha256
            expected_config = state.config_sha256
            state = store.resume(run_id)
            expected = names
            if state.config_sha256 != expected_config or any(
                state.inputs[name].status != "valid" or state.inputs[name].artifact.sha256 != checksum
                for name, checksum in expected.items()
            ):
                raise StoreError("validation inputs changed during snapshot preparation")
            evidence = store.put_artifact(canonical_bytes({"inputs": expected, "image_id": image_id,
                                                          "config_sha256": state.config_sha256}))
            provenance_ok = (snapshot.repository_id == case.fixture == config.repository_id
                             and snapshot.source_type in (("local_directory", "archive") if local else ("fixture",))
                             and snapshot.tree_sha256 == contract.base_sha256 == tree_digest(repo)
                             and all((repo / item.path).is_file() for item in contract.repository_evidence))
            executions = {}
            deadline = time.monotonic() + min(state.config.budget.max_elapsed_seconds,
                max_elapsed_seconds if max_elapsed_seconds is not None else state.config.budget.max_elapsed_seconds)
            checks = frozen / "checks"
            checks.mkdir()
            shutil.copyfile(frozen / "case/feature_checks.py", checks / "feature_checks.py")
            def observe(label, source, command, purpose, report=False):
                if time.monotonic() >= deadline:
                    raw = SandboxExecution(command, image_id, None, now(), 0.0, Capture(None),
                                           infrastructure_error="validation elapsed-time budget exhausted")
                else:
                    raw = runner.run(source, command, checks=checks if report else None, test_report=report,
                                     timeout=min(settings.timeout_seconds, state.config.timeouts.command_seconds,
                                                 deadline - time.monotonic()))
                executions[label] = normalize(raw, purpose, store, allow_skips=config.report_format == "pytest")
            def suites(label, source):
                observe(label + "/regression", source, test_command(config, discover=test_dir), "regression", True)
                observe(label + "/requirements", source, test_command(config, file="feature_checks.py"), "requirements", True)
            reference = frozen / "reference"
            alternative = frozen / "alternative"
            removal = frozen / "removal"
            for destination in (reference, alternative, removal):
                shutil.copytree(repo, destination)
            apply_text_patch(reference, (frozen / "case/reference.patch").read_bytes(), contract.allowed_change_scope)
            apply_text_patch(alternative, (frozen / "case/alternative.patch").read_bytes(), contract.allowed_change_scope)
            apply_text_patch(removal, (frozen / "case/reference.patch").read_bytes(), contract.allowed_change_scope)
            apply_text_patch(removal, (frozen / "case/removal.patch").read_bytes(), contract.allowed_change_scope)
            for index in range(repetitions):
                suites(f"baseline-{index}", repo)
                suites(f"reference-{index}", reference)
            suites("alternative", alternative)
            suites("removal", removal)
            distinct_changes = tree_digest(reference) != tree_digest(alternative) and tree_digest(reference) != tree_digest(repo)
            variant_hashes = set()
            for variant in case.variants:
                source = frozen / ("variant-" + variant.name)
                shutil.copytree(reference, source)
                apply_text_patch(source, (frozen / "case" / variant.patch).read_bytes(), contract.allowed_change_scope)
                variant_hash = tree_digest(source)
                if variant_hash == tree_digest(reference) or variant_hash in variant_hashes:
                    raise StoreError("variants must be distinct changes to the reference")
                variant_hashes.add(variant_hash)
                syntax = CommandSpec(argv=["python", "-I", "-c",
                    "import ast,pathlib; [ast.parse(p.read_text(),filename=str(p)) for p in pathlib.Path('.').rglob('*.py')]"])
                observe(f"variant-{variant.name}/build", source, syntax, "build")
                observe(f"variant-{variant.name}/requirements", source,
                        test_command(config, file="feature_checks.py"), "variant", True)
            validation = assess(contract, case, mapping, executions, provenance_ok=provenance_ok,
                                distinct_changes=distinct_changes, removal_restores_base=tree_digest(removal) == tree_digest(repo),
                                repetitions=repetitions, evidence=evidence, store=store, artifacts_sha256=evidence.sha256,
                                local=local)
            report = TaskReport(run_id=run_id, fixture=case.fixture, image_id=image_id, development_only=case.development_only,
                                   validation=validation, executions=executions, input_hashes=expected)
            report_path = attempt / "report.json"
            markdown = attempt / "report.md"
            atomic_write(report_path, report.model_dump_json(indent=2).encode() + b"\n")
            atomic_write(markdown, render_markdown(report).encode())
            refs = {"inputs": evidence}
            for index, result in enumerate(executions.values()):
                refs[f"execution-{index}"] = store.put_artifact(canonical_bytes(result))
                refs.update({f"execution-{index}-{key}": artifact for key, artifact in result.logs.items()})
            store.record_execution_stage(run_id, "validate-" + prefix, expected_inputs=expected,
                                         expected_config=state.config_sha256,
                                         outputs={"report": report_path, "summary": markdown},
                                         implementation_version=VERSION, evidence=refs,
                                         provenance="repository_execution" if local else "fixture_execution")
            return report, report_path


def render_markdown(report: TaskReport) -> str:
    rows = ["# Task acceptance evidence", "", f"Repository: `{report.fixture}`. Decision: **{report.validation.decision}**.",
            "", f"Policy: `{report.validation.policy}`. Scope: `{report.validation.scope}`. Organizer and Harbor acceptance are separate checks.",
            "", f"Run: `{report.run_id}`. Image: `{report.image_id}`.", "",
            "| Gate | Outcome | Explanation |", "| --- | --- | --- |"]
    rows.extend(f"| {name} | {gate.outcome} | {gate.explanation} |" for name, gate in report.validation.gates.items())
    rows += ["", "| Observation | Outcome | Tests | Passed | Failures | Errors |", "| --- | --- | --- | --- | --- | --- |"]
    rows.extend(f"| {name} | {result.outcome} | {result.discovered} | {result.passed} | {result.failed} | {result.errors} |"
                for name, result in report.executions.items())
    rows += ["", "Each observation requests a fresh container; its ID and any infrastructure failures are recorded. Raw logs and structured reports are content-addressed in the run store.", ""]
    return "\n".join(rows)
