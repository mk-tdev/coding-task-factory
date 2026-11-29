import json
from pathlib import Path

import pytest

from task_factory.harbor import inspect_job


def write_job(root: Path, reward=1.0, exception=None, mode="separate"):
    (root / "trial").mkdir(parents=True)
    (root / "result.json").write_text(json.dumps({"finished_at": "done", "n_total_trials": 1,
        "stats": {"n_completed_trials": 1, "n_errored_trials": 0}}))
    (root / "trial/result.json").write_text(json.dumps({"task_name": "task-factory/example",
        "verifier_result": {"rewards": {"reward": reward}}, "reward_valid": True,
        "exception_info": exception, "verifier_environment_mode": mode}))


def test_job_requires_exact_rewards_and_completed_trials(tmp_path):
    write_job(tmp_path)
    assert inspect_job(tmp_path, {"task-factory/example"}, 1.0)["status"] == "passed"
    assert inspect_job(tmp_path, {"task-factory/example"}, 0.0)["status"] == "failed"
    assert inspect_job(tmp_path, {"task-factory/another"}, 1.0)["status"] == "infrastructure_error"


@pytest.mark.parametrize("options", [{"reward": True}, {"exception": {"error": "timeout"}}, {"mode": "shared"}])
def test_successful_process_exit_cannot_mask_invalid_harbor_evidence(tmp_path, options):
    write_job(tmp_path, **options)
    assert inspect_job(tmp_path, {"task-factory/example"}, 1.0)["status"] != "passed"


def test_missing_trial_report_is_infrastructure_error(tmp_path):
    write_job(tmp_path)
    (tmp_path / "trial/result.json").unlink()
    assert inspect_job(tmp_path, {"task-factory/example"}, 1.0)["status"] == "infrastructure_error"


@pytest.mark.parametrize("failure", [None, "exception", "unfinished", "step-error", "invalid-reward", "missing-verifier"])
def test_025_derives_unserialized_reward_valid_from_strict_completed_evidence(tmp_path, failure):
    write_job(tmp_path)
    path = tmp_path / "trial/result.json"
    trial = json.loads(path.read_text())
    trial.pop("reward_valid")
    trial.update(started_at="started", finished_at="finished", verifier={"finished_at": "finished"}, step_results=None)
    if failure == "exception": trial["exception_info"] = {"exception_type": "Timeout"}
    if failure == "unfinished": trial["finished_at"] = None
    if failure == "step-error": trial["step_results"] = [{"exception_info": {"exception_type": "Timeout"}}]
    if failure == "invalid-reward": trial["reward_valid"] = False
    if failure == "missing-verifier": trial["verifier"] = None
    path.write_text(json.dumps(trial))
    result = inspect_job(tmp_path, {"task-factory/example"}, 1.0, harbor_version="0.25.0")
    assert result["status"] == ("passed" if failure is None else "infrastructure_error")
    assert inspect_job(tmp_path, {"task-factory/example"}, 1.0)["status"] == "infrastructure_error"


def test_solver_text_removes_repeated_ids_and_hidden_test_names():
    from task_factory.exporter import solver_text
    assert solver_text("R1", "R1: Add write_table. Map to feature_checks.py::test_api.") == "Add write_table."
    assert solver_text("C2", "Keep usage. Map to tests/test_formatting.py::test_a, tests/test_formatting.py::test_b.") == "Keep usage."
    assert solver_text("R3", "Return `x`") == "Return `x`"
    assert solver_text("R4", "Mapping to RFC values is defined.") == "Mapping to RFC values is defined."
