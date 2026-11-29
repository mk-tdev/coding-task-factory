"""Real containers only: opt in explicitly, and fail if Docker isn't usable."""

import json
import difflib
import os
from pathlib import Path
import subprocess
import shutil

import pytest
from typer.testing import CliRunner

from task_factory.cli import app
from task_factory.fixtures import materialize
from task_factory.models import CommandSpec, SandboxSettings
from task_factory.patches import apply_text_patch
from task_factory.reports import normalize
from task_factory.sandbox import DockerRunner, SandboxUnavailable
from task_factory.storage import RunStore

pytestmark = [pytest.mark.docker, pytest.mark.skipif(
    os.environ.get("TASK_FACTORY_DOCKER_TESTS") != "1",
    reason="set TASK_FACTORY_DOCKER_TESTS=1 to run real Docker tests",
)]
CASES = Path(__file__).parent / "fixture_cases"


@pytest.fixture
def docker_runner():
    runner = DockerRunner()
    try:
        runner.prepare()
    except SandboxUnavailable as exc:
        pytest.fail(f"Docker tests were explicitly requested but Docker is unavailable: {exc}")
    return runner


def assert_removed(container_id):
    assert container_id
    result = subprocess.run(["docker", "inspect", container_id], capture_output=True, timeout=10)
    assert result.returncode != 0, "sandbox container was not cleaned up"


def test_actual_container_boundary_and_clean_workspace(tmp_path, monkeypatch, docker_runner):
    repo = tmp_path / "repo"
    repo.mkdir()
    sentinel = tmp_path / "host-only-secret"
    sentinel.write_text("not part of the source")
    monkeypatch.setenv("TASK_FACTORY_HOST_SECRET", "do-not-inherit")
    code = (
        "import json,os,pathlib,socket,errno; "
        "root_readonly=False\n"
        "try: pathlib.Path('/etc/task-factory-probe').write_text('no')\n"
        "except OSError: root_readonly=True\n"
        "network_blocked=False\n"
        "try: socket.create_connection(('192.0.2.1',9),timeout=0.2).close()\n"
        "except OSError as exc: network_blocked=exc.errno==errno.ENETUNREACH\n"
        "pathlib.Path('workspace-marker').write_text('yes')\n"
        f"print(json.dumps(dict(uid=os.getuid(),secret='TASK_FACTORY_HOST_SECRET' in os.environ,host=pathlib.Path({str(sentinel)!r}).exists(),"
        "root_readonly=root_readonly,network_blocked=network_blocked,"
        "docker_socket=pathlib.Path('/var/run/docker.sock').exists())))"
    )
    raw = docker_runner.run(repo, CommandSpec(argv=["python", "-I", "-c", code]))
    result = normalize(raw, "build", RunStore(tmp_path / "store"))
    assert result.outcome == "passed", result.failure_reason
    info = json.loads(raw.capture.stdout)
    assert info == {"uid": 65532, "secret": False, "host": False, "root_readonly": True,
                    "network_blocked": True, "docker_socket": False}
    assert raw.isolation["network"] == "none"
    assert raw.isolation["host_mounts"] is False
    assert not (repo / "workspace-marker").exists()
    next_run = docker_runner.run(repo, CommandSpec(argv=["python", "-I", "-c",
        "import pathlib; assert not pathlib.Path('workspace-marker').exists()"] ))
    assert next_run.capture.exit_code == 0
    assert_removed(raw.sandbox_id)
    assert_removed(next_run.sandbox_id)


def test_timeout_kills_the_container_and_its_descendants(tmp_path, docker_runner):
    repo = tmp_path / "repo"
    repo.mkdir()
    command = CommandSpec(argv=["python", "-I", "-c",
        "import subprocess,sys,time; subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)']); time.sleep(60)"])
    raw = docker_runner.run(repo, command, timeout=0.2)
    result = normalize(raw, "build", RunStore(tmp_path / "store"))
    assert result.timed_out
    assert result.outcome == "infrastructure_error"
    assert raw.elapsed_seconds < 10
    assert_removed(raw.sandbox_id)


