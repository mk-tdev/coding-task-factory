"""Native pytest, editable installation, acceptance and submission export."""

import json
import os
from pathlib import Path
import subprocess
import tomllib

import pytest

from task_factory.acceptance import validate_fixture
from task_factory.exporter import export_task
from task_factory.fixtures import materialize
from task_factory.generation import ReplayProvider, construct
from task_factory.repository import ingest, read_repository
from task_factory.sandbox import capture
from task_factory.storage import RunStore

pytestmark = [pytest.mark.docker, pytest.mark.skipif(os.environ.get("TASK_FACTORY_DOCKER_TESTS") != "1",
                                                   reason="enable real Docker tests explicitly")]


def test_native_pytest_install_acceptance_and_025_export(tmp_path):
    root = Path(__file__).resolve().parents[1]
    build = capture(["docker", "build", "--file", str(root / "tools/click-environment.Dockerfile"),
                     "--tag", "task-factory-click:8.5.1", str(root / "tools")], timeout=300)
    assert build.exit_code == 0, build.stderr.decode()[-2000:]
    image = capture(["docker", "image", "inspect", "--format", "{{.Id}}", "task-factory-click:8.5.1"], 10).stdout.decode().strip()
    original = tmp_path / "original"
    materialize("records-cli", original)
    source = original / "repo"
    (source / "pyproject.toml").write_text('[project]\nname="records"\nversion="0.0.0"\ndescription="Fixture"\n'
        '[build-system]\nrequires=["flit_core>=3.11,<4"]\nbuild-backend="flit_core.buildapi"\n')
    (source / "LICENSE").write_text("Authored test fixture\n")
    for argv in (["git", "init", "-b", "main"], ["git", "add", "."],
                 ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-m", "fixture"]):
        subprocess.run(argv, cwd=source, check=True, capture_output=True)
    repository = tmp_path / "repository"
    snapshot = ingest(source, repository, "native-records", pytest=True, runtime_image=image,
        environment_dockerfile=root / "tools/click-environment.Dockerfile", repository_url="https://example.invalid/fixture", license_id="MIT")
    recorded_original = tmp_path / "recorded-original"
    materialize("records-cli", recorded_original)
    recorded = ReplayProvider(root / "tests/fixture_cases/records-cli", recorded_original)
    class NativeReplay:
        mode = "replay"
        def complete(self, stage, request, model, timeout):
            output, receipt = recorded.complete(stage, request, model, timeout)
            if stage == "contract": output["base_sha256"] = snapshot.tree_sha256
            if stage == "tests":
                for mapping in output["mapping"]:
                    mapping["test_ids"] = [("feature_checks.py" if identity.startswith("Requirements.") else "tests/test_records.py")
                                           + "::" + identity.replace(".", "::") for identity in mapping["test_ids"]]
            return output, receipt
    store = RunStore(tmp_path / "store")
    generated = construct(store, repository, tmp_path / "construction", NativeReplay(), brief="Recorded native adapter verification")
    report, path = validate_fixture(store, repository, Path(generated["case"]), general=True, run_id=generated["run_id"])
    assert report.validation.decision == "accepted", report.model_dump_json()
    package = tmp_path / "package"
    manifest = export_task(store, repository, Path(generated["case"]), path, package)
    assert manifest.interface_identity.endswith("cli-0.25.0")
    metadata = tomllib.loads((package / "task.toml").read_text())["metadata"]
    assert metadata["base_commit"] == snapshot.commit and metadata["license"] == "MIT"
    gaps = json.loads((package / "tests/fail_to_pass.json").read_text())
    original_checks = json.loads((package / "tests/pass_to_pass.json").read_text())
    assert gaps and all(identity.startswith("feature_checks.py::") for identity in gaps)
    assert any(identity.startswith("tests/test_records.py::") for identity in original_checks)
    assert "pip install --no-deps --no-build-isolation -e /app" in (package / "environment/Dockerfile").read_text()
    if os.environ.get("TASK_FACTORY_HARBOR025"):
        from task_factory.harbor import verify_packages
        result = verify_packages(package, tmp_path / "harbor025", executable=os.environ["TASK_FACTORY_HARBOR025"])
        assert result["status"] == "passed", result
