"""Run the pinned public Harbor interface and inspect per-trial evidence."""

import json
import os
import time
from pathlib import Path

from task_factory.exporter import HARBOR_VERSION, SUBMISSION_HARBOR_VERSION
from task_factory.models import PackageManifest
from task_factory.sandbox import capture
from task_factory.serialization import atomic_write, canonical_bytes, digest, directory_manifest
from task_factory.storage import StoreError


def check_package(task: Path) -> PackageManifest:
    manifest = PackageManifest.model_validate_json((task / "factory-manifest.json").read_bytes())
    actual = {item["path"]: item["sha256"] for item in directory_manifest(task) if item["path"] != "factory-manifest.json"}
    if actual != {path: ref.sha256 for path, ref in manifest.files.items()}:
        raise StoreError("package differs from the accepted export manifest")
    if any((task / path).stat().st_size != ref.size_bytes for path, ref in manifest.files.items()):
        raise StoreError("package artifact size mismatch")
    return manifest


def inspect_job(job: Path, expected_tasks: set[str], expected_reward: float, *, harbor_version: str = HARBOR_VERSION) -> dict:
    try:
        result = json.loads((job / "result.json").read_text())
        stats = result["stats"]
        trials = [json.loads(path.read_text()) for path in sorted(job.glob("*/result.json"))]
        healthy = (result["finished_at"] is not None and result["n_total_trials"] == len(expected_tasks)
            and stats["n_completed_trials"] == len(expected_tasks) and stats["n_errored_trials"] == 0
            and len(trials) == len(expected_tasks) and {item["task_name"] for item in trials} == expected_tasks
            and all(item.get("exception_info") is None and (
                    item.get("reward_valid") is True if harbor_version != SUBMISSION_HARBOR_VERSION else
                    item.get("reward_valid", True) is True and item.get("finished_at") is not None
                    and item.get("started_at") is not None and not item.get("step_results")
                    and (item.get("verifier") or {}).get("finished_at") is not None)
                    and item.get("verifier_environment_mode") == "separate" for item in trials))
        rewards = {item["task_name"]: item["verifier_result"]["rewards"]["reward"] for item in trials}
        valid_rewards = all(type(value) in (int, float) and value == expected_reward for value in rewards.values())
        return {"status": ("passed" if valid_rewards else "failed") if healthy else "infrastructure_error",
                "rewards": rewards, "job": str(job)}
    except (OSError, KeyError, TypeError, ValueError, AttributeError):
        return {"status": "infrastructure_error", "rewards": {}, "job": str(job)}


def verify_packages(tasks: Path, destination: Path, *, executable: str = "harbor", timeout: float = 600.0,
                    max_elapsed_seconds: float | None = None) -> dict:
    deadline = time.monotonic() + max_elapsed_seconds if max_elapsed_seconds is not None else float("inf")
    tasks, destination = tasks.resolve(), destination.absolute()
    if destination.exists() or destination.is_symlink() or destination.is_relative_to(tasks):
        raise StoreError("Harbor results require a new directory outside the packages")
    packages = [tasks] if (tasks / "task.toml").is_file() else sorted(path.parent for path in tasks.glob("*/task.toml"))
    if not packages:
        raise StoreError("no exported task packages found")
    manifests = [check_package(path) for path in packages]
    versions = {manifest.interface_identity.split("cli-")[-1] for manifest in manifests}
    if len(versions) != 1 or not versions <= {HARBOR_VERSION, SUBMISSION_HARBOR_VERSION}:
        raise StoreError("packages must use one supported pinned Harbor interface")
    required_version = next(iter(versions))
    before = {str(path): directory_manifest(path) for path in packages}
    expected = {"task-factory/" + manifest.task_id for manifest in manifests}
    if len(expected) != len(packages):
        raise StoreError("duplicate exported task identifiers")
    env = {**os.environ, "HARBOR_TELEMETRY": "0"}
    version = capture([executable, "--version"], timeout=30.0, env=env)
    if version.exit_code != 0 or version.stdout.decode().strip() != required_version:
        raise StoreError(f"Harbor {required_version} is required for this adapter")
    destination.mkdir(parents=True)
    summary = {"harbor_version": required_version, "status": "running", "tasks": sorted(expected), "checks": {}}
    def save():
        atomic_write(destination / "summary.json", canonical_bytes(summary) + b"\n")
    save()
    lint = capture([executable, "lint", *(str(path) for path in packages), "--json"], timeout=30.0, env=env)
    atomic_write(destination / "lint.json", lint.stdout)
    atomic_write(destination / "lint.stderr.log", lint.stderr)
    try:
        lint_ok = lint.exit_code == 0 and json.loads(lint.stdout) == []
    except ValueError:
        lint_ok = False
    summary["checks"]["lint"] = {"status": "passed" if lint_ok else "failed"}
    if lint_ok:
        for agent, reward in (("nop", 0.0), ("oracle", 1.0)):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                summary["checks"][agent] = {"status": "infrastructure_error", "reason": "elapsed-time budget exhausted"}
                break
            command = [executable, "run", "-p", str(tasks), "-a", agent, "-n", "1",
                       "--jobs-dir", str(destination / "jobs"), "--job-name", agent]
            process = capture(command, timeout=min(timeout, remaining), limit=4 * 1024 * 1024, env=env)
            atomic_write(destination / (agent + ".stdout.log"), process.stdout)
            atomic_write(destination / (agent + ".stderr.log"), process.stderr)
            check = inspect_job(destination / "jobs" / agent, expected, reward, harbor_version=required_version)
            if process.exit_code != 0 or process.timed_out or process.output_limited:
                check["status"] = "infrastructure_error"
            summary["checks"][agent] = check
            save()
    unchanged = all(directory_manifest(path) == before[str(path)] for path in packages)
    checks = summary["checks"]
    summary["status"] = "passed" if (unchanged and set(checks) == {"lint", "nop", "oracle"}
        and all(item["status"] == "passed" for item in checks.values())) else "failed"
    summary["packages_unchanged"] = unchanged
    summary["evidence"] = [item for item in directory_manifest(destination) if item["path"] not in ("summary.json", "summary.md")]
    save()
    rows = ["# Harbor package verification", "", f"Harbor: `{required_version}`. Status: **{summary['status']}**.", "",
            "| Check | Status |", "| --- | --- |"]
    rows += [f"| {name} | {item['status']} |" for name, item in checks.items()]
    rows += ["", "Expected rewards: nop = 0; oracle = 1. Each trial must finish without exceptions using a separate verifier.", ""]
    atomic_write(destination / "summary.md", "\n".join(rows).encode())
    return summary
