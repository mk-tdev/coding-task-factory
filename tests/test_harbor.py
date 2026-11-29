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