def test_log_limit_is_bounded_and_cleans_up(tmp_path, docker_runner):
    repo = tmp_path / "repo"
    repo.mkdir()
    runner = DockerRunner(SandboxSettings(max_output_bytes=1024))
    runner.image_id = docker_runner.image_id
    raw = runner.run(repo, CommandSpec(argv=["python", "-I", "-c", "print('x'*100000)"]))
    result = normalize(raw, "build", RunStore(tmp_path / "store"))
    assert result.output_limited
    assert len(raw.capture.stdout) + len(raw.capture.stderr) <= 1024
    assert result.outcome == "infrastructure_error"
    assert_removed(raw.sandbox_id)


def test_root_level_unittest_discovery(tmp_path, docker_runner):
    from task_factory.sandbox import unittest_command
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "library.py").write_text("def answer():\n    return 42\n")
    (repo / "test_library.py").write_text(
        "import unittest\nfrom library import answer\n"
        "class RootTests(unittest.TestCase):\n"
        "    def test_answer(self):\n        self.assertEqual(answer(),42)\n")
    raw = docker_runner.run(repo, unittest_command(discover="."), test_report=True)
    result = normalize(raw, "regression", RunStore(tmp_path / "store"))
    assert result.outcome == "passed", result.failure_reason
    assert [test.test_id for test in result.tests] == ["RootTests.test_answer"]
    assert_removed(raw.sandbox_id)


@pytest.mark.parametrize("code", [
    "print('Ran 100 tests\\nOK')",
    "import os; os.symlink('/etc/passwd','/work/results/report.json')",
])
def test_missing_or_symlinked_report_cannot_pass(tmp_path, docker_runner, code):
    repo = tmp_path / "repo"
    repo.mkdir()
    raw = docker_runner.run(repo, CommandSpec(argv=["python", "-I", "-c", code]), test_report=True)
    result = normalize(raw, "requirements", RunStore(tmp_path / "store"))
    assert result.outcome == "infrastructure_error"
    assert result.discovered == 0
    assert_removed(raw.sandbox_id)


@pytest.mark.parametrize("name", ["records-cli", "row-codec"])
def test_complete_cli_acceptance_and_persisted_evidence(tmp_path, docker_runner, name):
    fixture = tmp_path / "fixture"
    materialize(name, fixture)
    store_path = tmp_path / "store"
    result = CliRunner().invoke(app, ["--store", str(store_path), "validate", "--fixture", str(fixture),
                                    "--case", str(CASES / name)])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)
    assert payload["decision"] == "accepted"
    assert payload["scope"] == "development_fixture"
    assert payload["executions"] == 18
    assert set(payload["gates"].values()) == {"pass"}
    report = json.loads(Path(payload["report"]).read_text())
    assert len(report["executions"]) == 18
    sandbox_ids = [item["sandbox_id"] for item in report["executions"].values()]
    assert len(set(sandbox_ids)) == 18
    store = RunStore(store_path)
    state = store.resume(payload["run_id"])
    assert state.mode == "fixture"
    stage = state.stages["validate-" + name]
    assert stage.provenance == "fixture_execution"
    assert stage.status == "complete"
    assert "implementation-repository-py" in stage.input_hashes
    from task_factory import repository as repository_module
    assert state.inputs["implementation-repository-py"].source_path == str(Path(repository_module.__file__))
    for key in stage.outputs:
        store.read_artifact(stage.outputs[key])
    # Adding an input file after execution invalidates accepted evidence.
    (fixture / "repo/new-source.txt").write_text("new input")
    assert store.resume(payload["run_id"]).stages["validate-" + name].status == "stale"
    assert_removed(sandbox_ids[-1])


