"""Audit a completed five-task Click batch and collect immutable public evidence."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tomllib

from task_factory.campaign import load_campaign
from task_factory.harbor import check_package, inspect_job

COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
URL = "https://github.com/pallets/click"


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("campaign", type=Path)
    parser.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args()
    state = load_campaign(args.campaign)
    assert state["status"] == "complete", "only completed campaigns can be collected"
    assert len(state["tasks"]) == 5
    assert all(t["status"] == "accepted" for t in state["tasks"].values())
    assert state["harbor"]["status"] == "passed"
    destination = args.destination
    assert not destination.exists(), "collection needs a new destination"
    packages = list((args.campaign / "packages").iterdir())
    assert len(packages) == 5
    expected = set()
    rows = []
    for package in sorted(packages):
        manifest = check_package(package)
        config = tomllib.loads((package / "task.toml").read_text())
        metadata = config["metadata"]
        assert metadata["repository"] == URL and metadata["base_commit"] == COMMIT
        assert metadata["license"] == "BSD-3-Clause"
        assert metadata["task_kind"] in {"new_feature", "behavior_change"}
        assert config["schema_version"] == "1.4"
        assert manifest.interface_identity.endswith("cli-0.25.0")
        expected.add("task-factory/" + manifest.task_id)
        ftp = json.loads((package / "tests/fail_to_pass.json").read_text())
        ptp = json.loads((package / "tests/pass_to_pass.json").read_text())
        assert ftp and ptp and len(ftp) == len(set(ftp)) and len(ptp) == len(set(ptp))
        assert not set(ftp) & set(ptp)
        rows.append({"task_id": manifest.task_id, "fail_to_pass": len(ftp), "pass_to_pass": len(ptp)})
    for agent, reward in (("nop", 0.0), ("oracle", 1.0)):
        audit = inspect_job(args.campaign / "harbor/jobs" / agent, expected, reward, harbor_version="0.25.0")
        assert audit["status"] == "passed", f"raw {agent} trials failed independent inspection"
    shutil.copytree(args.campaign / "packages", destination / "tasks")
    evidence = destination / "evidence"
    evidence.mkdir()
    write_json(evidence / "campaign-state.json", state)
    shutil.copy2(args.campaign / "manifest.json", evidence / "campaign-manifest.json")
    shutil.copytree(args.campaign / "harbor", evidence / "harbor")
    # These are exact report/case bytes, including every failed attempt and repair.
    observation_count = 0
    variants = 0
    families = set()
    for name, task in state["tasks"].items():
        for attempt in task["attempts"]:
            directory = Path(attempt["directory"])
            target = evidence / "attempts" / name / f"attempt-{attempt['number']}"
            target.mkdir(parents=True)
            for filename in ("validation.json", "factory.json", "diagnosis.json"):
                if (directory / filename).is_file():
                    shutil.copy2(directory / filename, target / filename)
            case = directory / "construction/case"
            if case.is_dir():
                shutil.copytree(case, target / "case")
            if attempt is task["attempts"][-1]:
                report = json.loads(Path(attempt["report"]).read_text())
                assert report["validation"]["decision"] == "accepted"
                observation_count += len(report["executions"])
                final_case = Path(attempt["generation"]["case"])
                contract = json.loads((final_case / "contract.json").read_text())
                families.add(contract["family"])
                variants += len(list((final_case / "variants").glob("*.patch")))
    # Contracts may use the same broad category for distinct conversion APIs.
    # Preserve those authored labels; the original proposal families are audited
    # separately rather than silently rewriting accepted contracts.
    proposals = json.loads(Path("submission/task-proposals.json").read_text())["tasks"]
    assert len(proposals) == 5 and len({item["family"] for item in proposals}) == 5
    for package in (destination / "tasks").iterdir():
        check_package(package)
    summary = {"team": "PixelTrendAnalytics", "leader": "Muthukumar Arunachalam",
               "repository": URL, "base_commit": COMMIT, "harbor_version": "0.25.0",
               "tasks": rows, "contract_family_labels": sorted(families),
               "proposal_families": sorted(item["family"] for item in proposals),
               "final_campaign_model_calls": len(state["calls"]),
               "final_observations": observation_count, "fault_variants": variants,
               "harbor_trials": 10, "nop_reward": 0, "oracle_reward": 1,
               "estimated_usd": state["estimated_usd"], "status": "passed"}
    write_json(evidence / "summary.json", summary)
    checksums = {p.relative_to(destination).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in sorted(destination.rglob("*")) if p.is_file()}
    write_json(destination / "checksums.json", checksums)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
