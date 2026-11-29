import json

import pytest

from task_factory.serialization import atomic_write, canonical_bytes
from task_factory.storage import RunBusy, RunStore, StoreCorruption, StoreError


def setup_chain(tmp_path, contract):
    store = RunStore(tmp_path / "store")
    run = store.create()
    path = tmp_path / "contract.json"
    path.write_text(contract.model_dump_json())
    store.bind_input(run.run_id, "contract", path, "task_contract")
    output = tmp_path / "result.txt"
    output.write_text("known output")
    store.record_stage(run.run_id, "construct", inputs=["contract"], dependencies=[], outputs={"patch": output})
    store.record_stage(run.run_id, "validate", inputs=[], dependencies=["construct"], outputs={"report": output})
    store.record_stage(run.run_id, "package", inputs=[], dependencies=["validate"], outputs={"package": output})
    store.record_stage(run.run_id, "independent", inputs=[], dependencies=[], outputs={"other": output})
    return store, run.run_id, path, output


def test_edited_contract_invalidates_transitive_evidence(tmp_path, contract):
    store, run_id, path, output = setup_chain(tmp_path, contract)
    old = store.load(run_id)
    data = json.loads(path.read_text())
    data["revision"] = 2
    data["requirements"][0]["behavior"] = "Different observable behavior"
    path.write_text(json.dumps(data))
    resumed = store.resume(run_id)
    assert {name for name, stage in resumed.stages.items() if stage.status == "stale"} == {"construct", "validate", "package"}
    assert resumed.stages["independent"].status == "complete"
    assert resumed.inputs["contract"].artifact != old.inputs["contract"].artifact
    assert store._get(old.inputs["contract"].artifact.sha256) == canonical_bytes(contract)
    # Rebuilding an upstream stage never revives old downstream evidence.
    store.record_stage(run_id, "construct", inputs=["contract"], dependencies=[], outputs={"patch": output})
    assert store.load(run_id).stages["validate"].status == "stale"


def test_unchanged_resume_and_semantic_json_formatting_preserve_cache(tmp_path, contract):
    store, run_id, path, _ = setup_chain(tmp_path, contract)
    before = store.history(run_id)
    path.write_text(json.dumps(json.loads(path.read_text()), indent=4))
    state = store.resume(run_id)
    assert all(stage.status == "complete" for stage in state.stages.values())
    assert store.history(run_id) == before


@pytest.mark.parametrize("failure", ["missing", "invalid"])
def test_unavailable_inputs_invalidate_and_block_downstream_recording(tmp_path, contract, failure):
    store, run_id, path, output = setup_chain(tmp_path, contract)
    if failure == "missing":
        path.unlink()
    else:
        path.write_text('{"task_id": 123}')
    state = store.resume(run_id)
    assert state.inputs["contract"].status == failure
    assert state.stages["package"].status == "stale"
    with pytest.raises(StoreError):
        store.record_stage(run_id, "construct", inputs=["contract"], dependencies=[], outputs={"patch": output})
    path.write_text(contract.model_dump_json())
    assert store.resume(run_id).inputs["contract"].status == "valid"
    assert store.load(run_id).stages["construct"].status == "stale"


def test_configuration_change_invalidates_every_stage(tmp_path):
    config = tmp_path / "factory.toml"
    config.write_text('[budget]\nmax_candidates = 8\n')
    store = RunStore(tmp_path / "store")
    run = store.create(config_path=config)
    output = tmp_path / "output"
    output.write_text("result")
    store.record_stage(run.run_id, "example", inputs=[], dependencies=[], outputs={"result": output})
    config.write_text('[budget]\nmax_candidates = 9\n')
    state = store.resume(run.run_id)
    assert state.config.budget.max_candidates == 9
    assert state.stages["example"].status == "stale"


def test_invalid_config_is_not_replaced_with_defaults(tmp_path):
    config = tmp_path / "factory.toml"
    config.write_text('[budget]\nmax_candidates = 8\n')
    store = RunStore(tmp_path / "store")
    run = store.create(config_path=config)
    config.write_text('[budget]\nmax_candidates = "bad"\n')
    assert store.resume(run.run_id).config_status == "invalid"
    output = tmp_path / "result"
    output.write_text("result")
    with pytest.raises(StoreError):
        store.record_stage(run.run_id, "example", inputs=[], dependencies=[], outputs={"result": output})


def test_partial_journal_tail_is_recovered_without_losing_commits(tmp_path):
    store = RunStore(tmp_path / "store")
    run = store.create()
    journal = store.run_path(run.run_id) / "events.jsonl"
    with journal.open("ab") as stream:
        stream.write(b'{"sequence":2,"incomplete":')
    assert store.load(run.run_id) == run
    path = tmp_path / "input"
    path.write_text("valid")
    store.bind_input(run.run_id, "source", path)
    events = store.history(run.run_id)
    assert [event.sequence for event in events] == [1, 2]
    assert journal.read_bytes().endswith(b"\n")


