"""Portable Harbor 1.4 tasks, gated on current execution evidence."""

import json
from pathlib import Path
import re
import shutil
import tempfile

from task_factory.acceptance import TaskReport
from task_factory.models import PackageManifest, TaskContract, relative_path
from task_factory.patches import apply_text_patch
from task_factory.repository import read_repository
from task_factory.serialization import atomic_write, canonical_bytes, digest, directory_manifest
from task_factory.storage import RunStore, StoreError
from task_factory.sandbox import DockerRunner
from task_factory.models import SandboxSettings

VERSION = "harbor-1.4-export-v1"
HARBOR_VERSION = "0.27.0"
SUBMISSION_HARBOR_VERSION = "0.25.0"
DEFAULT_IMAGE = "python@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b"


# Requirement-to-test mapping is grader metadata. A writer may still echo it in
# requirement prose ("Map to feature_checks.py::test_x"), and some echo the ID.
_TEST_REF = r"(?:feature_checks\.py|tests/[\w/.-]+\.py)::[\w\[\]-]+"
_MAPPING_NOTE = re.compile(r"\s*Maps? to " + _TEST_REF + r"(?:\s*(?:,|and|, and)\s*" + _TEST_REF + r")*\s*\.?")


def solver_text(identifier: str, text: str) -> str:
    """Return requirement prose without a repeated ID prefix or hidden test names."""
    prefix = re.compile(r"^\s*" + re.escape(identifier) + r"\s*[:.\-]\s*")
    text = _MAPPING_NOTE.sub("", prefix.sub("", text, count=1)).strip()
    return text if text.endswith((".", "!", "?", ")", "`", '"')) or not text else text + "."


def instruction(contract: TaskContract) -> str:
    rows = [f"# {contract.title}", "", contract.user_need, "", "The repository is in `/app`.", "",
            "## Required behavior", ""]
    rows += [f"- **{item.id}**: {solver_text(item.id, item.behavior)}" for item in contract.requirements]
    rows += ["", "## Compatibility", ""]
    rows += [f"- **{item.id}**: {solver_text(item.id, item.behavior)}" for item in contract.compatibility_requirements]
    rows += ["", "## Examples", ""]
    rows += [f"- Input: {item.input}. Expected: {item.expected}." for item in contract.examples]
    rows += ["", "## Edge cases", ""] + [f"- {item}" for item in contract.edge_cases]
    rows += ["", "## Change scope", "", "Edit only: " + ", ".join(f"`{path}`" for path in contract.allowed_change_scope) + ".",
             "", contract.output_contract, ""]
    return "\n".join(rows)