def test_cli_rejects_a_surviving_variant_and_keeps_its_evidence(tmp_path, docker_runner):
    fixture = tmp_path / "fixture"
    materialize("records-cli", fixture)
    case = tmp_path / "case"
    shutil.copytree(CASES / "records-cli", case)
    reference = tmp_path / "reference"
    alternative = tmp_path / "alternative"
    shutil.copytree(fixture / "repo", reference)
    shutil.copytree(fixture / "repo", alternative)
    apply_text_patch(reference, (case / "reference.patch").read_bytes(), ["records.py"])
    apply_text_patch(alternative, (case / "alternative.patch").read_bytes(), ["records.py"])
    # Substitute another correct implementation for one allegedly incorrect
    # variant. Compilation alone must not count as a detected behavioral error.
    surviving_patch = "".join(difflib.unified_diff(
        (reference / "records.py").read_text().splitlines(True),
        (alternative / "records.py").read_text().splitlines(True),
        fromfile="a/records.py", tofile="b/records.py"))
    (case / "variants/ignore-status.patch").write_text(surviving_patch)
    store_path = tmp_path / "store"
    result = CliRunner().invoke(app, ["--store", str(store_path), "validate", "--fixture", str(fixture), "--case", str(case)])
    assert result.exit_code == 3, result.output
    payload = json.loads(result.stdout)
    assert payload["decision"] == "rejected"
    assert payload["gates"]["F6"] == "fail"
    report = json.loads(Path(payload["report"]).read_text())
    assert report["executions"]["variant-ignore-status/requirements"]["outcome"] == "passed"
    state = RunStore(store_path).load(payload["run_id"])
    assert state.stages["validate-records-cli"].provenance == "fixture_execution"


def test_ingested_repository_construction_acceptance_export_and_stale_refusal(tmp_path, docker_runner):
    from task_factory.generation import construct, ReplayProvider
    from task_factory.repository import ingest
    from task_factory.acceptance import validate_fixture
    from task_factory.exporter import export_task
    from task_factory.harbor import check_package
    from task_factory.storage import StoreError

    original = tmp_path / "fixture"
    materialize("records-cli", original)
    repository = tmp_path / "ingested"
    ingest(original / "repo", repository, "inventory")
    recorded = ReplayProvider(CASES / "records-cli", original)
    class RecordedTestProvider:
        mode = "replay"
        def complete(self, *args):
            return recorded.complete(*args)
    store = RunStore(tmp_path / "store")
    generated = construct(store, repository, tmp_path / "construction", RecordedTestProvider(),
                          brief="Exercise the local adapter with recorded development responses")
    case = Path(generated["case"])
    report, report_path = validate_fixture(store, repository, case, general=True, run_id=generated["run_id"])
    assert report.validation.decision == "accepted"
    assert report.validation.policy == "local-v1"
    assert report.validation.scope == "repository_task"
    assert report.development_only is False
    assert set(report.validation.gates) == {f"L{i}" for i in range(9)}
    target = tmp_path / "package"
    manifest = export_task(store, repository, case, report_path, target)
    assert check_package(target) == manifest
    assert "environment/repo/records.py" in manifest.files
    assert "tests/feature_checks.py" in manifest.files
    assert not any("feature_checks" in str(path) for path in (target / "environment").rglob("*"))
    (case / "feature_checks.py").write_text("changed tests\n")
    with pytest.raises(StoreError, match="current executed"):
        export_task(store, repository, case, report_path, tmp_path / "stale-package")
    (target / "instruction.md").write_text("tampered")
    with pytest.raises(StoreError, match="differs"):
        check_package(target)


