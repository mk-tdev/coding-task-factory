"""Collect the recorded Click submission lineage, call receipts and raw artifacts."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil

from task_factory.campaign import load_campaign


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("campaign", type=Path)
    parser.add_argument("release", type=Path)
    args = parser.parse_args()
    state = load_campaign(args.campaign)
    assert state["status"] == "complete"
    store = Path(state["store"]) / "blobs"
    target = args.release / "evidence/history"
    target.mkdir(parents=True, exist_ok=False)
    queue = []
    def save(source, relative):
        output = target / relative
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, output)
        if output.suffix == ".json": queue.append(json.loads(output.read_text()))
    ledgers = sorted(Path("artifacts/click-final/attempts").glob("*/attempt-1/construction/construction.json"))
    for name in ("click-repair-delimited", "click-repair-key-value", "click-repair-delimited-final",
                 "click-repair-key-value-final", "click-retry-duration", "click-duration-final"):
        ledgers.append(Path("artifacts") / name / "construction/construction.json")
    calls = []
    for index, path in enumerate(ledgers):
        ledger = json.loads(path.read_text())
        save(path, Path(f"construction-{index:02d}.json"))
        calls.extend([{"ledger": path.as_posix(), **call} for call in ledger["calls"]
                      if call.get("receipt", {}).get("model_calls", 1) != 0])
        for report in path.parent.parent.glob("validation.json"):
            save(report, Path(f"attempt-{index:02d}/validation.json"))
        result = path.parent.parent / "result.json"
        if result.exists():
            value = json.loads(result.read_text())
            save(result, Path(f"attempt-{index:02d}/result.json"))
            if value.get("report"):
                save(Path(value["report"]), Path(f"attempt-{index:02d}/validation.json"))
        case = path.parent / "case"
        if case.is_dir(): shutil.copytree(case, target / f"attempt-{index:02d}/case")
    prior_calls = sum(json.loads(p.read_text())["model_calls"] for p in ledgers)
    assert prior_calls == len(calls)
    discovery = json.loads(Path("artifacts/click-proposals/discovery.json").read_text())
    save(Path("artifacts/click-proposals/discovery.json"), Path("proposal-discovery.json"))
    save(Path("artifacts/click-proposals/novelty-review.json"), Path("novelty-review.json"))
    save(Path("artifacts/click-pilot/submission-baseline.json"), Path("native-baseline.json"))
    save(Path("artifacts/click-final/state.json"), Path("initial-campaign-state.json"))
    save(Path("artifacts/click-submission/state.json"), Path("missing-image-campaign-state.json"))
    intermediate_calls = 0
    for name in ("click-release", "click-verified"):
        intermediate = load_campaign(Path("artifacts") / name)
        save(Path("artifacts") / name / "state.json", Path(name + "-state.json"))
        for attempt in intermediate["tasks"]["duration-parameter-type"]["attempts"]:
            if attempt.get("report"):
                save(Path(attempt["report"]), Path(name + "-duration") / f"attempt-{attempt['number']}.json")
        calls.extend(intermediate["calls"])
        intermediate_calls += len(intermediate["calls"])
    queue.append(state)
    # Preserve final retained/repaired construction ledgers without counting a
    # final campaign dispatch again: its durable call ledger is authoritative.
    for task_name, task in state["tasks"].items():
        for attempt in task["attempts"]:
            save(Path(attempt["generation"]["construction"]),
                 Path("final-lineage") / task_name / f"attempt-{attempt['number']}.json")
    calls.extend(state["calls"])
    calls.append({"stage": "proposals", **discovery})
    def references(value):
        if isinstance(value, dict):
            if {"sha256", "size_bytes"} <= value.keys(): yield value
            for child in value.values(): yield from references(child)
        elif isinstance(value, list):
            for child in value: yield from references(child)
    blobs = target / "blobs"
    blobs.mkdir()
    seen = set()
    while queue:
        value = queue.pop()
        for ref in references(value):
            sha = ref["sha256"]
            if sha in seen: continue
            assert len(sha) == 64 and all(c in "0123456789abcdef" for c in sha)
            seen.add(sha)
            data = (store / sha).read_bytes()
            assert hashlib.sha256(data).hexdigest() == sha and len(data) == ref["size_bytes"]
            (blobs / sha).write_bytes(data)
            try: queue.append(json.loads(data))
            except (ValueError, UnicodeError): pass
    usage = {}
    for call in calls:
        receipt_usage = (call.get("receipt") or {}).get("usage")
        if receipt_usage is None:
            events = call.get("diagnostics", {}).get("events")
            if events:
                completed = [e for e in map(json.loads, (store / events["sha256"]).read_text().splitlines())
                             if e.get("type") == "turn.completed"]
                if completed: receipt_usage = completed[-1].get("usage")
        for key, amount in (receipt_usage or {}).items():
            if isinstance(amount, int): usage[key] = usage.get(key, 0) + amount
    accounting = {"prior_construction_dispatches": prior_calls,
                  "intermediate_recovery_dispatches": intermediate_calls,
                  "final_campaign_dispatches": len(state["calls"]),
                  "proposal_dispatches": discovery["model_calls"],
                  "total_logical_dispatches": prior_calls + intermediate_calls + len(state["calls"]) + discovery["model_calls"],
                  "usage": usage, "estimated_usd": None,
                  "usage_note": "Receipt usage; completed Codex events recover usage for guard-rejected outputs. Reserved dispatches remain counted.",
                  "preserved_blobs": len(seen)}
    (target / "accounting.json").write_text(json.dumps(accounting, indent=2) + "\n")
    print(json.dumps(accounting, indent=2))


if __name__ == "__main__":
    main()