def export_task(store: RunStore, repository: Path, case_dir: Path, report_path: Path,
                destination: Path, *, image: str = DEFAULT_IMAGE) -> PackageManifest:
    repository, case_dir, destination = repository.resolve(), case_dir.resolve(), destination.absolute()
    if destination.exists() or destination.is_symlink() or any(destination.is_relative_to(path) for path in (repository, case_dir, store.root)):
        raise StoreError("export requires a new destination outside repository, case and store inputs")
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9./:_-]*@sha256:[0-9a-f]{64}", image):
        raise StoreError("export image must be pinned with a registry sha256 digest")
    report = TaskReport.model_validate_json(report_path.read_bytes())
    with store.execution_lock(report.run_id):
        state = store.resume(report.run_id)
        stage = state.stages.get("validate-" + report.fixture)
        if stage is None or stage.status != "complete" or stage.provenance not in ("fixture_execution", "repository_execution"):
            raise StoreError("export requires a current executed validation stage")
        if (report.validation.decision != "accepted" or stage.outputs["report"].sha256 != digest(report_path.read_bytes())
                or stage.input_hashes != report.input_hashes):
            raise StoreError("report is rejected, uncommitted, changed, or belongs to different inputs")
        config, snapshot, repo = read_repository(repository)
        prefix = config.repository_id
        for name, root in ((prefix + "-fixture-tree", repository), (prefix + "-case-tree", case_dir)):
            binding = state.inputs.get(name)
            if binding is None or binding.source_path != str(root) or binding.artifact.sha256 != digest(canonical_bytes(directory_manifest(root))):
                raise StoreError("export input directory does not match validated evidence")
        if report.fixture != config.repository_id or report.development_only != config.development_fixture:
            raise StoreError("export report/repository scope mismatch")
        contract = TaskContract.model_validate_json((case_dir / "contract.json").read_bytes())
        if digest(canonical_bytes(contract)) != report.validation.contract_sha256 or contract.base_sha256 != snapshot.tree_sha256:
            raise StoreError("export contract identity mismatch")
        native = config.report_format == "pytest"
        if DockerRunner(SandboxSettings(image=config.runtime_image if native else image)).prepare() != report.image_id:
            raise StoreError("portable export image differs from the validated runtime image")
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".export-") as temp:
            staged = Path(temp) / "task"
            shutil.copytree(repo, staged / "environment/repo")
            atomic_write(staged / "instruction.md", instruction(contract).encode())
            q = json.dumps
            metadata = (f'repository = {q(snapshot.origin)}\nbase_commit = {q(snapshot.commit)}\n'
                        f'license = {q(config.license_id)}\ntask_kind = {q(contract.task_kind)}\n') if native else ""
            if native and (not snapshot.commit or len(snapshot.commit) != 40 or not config.license_id):
                raise StoreError("native exports require a full base_commit, repository URL and license")
            task_toml = ('schema_version = "1.4"\n'
                + 'artifacts = ' + q(["/app/" + path for path in contract.allowed_change_scope]) + '\n'
                + '[task]\nname = ' + q("task-factory/" + contract.task_id) + '\n'
                + '[metadata]\ncategory = "programming"\n'
                + metadata
                + 'factory_policy = ' + q(report.validation.policy) + '\n'
                + 'development_fixture = ' + str(report.development_only).lower() + '\n'
                + '[agent]\ntimeout_sec = 600.0\n'
                + '[verifier]\ntimeout_sec = 300.0\nenvironment_mode = "separate"\n'
                + f'[environment]\nnetwork_mode = "no-network"\ncpus = 1\nmemory_mb = {512 if native else 256}\nstorage_mb = 1024\n')
            atomic_write(staged / "task.toml", task_toml.encode())
            atomic_write(staged / "environment/Dockerfile", (f"FROM {image}\nWORKDIR /app\nCOPY repo/ /app/\n"
                         "ENV PYTHONDONTWRITEBYTECODE=1\n").encode())
            if native:
                recipe = (repository / config.environment_dockerfile).read_text()
                if recipe.splitlines()[0] != "FROM " + image:
                    raise StoreError("dependency recipe base image differs from the approved export image")
                atomic_write(staged / "environment/base-manifest.json", canonical_bytes(directory_manifest(repo)))
                atomic_write(staged / "environment/verify_base.py", BASE_VERIFIER.encode())
                atomic_write(staged / "environment/Dockerfile", (recipe + '\nWORKDIR /app\nCOPY repo/ /app/\n'
                    'COPY base-manifest.json /opt/base-manifest.json\nCOPY verify_base.py /opt/verify_base.py\n'
                    'RUN python /opt/verify_base.py && python -m pip install --no-deps --no-build-isolation -e /app\n'
                    f'LABEL org.opencontainers.image.source={q(snapshot.origin)} org.opencontainers.image.revision={q(snapshot.commit)} org.opencontainers.image.licenses={q(config.license_id)}\n').encode())
            with tempfile.TemporaryDirectory() as solution_temp:
                reference = Path(solution_temp) / "repo"
                shutil.copytree(repo, reference)
                apply_text_patch(reference, (case_dir / "reference.patch").read_bytes(), contract.allowed_change_scope)
                identities = {}
                for path in contract.allowed_change_scope:
                    relative_path(path)
                    atomic_write(staged / "solution/files" / path, (reference / path).read_bytes())
                    identities[path] = digest((repo / path).read_bytes())
            atomic_write(staged / "solution/base-hashes.json", canonical_bytes(identities))
            atomic_write(staged / "solution/reference.patch", (case_dir / "reference.patch").read_bytes())
            atomic_write(staged / "solution/apply.py", SOLUTION.encode())
            atomic_write(staged / "solution/solve.sh", b"#!/bin/bash\nset -euo pipefail\npython -I /solution/apply.py\n")
            atomic_write(staged / "tests/test.sh", b"#!/bin/bash\nset -euo pipefail\nmkdir -p /logs/verifier\nprintf '0\\n' > /logs/verifier/reward.txt\npython -I /tests/verify.py\n")
            atomic_write(staged / "tests/verify.py", VERIFIER.encode())
            atomic_write(staged / "tests/unittest_driver.py", (Path(__file__).parent / "harness/unittest_driver.py").read_bytes())
            atomic_write(staged / "tests/feature_checks.py", (case_dir / "feature_checks.py").read_bytes())
            expected = {phase: sorted(test.test_id for test in report.executions[f"reference-0/{phase}"].tests)
                        for phase in ("regression", "requirements")}
            inventory = {"inventories": expected, "discover": "tests" if native else config.regression.argv[5]}
            if native:
                baseline_features = report.executions["baseline-0/requirements"].tests
                gaps = sorted(test.test_id for test in baseline_features if test.status in ("failed", "error"))
                compatibility = sorted(test.test_id for test in baseline_features if test.status == "passed")
                original = report.executions["baseline-0/regression"].tests
                regressions = sorted(test.test_id for test in original if test.status == "passed")
                inventory.update(fail_to_pass=gaps, pass_to_pass=sorted(regressions + compatibility),
                    regression_skips=sorted(test.test_id for test in original if test.status == "skipped"))
                atomic_write(staged / "tests/fail_to_pass.json", canonical_bytes(gaps))
                atomic_write(staged / "tests/pass_to_pass.json", canonical_bytes(inventory["pass_to_pass"]))
                for driver in ("pytest_driver.py", "pytest_score.py"):
                    atomic_write(staged / "tests" / driver, (Path(__file__).parent / "harness" / driver).read_bytes())
                atomic_write(staged / "tests/verify.py", PYTEST_VERIFIER.encode())
                atomic_write(staged / "tests/test.sh", b"#!/bin/bash\nset -euo pipefail\nmkdir -p /logs/verifier\nrm -f /logs/verifier/reward.txt\npython -I /tests/verify.py\n")
            atomic_write(staged / "tests/inventory.json", canonical_bytes(inventory))
            (staged / "solution/solve.sh").chmod(0o755)
            (staged / "tests/test.sh").chmod(0o755)
            files = {entry["path"]: store.put_artifact((staged / entry["path"]).read_bytes()) for entry in directory_manifest(staged)}
            manifest = PackageManifest(task_id=contract.task_id, contract_sha256=report.validation.contract_sha256,
                validation_sha256=stage.outputs["report"].sha256, interface_identity="harbor-task-schema-1.4; cli-" + (SUBMISSION_HARBOR_VERSION if native else HARBOR_VERSION),
                exporter_version=VERSION, files=files)
            atomic_write(staged / "factory-manifest.json", canonical_bytes(manifest) + b"\n")
            # Recheck source evidence after copying, before publishing any package.
            current = store.resume(report.run_id)
            if current.stages[stage.name].status != "complete":
                raise StoreError("validation became stale while exporting")
            if destination.exists() or destination.is_symlink():
                raise StoreError("export destination already exists")
            staged.rename(destination)
        name = "export-implementation"
        bound = store.bind_input(report.run_id, name, Path(__file__))
        expected_inputs = {**report.input_hashes, name: bound.inputs[name].artifact.sha256}
        if native:
            for filename in ("pytest_driver.py", "pytest_score.py"):
                key = "export-" + filename.replace(".", "-")
                bound = store.bind_input(report.run_id, key, Path(__file__).parent / "harness" / filename)
                expected_inputs[key] = bound.inputs[key].artifact.sha256
        store.record_produced_stage(report.run_id, "export-" + prefix, expected_inputs=expected_inputs, dependencies=[stage.name],
            outputs={"manifest": destination / "factory-manifest.json"}, implementation_version=VERSION,
            provenance="export", expected_config=state.config_sha256,
            evidence={f"package-{index}": ref for index, ref in enumerate(files.values())})
        return manifest