def test_complete_corrupt_journal_fails_closed(tmp_path):
    store = RunStore(tmp_path / "store")
    run = store.create()
    with (store.run_path(run.run_id) / "events.jsonl").open("ab") as stream:
        stream.write(b'{"not_a_valid_event":true}\n')
    with pytest.raises(StoreCorruption):
        store.load(run.run_id)


def test_corrupt_committed_artifact_fails_closed(tmp_path, contract):
    store, run_id, _, _ = setup_chain(tmp_path, contract)
    artifact = store.load(run_id).stages["validate"].outputs["report"]
    (store.root / "blobs" / artifact.sha256).write_bytes(b"tampered")
    with pytest.raises(StoreCorruption):
        store.resume(run_id)


def test_single_writer_lock(tmp_path):
    store = RunStore(tmp_path / "store")
    run = store.create()
    with store._lock(run.run_id):
        with pytest.raises(RunBusy):
            store.resume(run.run_id)
    assert store.resume(run.run_id) == run


def test_output_change_invalidates_dependents_and_force_records_fresh_work(tmp_path, contract):
    store, run_id, _, output = setup_chain(tmp_path, contract)
    count = len(store.history(run_id))
    store.record_stage(run_id, "construct", inputs=["contract"], dependencies=[], outputs={"patch": output})
    assert len(store.history(run_id)) == count
    store.record_stage(run_id, "construct", inputs=["contract"], dependencies=[], outputs={"patch": output}, force=True)
    assert len(store.history(run_id)) == count + 1
    assert store.load(run_id).stages["validate"].status == "stale"
    old_fingerprint = store.load(run_id).stages["construct"].fingerprint
    output.write_text("different output")
    store.record_stage(run_id, "construct", inputs=["contract"], dependencies=[], outputs={"patch": output})
    assert store.load(run_id).stages["construct"].fingerprint != old_fingerprint


def test_dependency_cycle_rejected(tmp_path, contract):
    store, run_id, _, output = setup_chain(tmp_path, contract)
    with pytest.raises(StoreError, match="cycle"):
        store.record_stage(run_id, "construct", inputs=[], dependencies=["package"], outputs={"patch": output})


def test_interrupted_atomic_write_preserves_old_file(tmp_path, monkeypatch):
    path = tmp_path / "result"
    path.write_bytes(b"old")
    def interrupt(*args):
        raise OSError("simulated interruption")
    monkeypatch.setattr("task_factory.serialization.os.replace", interrupt)
    with pytest.raises(OSError):
        atomic_write(path, b"new")
    assert path.read_bytes() == b"old"
    assert list(tmp_path.iterdir()) == [path]


def test_directory_binding_detects_new_files_and_permission_changes(tmp_path):
    store = RunStore(tmp_path / "store")
    run = store.create()
    directory = tmp_path / "source"
    directory.mkdir()
    original = directory / "file"
    original.write_text("data")
    store.bind_input(run.run_id, "source", directory, "directory")
    output = tmp_path / "output"
    output.write_text("old evidence")
    store.record_stage(run.run_id, "validate", inputs=["source"], dependencies=[], outputs={"report": output})
    original.chmod(0o755)
    assert store.resume(run.run_id).stages["validate"].status == "stale"
    store.record_stage(run.run_id, "validate", inputs=["source"], dependencies=[], outputs={"report": output})
    (directory / "new").write_text("new source")
    assert store.resume(run.run_id).stages["validate"].status == "stale"


def test_execution_cannot_commit_against_changed_inputs(tmp_path):
    store = RunStore(tmp_path / "store")
    run = store.create()
    source = tmp_path / "source"
    source.write_text("before")
    state = store.bind_input(run.run_id, "source", source)
    expected = {"source": state.inputs["source"].artifact.sha256}
    source.write_text("after")
    output = tmp_path / "report"
    output.write_text("accepted, but based on the old input")
    with pytest.raises(StoreError, match="changed during execution"):
        store.record_execution_stage(run.run_id, "validate", expected_inputs=expected,
            expected_config=state.config_sha256, outputs={"report": output}, implementation_version="test")
    assert "validate" not in store.load(run.run_id).stages


def test_execution_evidence_is_verified_on_future_reads(tmp_path):
    store = RunStore(tmp_path / "store")
    run = store.create()
    output = tmp_path / "report"
    output.write_text("report")
    log = store.put_artifact(b"real execution log")
    store.record_execution_stage(run.run_id, "validate", expected_inputs={}, expected_config=run.config_sha256,
        outputs={"report": output}, evidence={"log": log}, implementation_version="test")
    (store.root / "blobs" / log.sha256).unlink()
    with pytest.raises(StoreCorruption):
        store.load(run.run_id)


def test_only_one_executor_can_run_but_it_can_write_the_journal(tmp_path):
    store = RunStore(tmp_path / "store")
    run = store.create()
    source = tmp_path / "source"
    source.write_text("data")
    with store.execution_lock(run.run_id):
        store.bind_input(run.run_id, "source", source)
        with pytest.raises(RunBusy):
            with store.execution_lock(run.run_id):
                pass
