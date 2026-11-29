import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tomllib

import pytest

from task_factory.fixtures import materialize, tree_digest
from task_factory.models import RepositoryConfig, RepositorySnapshot, TaskContract
from task_factory.storage import StoreError

CASES = Path(__file__).parent / "fixture_cases"


def apply_patch(repo, patch):
    subprocess.run(["git", "apply", str(patch.resolve())], cwd=repo, check=True,
                   capture_output=True, text=True, timeout=10)


def regressions(repo, config):
    argv = list(config.regression.argv)
    argv[0] = sys.executable
    return subprocess.run(argv, cwd=repo, capture_output=True, text=True, timeout=20)


def requirements(repo, case):
    return subprocess.run(
        [sys.executable, str((case / "feature_checks.py").resolve())],
        cwd=repo, env={**os.environ, "TASK_FACTORY_FIXTURE_REPO": str(repo)},
        capture_output=True, text=True, timeout=20,
    )


@pytest.mark.parametrize("name", ["records-cli", "row-codec"])
def test_materialized_repository_is_reproducible_and_separate_from_answers(tmp_path, name):
    first = tmp_path / "first"
    second = tmp_path / "second"
    snapshot = materialize(name, first)
    other = materialize(name, second)
    assert snapshot.tree_sha256 == other.tree_sha256 == tree_digest(first / "repo")
    assert RepositorySnapshot.model_validate_json((first / "snapshot.json").read_bytes()) == snapshot
    config = RepositoryConfig.model_validate(tomllib.loads((first / "repository.toml").read_text()))
    assert config.development_fixture
    assert config.source == "repo"
    assert not list(first.rglob("*.patch"))
    assert not list(first.rglob("feature_checks.py"))
    contract = TaskContract.model_validate_json((CASES / name / "contract.json").read_bytes())
    assert contract.base_sha256 == snapshot.tree_sha256
    mapping = json.loads((CASES / name / "requirement-test-map.json").read_text())
    assert set(mapping) == {item.id for item in contract.requirements + contract.compatibility_requirements}
    assert all(mapping.values())
    baseline = regressions(first / "repo", config)
    assert baseline.returncode == 0, baseline.stderr
    assert "Ran 4 tests" in baseline.stderr
    # Python caches created by running a fixture do not change its identity.
    assert tree_digest(first / "repo") == snapshot.tree_sha256


@pytest.mark.parametrize("name", ["records-cli", "row-codec"])
@pytest.mark.parametrize("implementation", ["baseline", "reference", "alternative", "removal"])
def test_known_task_matrix(tmp_path, name, implementation):
    destination = tmp_path / name
    materialize(name, destination)
    repo = destination / "repo"
    case = CASES / name
    config = RepositoryConfig.model_validate(tomllib.loads((destination / "repository.toml").read_text()))
    if implementation == "alternative":
        apply_patch(repo, case / "alternative.patch")
    elif implementation in ("reference", "removal"):
        apply_patch(repo, case / "reference.patch")
        if implementation == "removal":
            apply_patch(repo, case / "removal.patch")
    legacy = regressions(repo, config)
    assert legacy.returncode == 0, legacy.stderr
    result = requirements(repo, case)
    assert "Ran 5 tests" in result.stderr
    if implementation in ("reference", "alternative"):
        assert result.returncode == 0, result.stderr
    else:
        assert result.returncode != 0
        assert "SyntaxError" not in result.stderr


VARIANTS = [
    (name, variant)
    for name in ("records-cli", "row-codec")
    for variant in json.loads((CASES / name / "case.json").read_text())["variants"]
]


@pytest.mark.parametrize("name,variant", VARIANTS, ids=[f"{name}-{variant['name']}" for name, variant in VARIANTS])
def test_valid_incomplete_variants_fail_the_intended_assertion(tmp_path, name, variant):
    destination = tmp_path / name
    materialize(name, destination)
    repo = destination / "repo"
    case = CASES / name
    apply_patch(repo, case / "reference.patch")
    apply_patch(repo, case / variant["patch"])
    # Compile without creating source-tree bytecode so syntax errors never count.
    for path in repo.rglob("*.py"):
        compile(path.read_bytes(), str(path), "exec")
    result = requirements(repo, case)
    assert result.returncode != 0
    assert re.search(r"^FAIL: " + re.escape(variant["expected_failed_test"]) + r"\b", result.stderr, re.M), result.stderr


def test_fixture_init_does_not_overwrite_existing_work(tmp_path):
    destination = tmp_path / "existing"
    destination.mkdir()
    (destination / "important").write_text("keep")
    with pytest.raises(StoreError, match="already exists"):
        materialize("records-cli", destination)
    assert (destination / "important").read_text() == "keep"


def test_unknown_fixture_leaves_no_output(tmp_path):
    destination = tmp_path / "new"
    with pytest.raises(StoreError, match="unknown fixture"):
        materialize("unknown", destination)
    assert not destination.exists()
