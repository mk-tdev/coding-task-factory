"""Content-addressed artifacts and a crash-recoverable, single-writer run journal.

A transaction writes immutable blobs first, then fsyncs one complete journal
line pointing to the new state. Uncommitted blobs are harmless. A trailing partial
line is ignored on read and truncated by the next writer. Complete corrupt lines
or missing/corrupt committed blobs fail closed.
"""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import os
from pathlib import Path
from uuid import uuid4

from pydantic import TypeAdapter, ValidationError

from task_factory.models import (
    ArtifactRef, FactoryConfig, Identifier, InputBinding, INPUT_MODELS,
    RunEvent, RunManifest, StageRecord,
)
from task_factory.serialization import (
    atomic_write, canonical_bytes, digest, fsync_directory, input_bytes, load_config,
)


class StoreError(Exception):
    """An actionable failure without a traceback at the CLI boundary."""


class StoreCorruption(StoreError):
    pass


class RunBusy(StoreError):
    pass


def now() -> datetime:
    return datetime.now(timezone.utc)


def identifier(value: str) -> str:
    return TypeAdapter(Identifier).validate_python(value)


def updated(model, **changes):
    """Validate updates instead of trusting Pydantic's unchecked model_copy."""
    return type(model).model_validate_json(canonical_bytes(model.model_copy(update=changes)))


def stage_fingerprint(stage: StageRecord | dict) -> str:
    data = stage.model_dump(mode="json") if isinstance(stage, StageRecord) else stage
    return digest(canonical_bytes({key: data[key] for key in (
        "name", "implementation_version", "input_hashes", "dependencies",
        "config_sha256", "outputs",
    )}))


