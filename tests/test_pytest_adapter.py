import copy
from pathlib import Path
import subprocess

import pytest

from task_factory.harness.pytest_score import score_reports
from task_factory.generation import TestMapping as Mapping
from task_factory.repository import ingest
from task_factory.storage import StoreError


def report(states):
    return {"version": 1, "discovery_error": None, "discovered": len(states),
            "tests": [{"test_id": key, "status": value} for key, value in states.items()]}


@pytest.fixture
def grading():
    original = report({"tests/test_old.py::test_ok": "passed", "tests/test_old.py::test_windows": "skipped"})
    feature = report({"feature_checks.py::test_one": "failed", "feature_checks.py::test_two": "passed",
                      "feature_checks.py::test_compat": "passed"})
    inventory = {"inventories": {"regression": [t["test_id"] for t in original["tests"]],
                                 "requirements": [t["test_id"] for t in feature["tests"]]},
                 "regression_skips": ["tests/test_old.py::test_windows"],
                 "fail_to_pass": ["feature_checks.py::test_one", "feature_checks.py::test_two"],
                 "pass_to_pass": ["tests/test_old.py::test_ok", "feature_checks.py::test_compat"]}
    return original, feature, inventory


def test_partial_feature_credit_and_regression_veto(grading):
    original, feature, inventory = grading
    assert score_reports(*grading) == 0.5
    feature["tests"][0]["status"] = "passed"
    assert score_reports(*grading) == 1.0
    original["tests"][0]["status"] = "failed"
    assert score_reports(*grading) == 0.0


@pytest.mark.parametrize("change", ["missing", "duplicate", "new-skip", "feature-skip", "crash", "unscored"])
def test_invalid_execution_cannot_receive_a_numeric_reward(grading, change):
    original, feature, inventory = grading
    if change == "missing": feature["tests"].pop()
    if change == "duplicate": feature["tests"][1] = copy.deepcopy(feature["tests"][0])
    if change == "new-skip": original["tests"][0]["status"] = "skipped"
    if change == "feature-skip": feature["tests"][0]["status"] = "skipped"
    if change == "crash": feature["discovery_error"] = "environment crashed"
    if change == "unscored": inventory["pass_to_pass"].remove("feature_checks.py::test_compat")
    with pytest.raises(ValueError): score_reports(original, feature, inventory)


def test_native_parameterized_ids_are_preserved():
    identity = "tests/test_types.py::test_choice[a.b]"
    assert Mapping(requirement="R1", test_ids=[identity]).test_ids == [identity]


@pytest.mark.parametrize("invalid", ["crash", "missing", "skip"])
def test_regression_veto_cannot_hide_invalid_feature_execution(grading, invalid):
    original, feature, _ = grading
    original["tests"][0]["status"] = "failed"
    if invalid == "crash":
        feature["discovery_error"] = "environment failed"
    elif invalid == "missing":
        feature["tests"].pop()
    else:
        feature["tests"][0]["status"] = "skipped"
    with pytest.raises(ValueError):
        score_reports(*grading)


def test_git_ingestion_uses_commit_blobs_and_rejects_dirty_sources(tmp_path):
    source = tmp_path / "source"
    (source / "tests").mkdir(parents=True)
    (source / "module.py").write_text("def behavior(): return 1\n")
    (source / "tests/test_module.py").write_text("def test_behavior(): assert True\n")
    (source / ".gitignore").write_text("ignored.py\n")
    for argv in (["git", "init", "-b", "main"], ["git", "add", "."],
                 ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-m", "fixture"]):
        subprocess.run(argv, cwd=source, check=True, capture_output=True)
    (source / "ignored.py").write_text("raise RuntimeError('not part of the Git commit')\n")
    recipe = tmp_path / "Dockerfile"
    recipe.write_text("FROM python:3.12\n")
    options = dict(pytest=True, runtime_image="sha256:"+"1"*64, environment_dockerfile=recipe,
                   repository_url="https://example.invalid/fixture", license_id="MIT")
    snapshot = ingest(source, tmp_path / "snapshot", "example", **options)
    assert len(snapshot.commit) == 40
    assert not (tmp_path / "snapshot/repo/ignored.py").exists()
    assert (tmp_path / "snapshot/repo/module.py").read_bytes() == (source / "module.py").read_bytes()
    (source / "module.py").write_text("changed\n")
    with pytest.raises(StoreError, match="pristine"):
        ingest(source, tmp_path / "dirty", "example", **options)
