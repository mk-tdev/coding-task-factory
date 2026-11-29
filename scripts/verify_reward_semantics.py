"""Run deliberately faulty candidates through an unchanged exported verifier.

Diagnostic copies are separate from accepted submission packages. Their oracle
solutions are intentionally partial, regressing or crashing; none is submitted
as a valid reference implementation.
"""

import argparse
import difflib
import hashlib
import json
import os
from pathlib import Path
import shutil

from task_factory.harbor import check_package
from task_factory.patches import apply_text_patch
from task_factory.sandbox import capture


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("package", type=Path)
    parser.add_argument("--variant", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--harbor", required=True)
    args = parser.parse_args()
    manifest = check_package(args.package)
    assert not args.destination.exists()
    packages = args.destination / "diagnostic-packages"
    source_path = "src/click/core.py"
    baseline = (args.package / "environment/repo" / source_path).read_text()
    reference = (args.package / "solution/files" / source_path).read_text()
    assert "def iter_contexts(" in reference
    for name in ("partial", "regression", "crash"):
        copy = packages / ("diagnostic-" + name)
        shutil.copytree(args.package, copy)
        (copy / "factory-manifest.json").unlink()
        config = copy / "task.toml"
        config.write_text(config.read_text().replace("task-factory/" + manifest.task_id,
                                                     "task-factory/diagnostic-" + name)
                          .replace('[metadata]', '[metadata]\ndiagnostic_only = true'))
        candidate = copy / "solution/files"
        if name == "partial":
            apply_text_patch(candidate, args.variant.read_bytes(), [source_path])
        elif name == "regression":
            old = '        return rv.lstrip()'
            assert reference.count(old) == 1, "diagnostic requires exact command_path baseline"
            (candidate / source_path).write_text(reference.replace(old, '        return "deliberate-regression"'))
        else:
            marker = "from __future__ import annotations\n"
            assert marker in reference
            (candidate / source_path).write_text(reference.replace(marker, marker +
                '\nraise RuntimeError("deliberate diagnostic environment failure")\n', 1))
        result = (candidate / source_path).read_text()
        patch = ''.join(difflib.unified_diff(baseline.splitlines(True), result.splitlines(True),
                                           fromfile="a/" + source_path, tofile="b/" + source_path))
        (copy / "solution/reference.patch").write_text(patch)
        (copy / "DIAGNOSTIC_ONLY.json").write_text(json.dumps({
            "source_task": manifest.task_id, "purpose": name,
            "accepted_manifest_sha256": hashlib.sha256((args.package / "factory-manifest.json").read_bytes()).hexdigest(),
            "verifier_unchanged": True, "not_a_submission_task": True,
            "candidate_patch_sha256": hashlib.sha256(patch.encode()).hexdigest()}, indent=2) + "\n")
    command = [args.harbor, "run", "-p", str(packages.resolve()), "-a", "oracle", "-n", "1",
               "--jobs-dir", str((args.destination / "jobs").resolve()), "--job-name", "reward-semantics"]
    process = capture(command, timeout=1200, limit=4*1024*1024,
                      env={**os.environ, "HARBOR_TELEMETRY": "0"})
    (args.destination / "stdout.log").write_bytes(process.stdout)
    (args.destination / "stderr.log").write_bytes(process.stderr)
    assert not process.timed_out and not process.output_limited
    trials = {}
    for path in (args.destination / "jobs/reward-semantics").glob("*/result.json"):
        value = json.loads(path.read_text())
        trials[value["task_name"].rsplit("-", 1)[-1]] = value
    assert set(trials) == {"partial", "regression", "crash"}
    rewards = {name: (trial.get("verifier_result") or {}).get("rewards") for name, trial in trials.items()}
    assert 0 < rewards["partial"]["reward"] < 1
    assert rewards["regression"]["reward"] == 0
    assert rewards["crash"] is None and trials["crash"].get("exception_info") is not None
    assert all(trial["verifier_environment_mode"] == "separate" for trial in trials.values())
    check_package(args.package)
    summary = {"status": "passed", "harbor_version": "0.25.0", "diagnostic_only": True,
               "rewards": rewards, "accepted_package_unchanged": True,
               "crash_exception": trials["crash"]["exception_info"]}
    (args.destination / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