@pytest.mark.parametrize("repair_succeeds", [True, False, "contract-conflict"])
def test_two_repository_campaign_repairs_once_and_resumes_without_model_calls(tmp_path, docker_runner, repair_succeeds):
    from task_factory.campaign import run_campaign
    from task_factory.codex_provider import CodexSettings
    from task_factory.generation import ReplayProvider
    from task_factory.storage import StoreError
    contract_conflict = repair_succeeds == "contract-conflict"
    repositories, providers = [], {}
    for name in ("records-cli", "row-codec"):
        repository = tmp_path / name
        snapshot = materialize(name, repository)
        repositories.append({"repository_id": name, "path": name, "tree_sha256": snapshot.tree_sha256})
        providers[name] = ReplayProvider(CASES / name, repository)
    (tmp_path / "provider.json").write_text('{}')
    manifest = tmp_path / "campaign.json"
    manifest.write_text(json.dumps({"name": "two-repository-test", "provider_settings": "provider.json",
        "repositories": repositories, "verify_harbor": False,
        "tasks": [{"name": name, "repository_id": name, "brief": "Exercise recorded construction and automated repair"}
                  for name in ("records-cli", "row-codec")],
        "limits": {"max_model_calls": 10, "max_repair_cycles_per_task": 1}}))
    class Gateway:
        settings = CodexSettings()
        cost_accounting = "subscription-unpriced"
        requires_preflight = False
        def __init__(self): self.calls = []
        def reserve(self, request): return None
        def complete(self, stage, request, model, timeout):
            self.calls.append((stage, request))
            if stage == "diagnose":
                return {"stage": "tests", "reason": "The recorded test has a deliberate wrong expectation",
                        "feedback": "REFERENCE_BODY_MUST_NOT_REACH_TEST_WRITER",
                        "requires_contract_revision": contract_conflict}, {"estimated_usd": None}
            name = request["context"]["repository"]["repository_id"]
            output, receipt = providers[name].complete(stage, request, model, timeout)
            if name == "records-cli" and stage == "tests" and ("previous_tests" not in request["context"] or not repair_succeeds):
                output["source"] = output["source"].replace('    def test_status_filter(self):\n',
                    '    def test_status_filter(self):\n        self.assertEqual(1, 2, "broken recorded expectation")\n')
            return output, {**receipt, "provider": "recorded-test-gateway", "model_calls": 1, "estimated_usd": None}
    gateway = Gateway()
    store = RunStore(tmp_path / "store")
    destination = tmp_path / "campaign"
    result = run_campaign(store, manifest, destination, provider=gateway)
    assert result["status"] == ("complete" if repair_succeeds and not contract_conflict else "incomplete")
    expected_calls = 9 if contract_conflict else 10
    assert len(gateway.calls) == expected_calls
    assert [item["stage"] for item in result["calls"]].count("diagnose") == 1
    assert result["tasks"]["records-cli"]["attempts"][0]["decision"] == "rejected"
    record = result["tasks"]["records-cli"]
    repair_requests = [request for stage, request in gateway.calls if stage == "tests" and "previous_tests" in request["context"]]
    if contract_conflict:
        assert len(record["attempts"]) == 1
        assert record["attempts"][0]["diagnosis"]["requires_contract_revision"] is True
        assert record["status"] == "needs_review"
        assert "deliberate wrong expectation" in record["reason"]
        assert not repair_requests
        assert not (destination / "packages" / record["attempts"][0]["generation"]["task_id"]).exists()
    else:
        assert len(record["attempts"]) == 2
        repair_request, = repair_requests
        assert "REFERENCE_BODY_MUST_NOT_REACH_TEST_WRITER" not in json.dumps(repair_request)
        assert set(repair_request["context"]) == {"repository", "contract", "previous_tests", "repair_feedback"}
        assert record["status"] == ("accepted" if repair_succeeds else "rejected")
    assert result["tasks"]["row-codec"]["status"] == "accepted"
    assert run_campaign(store, manifest, destination, resume=True, provider=gateway)["status"] == result["status"]
    assert len(gateway.calls) == expected_calls
    package = Path(result["tasks"]["row-codec"]["package"])
    (package / "instruction.md").write_text("changed after completion")
    with pytest.raises(StoreError, match="differs"):
        run_campaign(store, manifest, destination, resume=True, provider=gateway)
