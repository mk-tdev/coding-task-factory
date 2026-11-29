"""Extend a published Click release with a completed extension campaign.

The previous release stays intact as evidence. Packages from the extension
campaign are audited exactly like the original batch; retired packages move to
``evidence/retired`` rather than being deleted. The combined collection must be
re-verified with Harbor (``--harbor-evidence``) before checksums are written.

Usage:
  uv run python scripts/extend_release.py submission/release artifacts/click-extension* \
    --proposals artifacts/click-extension-proposals-2 --retire click-delimited-list-param-type \
    --harbor-evidence artifacts/combined-harbor --destination artifacts/release-next
"""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tomllib

from task_factory.campaign import load_campaign
from task_factory.harbor import check_package

COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
URL = "https://github.com/pallets/click"


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def package_row(package):
    manifest = check_package(package)
    config = tomllib.loads((package / "task.toml").read_text())
    metadata = config["metadata"]
    assert metadata["repository"] == URL and metadata["base_commit"] == COMMIT
    assert metadata["license"] == "BSD-3-Clause"
    assert metadata["task_kind"] in {"new_feature", "behavior_change"}
    assert config["schema_version"] == "1.4"
    assert manifest.interface_identity.endswith("cli-0.25.0")
    ftp = json.loads((package / "tests/fail_to_pass.json").read_text())
    ptp = json.loads((package / "tests/pass_to_pass.json").read_text())
    assert ftp and ptp and len(ftp) == len(set(ftp)) and len(ptp) == len(set(ptp))
    assert not set(ftp) & set(ptp)
    return manifest.task_id, {"task_id": manifest.task_id, "fail_to_pass": len(ftp), "pass_to_pass": len(ptp)}


