import json

from typer.testing import CliRunner

from task_factory.cli import app

runner = CliRunner()


def call(store, *args):
    result = runner.invoke(app, ["--store", str(store), *args])
    assert result.exit_code == 0, result.output
    return json.loads(result.stdout)


def test_cli_create_bind_record_and_resume_after_contract_edit(tmp_path, contract):
    store = tmp_path / "store"
    run = call(store, "runs", "create")
    run_id = run["run_id"]
    path = tmp_path / "contract.json"
    path.write_text(contract.model_dump_json())
    call(store, "runs", "input", run_id, "contract", str(path), "--model", "task_contract")
    output = tmp_path / "result.txt"
    output.write_text("a recorded output, not executed validation")
    recorded = call(store, "runs", "record", run_id, "construct", "--input", "contract", "--output", f"patch={output}")
    assert recorded["stages"]["construct"]["provenance"] == "manual_record"
    assert call(store, "resume", "--run-id", run_id)["reusable_stages"] == ["construct"]
    data = json.loads(path.read_text())
    data["revision"] = 2
    path.write_text(json.dumps(data))
    state = call(store, "resume", "--run-id", run_id)
    assert state["pending_stages"] == ["construct"]
    assert state["executes_pending_work"] is False
    assert call(store, "runs", "show", run_id)["stages"]["construct"]["status"] == "stale"
    assert len(call(store, "runs", "events", run_id)) == 4


def test_contract_validation_does_not_echo_invalid_source_values(tmp_path, contract):
    path = tmp_path / "invalid.json"
    data = contract.model_dump(mode="json")
    data["unexpected"] = "DO-NOT-ECHO-THIS-VALUE"
    path.write_text(json.dumps(data))
    result = runner.invoke(app, ["contracts", "validate", str(path)])
    assert result.exit_code == 2
    assert "DO-NOT-ECHO-THIS-VALUE" not in result.output
    assert "validation_failed" in result.output


def test_schema_and_fixture_commands(tmp_path):
    store = tmp_path / "store"
    schema = call(store, "schema", "task-contract")
    assert schema["additionalProperties"] is False
    assert set(call(store, "fixtures", "list")) == {"records-cli", "row-codec"}
    destination = tmp_path / "fixture"
    result = call(store, "fixtures", "init", "row-codec", "--destination", str(destination))
    assert result["snapshot"]["source_type"] == "fixture"
    assert (destination / "repo/src/rowcodec/__init__.py").exists()
    assert not store.exists()


def test_invalid_mode_and_path_traversal_are_rejected(tmp_path):
    result = runner.invoke(app, ["--store", str(tmp_path), "runs", "create", "--mode", "pretend"])
    assert result.exit_code == 2
    assert not (tmp_path / "runs").exists()
    result = runner.invoke(app, ["--store", str(tmp_path), "runs", "show", "../escape"])
    assert result.exit_code == 2