class RunStore:
    def __init__(self, root: Path):
        self.root = root.resolve()

    def run_path(self, run_id: str) -> Path:
        return self.root / "runs" / identifier(run_id)

    @contextmanager
    def _lock(self, run_id: str, *, filename: str = ".lock"):
        directory = self.run_path(run_id)
        if not directory.is_dir():
            raise StoreError(f"run not found: {run_id}")
        with (directory / filename).open("a+b") as stream:
            try:
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise RunBusy(f"run has another writer: {run_id}") from exc
            try:
                yield
            finally:
                fcntl.flock(stream, fcntl.LOCK_UN)

    def execution_lock(self, run_id: str):
        """Exclude concurrent executors while allowing short journal writes."""
        return self._lock(run_id, filename=".execution.lock")

    def _put(self, data: bytes) -> ArtifactRef:
        checksum = digest(data)
        path = self.root / "blobs" / checksum
        if path.exists():
            if path.read_bytes() != data:
                raise StoreCorruption(f"corrupt blob: {checksum}")
        else:
            atomic_write(path, data)
        return ArtifactRef(sha256=checksum, size_bytes=len(data))

    def _get(self, checksum: str, size: int | None = None) -> bytes:
        # Validate digests even when the method is called by future integrations.
        from task_factory.models import Digest
        TypeAdapter(Digest).validate_python(checksum)
        try:
            data = (self.root / "blobs" / checksum).read_bytes()
        except OSError as exc:
            raise StoreCorruption(f"missing committed blob: {checksum}") from exc
        if digest(data) != checksum or (size is not None and len(data) != size):
            raise StoreCorruption(f"corrupt committed blob: {checksum}")
        return data

    def put_artifact(self, data: bytes) -> ArtifactRef:
        """Store immutable execution evidence, before a stage transaction commits."""
        return self._put(data)

    def read_artifact(self, artifact: ArtifactRef) -> bytes:
        return self._get(artifact.sha256, artifact.size_bytes)

    def _events(self, run_id: str) -> tuple[list[RunEvent], int]:
        path = self.run_path(run_id) / "events.jsonl"
        if not path.exists():
            return [], 0
        try:
            raw = path.read_bytes()
            events = []
            offset = 0
            previous = None
            for line in raw.splitlines(keepends=True):
                if not line.endswith(b"\n"):
                    break
                event = RunEvent.model_validate_json(line)
                if (event.run_id != run_id or event.sequence != len(events) + 1
                        or event.previous_event_sha256 != previous):
                    raise StoreCorruption("journal sequence or hash chain is inconsistent")
                events.append(event)
                previous = digest(canonical_bytes(event))
                offset += len(line)
            return events, offset
        except (OSError, ValidationError, ValueError) as exc:
            raise StoreCorruption(f"invalid committed journal for {run_id}") from exc

    def load(self, run_id: str) -> RunManifest:
        events, _ = self._events(run_id)
        if not events:
            if self.run_path(run_id).exists():
                raise StoreCorruption(f"run has no committed state: {run_id}")
            raise StoreError(f"run not found: {run_id}")
        try:
            state = RunManifest.model_validate_json(self._get(events[-1].state_sha256))
            if state.run_id != run_id or digest(canonical_bytes(state.config)) != state.config_sha256:
                raise StoreCorruption("run identity or configuration checksum mismatch")
            for binding in state.inputs.values():
                raw = self._get(binding.artifact.sha256, binding.artifact.size_bytes)
                if binding.kind in INPUT_MODELS:
                    INPUT_MODELS[binding.kind].model_validate_json(raw)
            for name, stage in state.stages.items():
                if stage.name != name or stage_fingerprint(stage) != stage.fingerprint:
                    raise StoreCorruption("stage identity or fingerprint mismatch")
                for artifact in stage.outputs.values():
                    self._get(artifact.sha256, artifact.size_bytes)
                if stage.status == "complete":
                    if state.config_status != "valid" or stage.config_sha256 != state.config_sha256:
                        raise StoreCorruption("complete stage uses outdated configuration")
                    for key, checksum in stage.input_hashes.items():
                        binding = state.inputs.get(key)
                        if binding is None or binding.status != "valid" or binding.artifact.sha256 != checksum:
                            raise StoreCorruption("complete stage uses outdated inputs")
                    for key, checksum in stage.dependencies.items():
                        dependency = state.stages.get(key)
                        if dependency is None or dependency.status != "complete" or dependency.fingerprint != checksum:
                            raise StoreCorruption("complete stage uses outdated dependency")
            return state
        except (ValidationError, ValueError) as exc:
            raise StoreCorruption(f"invalid stored contract for {run_id}") from exc

    def _commit(self, state: RunManifest, action: str, detail: str) -> None:
        events, committed_bytes = self._events(state.run_id)
        artifact = self._put(canonical_bytes(state))
        event = RunEvent(
            sequence=len(events) + 1, run_id=state.run_id, at=now(), action=action,
            previous_event_sha256=digest(canonical_bytes(events[-1])) if events else None,
            state_sha256=artifact.sha256, detail=detail,
        )
        path = self.run_path(state.run_id) / "events.jsonl"
        # Blob is already durable. The complete line is the commit boundary.
        with path.open("a+b") as stream:
            stream.truncate(committed_bytes)
            stream.seek(0, os.SEEK_END)
            stream.write(canonical_bytes(event) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        fsync_directory(path.parent)

    def create(self, config: FactoryConfig | None = None, *, config_path: Path | None = None,
               mode: str = "replay") -> RunManifest:
        if config is not None and config_path is not None:
            raise StoreError("pass a configuration object or path, not both")
        config = load_config(config_path) if config_path is not None else config or FactoryConfig()
        state = RunManifest(
            run_id=f"run-{uuid4().hex}", created_at=now(), mode=mode,
            config=config, config_sha256=digest(canonical_bytes(config)),
            config_source=str(config_path.resolve()) if config_path else None,
        )
        self.run_path(state.run_id).mkdir(parents=True)
        with self._lock(state.run_id):
            self._commit(state, "created", "Run initialized; no stages have executed")
        return state

    @staticmethod
    def _invalidate(state: RunManifest, *, inputs: set[str] | None = None,
                    stages: set[str] | None = None, all_stages: bool = False,
                    reason: str) -> RunManifest:
        affected = set(stages or ())
        for name, stage in state.stages.items():
            if all_stages or set(stage.input_hashes).intersection(inputs or ()):
                affected.add(name)
        while True:
            expanded = affected | {
                name for name, stage in state.stages.items()
                if set(stage.dependencies).intersection(affected)
            }
            if expanded == affected:
                break
            affected = expanded
        records = dict(state.stages)
        for name in affected:
            if name in records:
                records[name] = updated(records[name], status="stale", stale_reason=reason)
        return updated(state, stages=records)

    def _refresh(self, state: RunManifest) -> RunManifest:
        original = canonical_bytes(state)
        if state.config_source:
            try:
                config = load_config(Path(state.config_source))
                checksum = digest(canonical_bytes(config))
                if checksum != state.config_sha256 or state.config_status != "valid":
                    state = self._invalidate(state, all_stages=True, reason="configuration changed")
                    state = updated(state, config=config, config_sha256=checksum, config_status="valid")
            except (OSError, ValueError):
                status = "missing" if not Path(state.config_source).exists() else "invalid"
                state = self._invalidate(state, all_stages=True, reason=f"configuration {status}")
                state = updated(state, config_status=status)
        bindings = dict(state.inputs)
        for name, binding in state.inputs.items():
            try:
                artifact = self._put(input_bytes(Path(binding.source_path), binding.kind))
                replacement = updated(binding, artifact=artifact, status="valid")
            except (OSError, ValueError):
                status = "missing" if not Path(binding.source_path).exists() else "invalid"
                replacement = updated(binding, status=status)
            if replacement != binding:
                bindings[name] = replacement
                state = self._invalidate(state, inputs={name}, reason=f"input changed or unavailable: {name}")
        state = updated(state, inputs=bindings)
        if canonical_bytes(state) != original:
            self._commit(state, "refreshed", "Refreshed source identities and invalidated dependent stages")
        return state

    def resume(self, run_id: str) -> RunManifest:
        """Audit reusable records; a later executor will rerun pending stages."""
        with self._lock(run_id):
            return self._refresh(self.load(run_id))

    def bind_input(self, run_id: str, name: str, path: Path, kind: str = "file") -> RunManifest:
        identifier(name)
        if kind not in ("file", "directory") and kind not in INPUT_MODELS:
            raise StoreError(f"unknown input kind: {kind}")
        raw = input_bytes(path, kind)
        with self._lock(run_id):
            state = self._refresh(self.load(run_id))
            binding = InputBinding(kind=kind, source_path=str(path.resolve()), artifact=self._put(raw))
            if state.inputs.get(name) == binding:
                return state
            old = state.inputs.get(name)
            if old is not None and (old.artifact != binding.artifact or old.kind != binding.kind or old.status != "valid"):
                state = self._invalidate(state, inputs={name}, reason=f"input rebound: {name}")
            state = updated(state, inputs={**state.inputs, name: binding})
            self._commit(state, "input_updated", f"Bound input: {name}")
            return state

    def record_stage(self, run_id: str, name: str, *, inputs: list[str],
                     dependencies: list[str], outputs: dict[str, Path],
                     implementation_version: str = "manual-v1", force: bool = False) -> RunManifest:
        return self._record_stage(run_id, name, inputs=inputs, dependencies=dependencies,
                                  outputs=outputs, implementation_version=implementation_version,
                                  force=force, provenance="manual_record")

    def record_execution_stage(self, run_id: str, name: str, *, expected_inputs: dict[str, str],
                               expected_config: str, outputs: dict[str, Path],
                               implementation_version: str,
                               evidence: dict[str, ArtifactRef] | None = None,
                               provenance: str = "fixture_execution") -> RunManifest:
        return self._record_stage(run_id, name, inputs=list(expected_inputs), dependencies=[],
                                  outputs=outputs, implementation_version=implementation_version,
                                  force=True, provenance=provenance,
                                  expected_inputs=expected_inputs, expected_config=expected_config,
                                  extra_artifacts=evidence)

    def record_produced_stage(self, run_id: str, name: str, *, expected_inputs: dict[str, str],
                              dependencies: list[str], expected_config: str, outputs: dict[str, Path],
                              implementation_version: str, provenance: str,
                              evidence: dict[str, ArtifactRef] | None = None) -> RunManifest:
        """Commit constructed/exported artifacts against the inputs actually used."""
        if provenance not in ("construction", "export"):
            raise StoreError("produced stages must be construction or export")
        return self._record_stage(run_id, name, inputs=list(expected_inputs), dependencies=dependencies,
                                  outputs=outputs, implementation_version=implementation_version,
                                  force=True, provenance=provenance, expected_inputs=expected_inputs,
                                  expected_config=expected_config, extra_artifacts=evidence)

    def _record_stage(self, run_id: str, name: str, *, inputs: list[str],
                      dependencies: list[str], outputs: dict[str, Path],
                      implementation_version: str, force: bool, provenance: str,
                      expected_inputs: dict[str, str] | None = None,
                      expected_config: str | None = None,
                      extra_artifacts: dict[str, ArtifactRef] | None = None) -> RunManifest:
        identifier(name)
        for key in [*inputs, *dependencies, *outputs, *(extra_artifacts or {})]:
            identifier(key)
        if set(outputs).intersection(extra_artifacts or {}):
            raise StoreError("output and evidence names must be distinct")
        if name in dependencies:
            raise StoreError("a stage cannot depend on itself")
        with self._lock(run_id):
            state = self._refresh(self.load(run_id))
            if state.config_status != "valid":
                raise StoreError("run configuration is unavailable or invalid")
            if expected_config is not None and state.config_sha256 != expected_config:
                raise StoreError("configuration changed during execution; evidence is not current")
            if expected_inputs is not None and any(
                key not in state.inputs or state.inputs[key].status != "valid"
                or state.inputs[key].artifact.sha256 != checksum
                for key, checksum in expected_inputs.items()
            ):
                raise StoreError("inputs changed during execution; evidence is not current")
            if any(key not in state.inputs or state.inputs[key].status != "valid" for key in inputs):
                raise StoreError("all named inputs must be bound and valid")
            if any(key not in state.stages or state.stages[key].status != "complete" for key in dependencies):
                raise StoreError("all dependencies must be complete and current")
            # Replacing an earlier stage with a dependency on its descendant is a cycle.
            todo = list(dependencies)
            seen = set()
            while todo:
                key = todo.pop()
                if key == name:
                    raise StoreError("stage dependencies would form a cycle")
                if key not in seen:
                    seen.add(key)
                    todo.extend(state.stages[key].dependencies)
            for artifact in (extra_artifacts or {}).values():
                self.read_artifact(artifact)
            record = StageRecord(
                name=name, implementation_version=implementation_version,
                input_hashes={key: state.inputs[key].artifact.sha256 for key in inputs},
                dependencies={key: state.stages[key].fingerprint for key in dependencies},
                config_sha256=state.config_sha256,
                outputs={**{key: self._put(path.read_bytes()) for key, path in outputs.items()},
                         **(extra_artifacts or {})},
                fingerprint="0" * 64, recorded_at=now(),
                provenance=provenance,
            )
            record = updated(record, fingerprint=stage_fingerprint(record))
            old = state.stages.get(name)
            if old and old.status == "complete" and old.fingerprint == record.fingerprint and not force:
                return state
            state = self._invalidate(state, stages={name}, reason=f"upstream stage rerecorded: {name}")
            state = updated(state, stages={**state.stages, name: record})
            self._commit(state, "stage_recorded", f"Recorded {provenance} stage artifacts: {name}")
            return state

    def history(self, run_id: str) -> list[RunEvent]:
        self.load(run_id)
        return self._events(run_id)[0]

    def list_runs(self) -> list[str]:
        parent = self.root / "runs"
        return sorted(path.name for path in parent.iterdir() if path.is_dir()) if parent.exists() else []
