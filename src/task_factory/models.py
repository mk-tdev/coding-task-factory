"""Strict, versioned boundaries between factory stages.

These are internal contracts, independent of Harbor's eventual task schema.
JSON is the wire format; validate_json deliberately permits JSON dates but does
not coerce strings into numbers or accept unknown fields.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

Identifier = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9]*(?:[-_][a-z0-9]+)*$")]
Digest = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
RequirementId = Annotated[str, StringConstraints(pattern=r"^[RC][1-9][0-9]*$")]
TaskKind = Literal["new_feature", "behavior_change", "bug_fix"]
InputKind = Literal["task_contract", "repository_config", "repository_snapshot", "file", "directory"]


def relative_path(value: str, *, allow_root: bool = False) -> str:
    """Keep repository paths portable and prevent accidental parent traversal."""
    if allow_root and value == ".":
        return value
    parts = value.split("/")
    if (
        not value
        or value.startswith("/")
        or "\\" in value
        or ":" in value
        or any(ord(character) < 32 or ord(character) == 127 for character in value)
        or any(part in ("", ".", "..") for part in parts)
    ):
        raise ValueError("expected a relative POSIX path without traversal")
    return value


class ContractModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, frozen=True, validate_default=True, allow_inf_nan=False
    )
    schema_version: Literal["1"] = "1"


class Budget(ContractModel):
    max_candidates: int = Field(default=8, ge=1)
    max_repair_cycles: int = Field(default=2, ge=0)
    max_model_calls: int = Field(default=100, ge=0)
    max_cost_usd: float = Field(default=25.0, ge=0)
    max_elapsed_seconds: float = Field(default=3600.0, gt=0)


class Timeouts(ContractModel):
    command_seconds: float = Field(default=120.0, gt=0)
    build_seconds: float = Field(default=1200.0, gt=0)


class FactoryConfig(ContractModel):
    budget: Budget = Field(default_factory=Budget)
    timeouts: Timeouts = Field(default_factory=Timeouts)


class CommandSpec(ContractModel):
    argv: list[str] = Field(min_length=1)
    cwd: str = "."

    @field_validator("argv")
    @classmethod
    def check_argv(cls, value: list[str]) -> list[str]:
        if not value[0] or any("\x00" in argument for argument in value):
            raise ValueError("commands need a nonempty executable and no NUL bytes")
        return value

    @field_validator("cwd")
    @classmethod
    def check_cwd(cls, value: str) -> str:
        return relative_path(value, allow_root=True)


class RepositoryConfig(ContractModel):
    repository_id: Identifier
    source: Text
    language: Text
    source_roots: list[str] = Field(min_length=1)
    regression: CommandSpec
    install: list[CommandSpec] = Field(default_factory=list)
    build: list[CommandSpec] = Field(default_factory=list)
    report_format: Literal["unittest", "junit", "pytest"] = "unittest"
    runtime_image: Text | None = None
    environment_dockerfile: Text | None = None
    license_id: Text | None = None
    submission: bool = False
    development_fixture: bool = False

    @field_validator("source_roots")
    @classmethod
    def check_roots(cls, values: list[str]) -> list[str]:
        for value in values:
            relative_path(value, allow_root=True)
        return values


class RepositorySnapshot(ContractModel):
    repository_id: Identifier
    origin: Text
    source_type: Literal["local_directory", "archive", "fixture"]
    tree_sha256: Digest
    acquired_at: AwareDatetime
    commit: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{40}(?:[0-9a-f]{24})?$")] | None = None
    archive_sha256: Digest | None = None
    exclusions: list[str] = Field(default_factory=list)


class SourceEvidence(ContractModel):
    path: str
    interface: Text
    reason: Text

    @field_validator("path")
    @classmethod
    def check_path(cls, value: str) -> str:
        return relative_path(value)


class Requirement(ContractModel):
    id: RequirementId
    behavior: Text


class Example(ContractModel):
    input: Text
    expected: Text


class TaskContract(ContractModel):
    task_id: Identifier
    revision: int = Field(ge=1)
    base_sha256: Digest
    task_kind: TaskKind
    family: Identifier
    title: Text
    user_need: Text
    repository_evidence: list[SourceEvidence] = Field(min_length=1)
    requirements: list[Requirement] = Field(min_length=1)
    compatibility_requirements: list[Requirement] = Field(min_length=1)
    examples: list[Example] = Field(min_length=1)
    edge_cases: list[Text] = Field(min_length=1)
    allowed_change_scope: list[str] = Field(min_length=1)
    output_contract: Text

    @field_validator("allowed_change_scope")
    @classmethod
    def check_scope(cls, values: list[str]) -> list[str]:
        for value in values:
            relative_path(value)
        return values

    @model_validator(mode="after")
    def unique_requirements(self) -> TaskContract:
        ids = [item.id for item in self.requirements + self.compatibility_requirements]
        if len(ids) != len(set(ids)):
            raise ValueError("requirement identifiers must be unique")
        if any(not item.id.startswith("R") for item in self.requirements):
            raise ValueError("feature requirements must use R identifiers")
        if any(not item.id.startswith("C") for item in self.compatibility_requirements):
            raise ValueError("compatibility requirements must use C identifiers")
        return self


class RepositoryProfile(ContractModel):
    repository_id: Identifier
    snapshot_sha256: Digest
    adapter: RepositoryConfig
    runtime_version: Text
    manifests: list[str]
    public_entrypoints: list[SourceEvidence]
    regression_test_ids: list[Text] = Field(min_length=1)

    @field_validator("manifests")
    @classmethod
    def check_manifests(cls, values: list[str]) -> list[str]:
        for value in values:
            relative_path(value)
        return values


class Candidate(ContractModel):
    candidate_id: Identifier
    base_sha256: Digest
    task_kind: TaskKind
    family: Identifier
    user_need: Text
    proposed_behavior: Text
    evidence: list[SourceEvidence] = Field(min_length=1)
    integration_points: list[Text] = Field(min_length=1)
    status: Literal["proposed", "screened", "rejected"] = "proposed"
    rejection_reasons: list[Text] = Field(default_factory=list)

    @model_validator(mode="after")
    def rejection_has_reason(self) -> Candidate:
        if (self.status == "rejected") != bool(self.rejection_reasons):
            raise ValueError("rejection reasons must be present exactly when rejected")
        return self


class ArtifactRef(ContractModel):
    sha256: Digest
    size_bytes: int = Field(ge=0)


class TaskArtifacts(ContractModel):
    task_id: Identifier
    contract_sha256: Digest
    instruction: ArtifactRef
    reference_patch: ArtifactRef
    requirement_tests: dict[Identifier, ArtifactRef] = Field(min_length=1)
    requirement_test_map: dict[RequirementId, list[Text]] = Field(min_length=1)
    construction_version: Text
    variants: dict[Identifier, ArtifactRef] = Field(default_factory=dict)

    @field_validator("requirement_test_map")
    @classmethod
    def checks_are_not_empty(cls, value: dict[str, list[str]]) -> dict[str, list[str]]:
        if any(not tests for tests in value.values()):
            raise ValueError("each mapped requirement needs at least one test")
        return value


class TestDiagnostic(ContractModel):
    exception_type: Text
    message: str


class TestRecord(ContractModel):
    test_id: Text
    status: Literal["passed", "failed", "error", "skipped"]
    diagnostics: list[TestDiagnostic] = Field(default_factory=list)

    @model_validator(mode="after")
    def failures_have_diagnostics(self) -> TestRecord:
        if self.status in ("failed", "error") and not self.diagnostics:
            raise ValueError("failed/error tests need diagnostic evidence")
        return self


class SandboxSettings(ContractModel):
    image: Text = "python@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b"
    cpus: float = Field(default=1.0, gt=0, le=8)
    memory_mb: int = Field(default=256, ge=64, le=8192)
    pids_limit: int = Field(default=64, ge=16, le=1024)
    timeout_seconds: float = Field(default=30.0, gt=0)
    max_output_bytes: int = Field(default=1048576, ge=1024, le=16777216)


class ExecutionResult(ContractModel):
    command: CommandSpec
    purpose: Literal["build", "regression", "requirements", "variant"]
    environment_identity: Text
    started_at: AwareDatetime
    elapsed_seconds: float = Field(ge=0)
    exit_code: int | None
    timed_out: bool = False
    outcome: Literal["passed", "failed", "infrastructure_error"]
    discovered: int = Field(default=0, ge=0)
    passed: int = Field(default=0, ge=0)
    failed: int = Field(default=0, ge=0)
    errors: int = Field(default=0, ge=0)
    skipped: int = Field(default=0, ge=0)
    logs: dict[Identifier, ArtifactRef] = Field(min_length=1)
    tests: list[TestRecord] = Field(default_factory=list)
    sandbox_id: str | None = None
    failure_reason: str | None = None
    output_limited: bool = False

    @model_validator(mode="after")
    def consistent_outcome(self) -> ExecutionResult:
        total = self.passed + self.failed + self.errors + self.skipped
        if total > self.discovered:
            raise ValueError("test result counts exceed discovered tests")
        if self.tests:
            if len({test.test_id for test in self.tests}) != len(self.tests):
                raise ValueError("test identifiers must be unique")
            if len(self.tests) != self.discovered:
                raise ValueError("test records must account for the discovered inventory")
            actual = {status: sum(test.status == status for test in self.tests)
                      for status in ("passed", "failed", "error", "skipped")}
            if (self.passed, self.failed, self.errors, self.skipped) != (
                actual["passed"], actual["failed"], actual["error"], actual["skipped"]
            ):
                raise ValueError("test counts must agree with individual results")
        if self.outcome == "passed":
            if self.exit_code != 0 or self.timed_out or self.failed or self.errors or self.output_limited:
                raise ValueError("a passing execution must exit successfully without errors")
            if self.purpose != "build" and (self.passed == 0 or total != self.discovered):
                raise ValueError("a passing test execution must run nonempty, accounted-for checks")
        return self


class GateResult(ContractModel):
    outcome: Literal["pass", "fail", "pending", "infrastructure_error"]
    explanation: Text
    evidence: list[ArtifactRef] = Field(default_factory=list)


class ValidationReport(ContractModel):
    task_id: Identifier
    contract_sha256: Digest
    artifacts_sha256: Digest
    decision: Literal["pending", "rejected", "accepted"]
    gates: dict[str, GateResult] = Field(min_length=1)
    policy: Literal["organizer-v1", "fixture-v1", "local-v1"] = "organizer-v1"
    scope: Literal["organizer_task", "development_fixture", "repository_task"] = "organizer_task"

    @model_validator(mode="after")
    def acceptance_has_evidence(self) -> ValidationReport:
        if {"fixture-v1": "development_fixture", "organizer-v1": "organizer_task", "local-v1": "repository_task"}[self.policy] != self.scope:
            raise ValueError("validation policy and scope must agree")
        if self.decision == "accepted":
            required = ({f"V{index}" for index in range(10)} if self.policy == "organizer-v1"
                        else {f"{'F' if self.policy == 'fixture-v1' else 'L'}{index}" for index in range(9)})
            if not required.issubset(self.gates) or any(
                gate.outcome != "pass" or not gate.evidence for gate in self.gates.values()
            ):
                label = "V0-V9" if self.policy == "organizer-v1" else ("F0-F8" if self.policy == "fixture-v1" else "L0-L8")
                raise ValueError(f"acceptance requires passing {label} gates with evidence")
        return self


class PackageManifest(ContractModel):
    task_id: Identifier
    contract_sha256: Digest
    validation_sha256: Digest
    interface_identity: Text
    exporter_version: Text
    files: dict[str, ArtifactRef] = Field(min_length=1)

    @field_validator("files")
    @classmethod
    def safe_package_paths(cls, value: dict[str, ArtifactRef]) -> dict[str, ArtifactRef]:
        for path in value:
            relative_path(path)
        return value


class Intervention(ContractModel):
    actor: Text
    reason: Text
    at: AwareDatetime
    old_sha256: Digest
    new_sha256: Digest
    affected_stages: list[Identifier] = Field(min_length=1)


class InputBinding(ContractModel):
    kind: InputKind
    source_path: Text
    artifact: ArtifactRef
    status: Literal["valid", "missing", "invalid"] = "valid"


class StageRecord(ContractModel):
    name: Identifier
    implementation_version: Text
    input_hashes: dict[Identifier, Digest]
    dependencies: dict[Identifier, Digest]
    config_sha256: Digest
    outputs: dict[Identifier, ArtifactRef] = Field(min_length=1)
    fingerprint: Digest
    recorded_at: AwareDatetime
    provenance: Literal["manual_record", "fixture_execution", "repository_execution", "construction", "export"] = "manual_record"
    status: Literal["complete", "stale"] = "complete"
    stale_reason: str | None = None


class RunManifest(ContractModel):
    run_id: Identifier
    created_at: AwareDatetime
    mode: Literal["replay", "live", "fixture"]
    config: FactoryConfig
    config_sha256: Digest
    config_source: str | None = None
    config_status: Literal["valid", "missing", "invalid"] = "valid"
    inputs: dict[Identifier, InputBinding] = Field(default_factory=dict)
    stages: dict[Identifier, StageRecord] = Field(default_factory=dict)


class RunEvent(ContractModel):
    sequence: int = Field(ge=1)
    run_id: Identifier
    at: AwareDatetime
    action: Literal["created", "input_updated", "stage_recorded", "refreshed"]
    previous_event_sha256: Digest | None
    state_sha256: Digest
    detail: Text


SCHEMA_MODELS: dict[str, type[ContractModel]] = {
    "factory-config": FactoryConfig,
    "repository-config": RepositoryConfig,
    "repository-snapshot": RepositorySnapshot,
    "task-contract": TaskContract,
    "repository-profile": RepositoryProfile,
    "candidate": Candidate,
    "task-artifacts": TaskArtifacts,
    "execution-result": ExecutionResult,
    "sandbox-settings": SandboxSettings,
    "validation-report": ValidationReport,
    "package-manifest": PackageManifest,
    "intervention": Intervention,
    "run": RunManifest,
    "stage": StageRecord,
    "event": RunEvent,
}

INPUT_MODELS: dict[str, type[ContractModel]] = {
    "task_contract": TaskContract,
    "repository_config": RepositoryConfig,
    "repository_snapshot": RepositorySnapshot,
}