BASE_VERIFIER = '''import hashlib,json
from pathlib import Path
for item in json.loads(Path('/opt/base-manifest.json').read_text()):
    assert hashlib.sha256((Path('/app') / item['path']).read_bytes()).hexdigest() == item['sha256'], 'base commit source differs'
'''

PYTEST_VERIFIER = '''import json,subprocess,sys
from pathlib import Path
sys.path.insert(0,'/tests')
from pytest_score import score_reports
logs=Path('/logs/verifier')
logs.mkdir(parents=True,exist_ok=True)
reward=logs/'reward.txt'
reward.unlink(missing_ok=True)
inventory=json.loads(Path('/tests/inventory.json').read_text())
reports={}
for phase in ('regression','requirements'):
    output=logs/(phase+'.json')
    command=[sys.executable,'-I','/tests/pytest_driver.py','--installed','--repo','/app','--report',str(output)]
    command += ['--discover','tests'] if phase=='regression' else ['--file','/tests/feature_checks.py']
    result=subprocess.run(command,cwd='/app',timeout=120)
    if result.returncode not in (0,1):
        raise RuntimeError('test process did not complete normally')
    reports[phase]=json.loads(output.read_text())
value=score_reports(reports['regression'],reports['requirements'],inventory)
reward.write_text(str(value)+'\\n')
'''