def collect_attempts(state, target_root):
    observations = variants = 0
    for name, task in state["tasks"].items():
        for attempt in task["attempts"]:
            directory = Path(attempt["directory"])
            target = target_root / name / f"attempt-{attempt['number']}"
            target.mkdir(parents=True)
            for filename in ("validation.json", "factory.json", "diagnosis.json"):
                if (directory / filename).is_file():
                    shutil.copy2(directory / filename, target / filename)
            if (directory / "construction/case").is_dir():
                shutil.copytree(directory / "construction/case", target / "case")
            if attempt is task["attempts"][-1] and task["status"] == "accepted":
                report = json.loads(Path(attempt["report"]).read_text())
                assert report["validation"]["decision"] == "accepted"
                observations += len(report["executions"])
                variants += len(list((Path(attempt["generation"]["case"]) / "variants").glob("*.patch")))
    return observations, variants


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("release", type=Path)
    parser.add_argument("campaigns", type=Path, nargs="+",
                        help="Extension campaigns; accepted tasks are exported, every attempt is published")
    parser.add_argument("--proposals", type=Path, required=True, help="Extension proposal directory")
    parser.add_argument("--rejected-proposals", type=Path, action="append", default=[],
                        help="Earlier proposal directories whose batch was rejected; published and counted")
    parser.add_argument("--retire", action="append", default=[], help="Task id to move to evidence/retired")
    parser.add_argument("--harbor-evidence", type=Path, required=True, help="verify-package output for the combined tasks")
    parser.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args()
    assert not args.destination.exists(), "extension needs a new destination"

    states = []
    for campaign in args.campaigns:
        state = load_campaign(campaign)
        # Rejected or needs-review tasks are never exported; accepted ones must
        # have passed the campaign's own Harbor check.
        assert state["status"] in {"complete", "incomplete"}, f"{campaign} is still running"
        accepted = sorted(n for n, t in state["tasks"].items() if t["status"] == "accepted")
        if accepted:
            assert state["harbor"] and state["harbor"]["status"] == "passed"
        states.append((campaign, state, accepted))
    assert any(accepted for _, _, accepted in states), "no accepted tasks to collect"

    previous = json.loads((args.release / "evidence/summary.json").read_text())
    shutil.copytree(args.release, args.destination)
    (args.destination / "checksums.json").unlink()
    tasks = args.destination / "tasks"
    evidence = args.destination / "evidence"
    for task_id in args.retire:
        assert (tasks / task_id).is_dir(), f"unknown task to retire: {task_id}"
        (evidence / "retired").mkdir(exist_ok=True)
        shutil.move(tasks / task_id, evidence / "retired" / task_id)

    proposals = evidence / "extensions" / "proposals"
    proposals.mkdir(parents=True)
    for name in ("discovery.json", "proposals.json", "campaign.json", "campaign-reviewed.json", "REVIEW.md"):
        if (args.proposals / name).is_file():
            shutil.copy2(args.proposals / name, proposals / name)

    rejected_calls = 0
    for index, earlier in enumerate(args.rejected_proposals, 1):
        ledger = json.loads((earlier / "discovery.json").read_text())
        assert ledger["status"] != "proposed", "only rejected proposal batches belong here"
        rejected_calls += ledger["model_calls"]
        shutil.copy2(earlier / "discovery.json", proposals / f"rejected-{index}-discovery.json")

    records, observations, variants = [], 0, 0
    for campaign, state, accepted in states:
        if accepted:
            for package in sorted((campaign / "packages").iterdir()):
                assert not (tasks / package.name).exists(), f"duplicate task id {package.name}"
                shutil.copytree(package, tasks / package.name)
        target = evidence / "extensions" / state["name"]
        write_json(target / "campaign-state.json", state)
        shutil.copy2(campaign / "manifest.json", target / "campaign-manifest.json")
        if (campaign / "harbor").is_dir():
            shutil.copytree(campaign / "harbor", target / "harbor")
        if (campaign / "packages-before-instruction-cleanup").is_dir():
            shutil.copytree(campaign / "packages-before-instruction-cleanup", target / "packages-before-instruction-cleanup")
        found, caught = collect_attempts(state, target / "attempts")
        observations, variants = observations + found, variants + caught
        records.append({"name": state["name"], "model_calls": len(state["calls"]),
                        "observations": found, "fault_variants": caught, "accepted": accepted,
                        "not_accepted": {n: t["status"] for n, t in state["tasks"].items() if n not in accepted}})

    # The combined collection is verified as a whole; the original five-task
    # Harbor evidence moves under evidence/harbor-v0.6.0.
    harbor_summary = json.loads((args.harbor_evidence / "summary.json").read_text())
    assert harbor_summary["status"] == "passed" and harbor_summary["harbor_version"] == "0.25.0"
    shutil.move(evidence / "harbor", evidence / "harbor-v0.6.0")
    shutil.copytree(args.harbor_evidence, evidence / "harbor")

    rows = {}
    for package in sorted(tasks.iterdir()):
        task_id, row = package_row(package)
        rows[task_id] = row
    expected = {"task-factory/" + task_id for task_id in rows}
    assert set(harbor_summary["tasks"]) == expected, "Harbor evidence must cover exactly the combined collection"
    for agent, reward in (("nop", 0.0), ("oracle", 1.0)):
        assert set(harbor_summary["checks"][agent]["rewards"].values()) == {reward}

    discovery = json.loads((args.proposals / "discovery.json").read_text())
    summary = dict(previous)
    summary.update(
        tasks=list(rows.values()),
        retired_tasks=sorted(args.retire),
        extension_proposal_calls=discovery["model_calls"] + rejected_calls,
        extension_campaigns=records,
        extension_model_calls=discovery["model_calls"] + rejected_calls + sum(r["model_calls"] for r in records),
        # Cumulative over every accepted task, including retired ones, whose
        # evidence remains published under evidence/attempts.
        final_observations=previous["final_observations"] + observations,
        fault_variants=previous["fault_variants"] + variants,
        accepted_tasks_total=len(rows) + len(args.retire),
        harbor_trials=2 * len(rows),
        status="passed",
    )
    write_json(evidence / "summary.json", summary)
    checksums = {p.relative_to(args.destination).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in sorted(args.destination.rglob("*")) if p.is_file()}
    write_json(args.destination / "checksums.json", checksums)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