SOLUTION = '''import hashlib,json
from pathlib import Path
base = json.loads(Path('/solution/base-hashes.json').read_text())
for path, checksum in base.items():
    target = Path('/app') / path
    if hashlib.sha256(target.read_bytes()).hexdigest() != checksum:
        raise SystemExit('oracle requires the exact base repository')
for path in base:
    (Path('/app') / path).write_bytes((Path('/solution/files') / path).read_bytes())
'''

VERIFIER = '''import json,subprocess,sys
from pathlib import Path
logs = Path('/logs/verifier')
logs.mkdir(parents=True, exist_ok=True)
(logs / 'reward.txt').write_text('0\\n')
config = json.loads(Path('/tests/inventory.json').read_text())
passed = True
for phase in ('regression','requirements'):
    report = logs / (phase + '.json')
    command = [sys.executable,'-I','/tests/unittest_driver.py','--repo','/app','--report',str(report)]
    command += ['--discover',config['discover']] if phase == 'regression' else ['--file','/tests/feature_checks.py']
    result = subprocess.run(command, cwd='/app', timeout=45)
    try:
        data = json.loads(report.read_text())
        tests = data['tests']
        ids = [test['test_id'] for test in tests]
        valid = (data['version'] == 1 and data['discovery_error'] is None
            and bool(tests) and data['discovered'] == len(tests)
            and sorted(ids) == config['inventories'][phase]
            and len(set(ids)) == len(ids) and all(test['status'] == 'passed' for test in tests))
    except (OSError,KeyError,TypeError,ValueError):
        valid = False
    passed = passed and result.returncode == 0 and valid
(logs / 'reward.txt').write_text('1\\n' if passed else '0\\n')
'''
