"""Measure how real coding agents perform on the published Harbor tasks.

Published packages run fully offline. An installed agent needs network to reach its
model, so each task is copied into a study directory where the agent environment
uses public network while the verifier explicitly keeps ``no-network``. The
published packages are never modified. Results are written as JSON and Markdown.

Examples:
  # Codex using an existing `codex login` (no API key needed)
  CODEX_FORCE_AUTH_JSON=1 uv run python scripts/agent_study.py submission/release/tasks \
    --agent codex --model gpt-5.6-sol --trials 3 --destination artifacts/agent-study/codex

  # Claude Code using `claude setup-token` output
  CLAUDE_CODE_OAUTH_TOKEN=... CLAUDE_FORCE_OAUTH=1 uv run python scripts/agent_study.py \
    submission/release/tasks --agent claude-code --model claude-sonnet-5-5 \
    --trials 3 --destination artifacts/agent-study/claude
"""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tomllib


def study_copy(package: Path, target: Path):
    shutil.copytree(package, target)
    config = target / "task.toml"
    text = config.read_text()
    assert 'network_mode = "no-network"' in text, f"{package.name}: expected an offline package"
    text = text.replace('network_mode = "no-network"', 'network_mode = "public"', 1)
    text = text.replace("[verifier]\n", '[verifier]\nnetwork_mode = "no-network"\n', 1)
    config.write_text(text)
    parsed = tomllib.loads(text)
    assert parsed["verifier"]["network_mode"] == "no-network"
    return parsed["task"]["name"]


def read_trials(job_root: Path):
    rows = []
    for result in sorted(job_root.rglob("result.json")):
        trial = result.parent
        if not (trial / "config.json").is_file() or trial == job_root or (trial / "job.log").exists():
            continue
        data = json.loads(result.read_text())
        if "verifier_result" not in data and "exception_info" not in data:
            continue
        reward = ((data.get("verifier_result") or {}).get("rewards") or {}).get("reward")
        agent = data.get("agent_result") or {}
        requirements = trial / "verifier/requirements.json"
        passed = total = None
        if requirements.is_file():
            tests = json.loads(requirements.read_text())["tests"]
            total = len(tests)
            passed = sum(t["status"] == "passed" for t in tests)
        regression = trial / "verifier/regression.json"
        regression_ok = None
        if regression.is_file():
            body = json.loads(regression.read_text())
            regression_ok = all(t["status"] in {"passed", "skipped", "xfailed"} for t in body.get("tests", []))
        exception = (data.get("exception_info") or {}).get("exception_type")
        rows.append({"trial": trial.name, "task": data.get("task_name") or trial.name.split("__")[0],
                     "reward": reward, "feature_passed": passed, "feature_total": total,
                     "regressions_ok": regression_ok, "exception": exception,
                     "input_tokens": agent.get("n_input_tokens"), "output_tokens": agent.get("n_output_tokens"),
                     "cost_usd": agent.get("cost_usd")})
    return rows


def summarize(rows):
    tasks = {}
    for row in rows:
        tasks.setdefault(row["task"], []).append(row)
    summary = {}
    for task, items in sorted(tasks.items()):
        rewards = [r["reward"] for r in items if r["reward"] is not None]
        summary[task] = {"trials": len(items), "scored": len(rewards),
                         "solved": sum(r == 1.0 for r in rewards),
                         "mean_reward": round(sum(rewards) / len(rewards), 3) if rewards else None,
                         "exceptions": sum(r["exception"] is not None for r in items),
                         "regression_vetoes": sum(r["regressions_ok"] is False for r in items)}
    return summary


def markdown(meta, summary):
    lines = [f"# Agent study: {meta['agent']} / {meta['model']}", "",
             f"{meta['trials']} trial(s) per task, Harbor {meta['harbor_version']}. "
             "Reward is 1.0 when every feature test passes and regressions hold, "
             "the passing share of feature tests otherwise, and 0.0 on any regression.", "",
             "| Task | Solved | Mean reward | Exceptions | Regression vetoes |",
             "| --- | --- | --- | --- | --- |"]
    for task, row in summary.items():
        mean = "n/a" if row["mean_reward"] is None else f"{row['mean_reward']:.3f}"
        lines.append(f"| {task} | {row['solved']}/{row['scored']} | {mean} | {row['exceptions']} | {row['regression_vetoes']} |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("tasks", type=Path)
    parser.add_argument("--agent", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--concurrency", type=int, default=2)
    parser.add_argument("--harbor", default=".harbor025-venv/bin/harbor")
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--only", action="append", default=[], help="Restrict to these task directory names")
    args = parser.parse_args()
    assert not args.destination.exists(), "use a new destination"
    copies = args.destination / "tasks"
    copies.mkdir(parents=True)
    for package in sorted(p for p in args.tasks.iterdir() if p.is_dir()):
        if not args.only or package.name in args.only:
            study_copy(package, copies / package.name)
    version = subprocess.run([args.harbor, "--version"], capture_output=True, text=True, check=True).stdout.strip()
    env = dict(os.environ, HARBOR_TELEMETRY_DISABLED="1")
    jobs = args.destination / "jobs"
    command = [args.harbor, "run", "-p", str(copies), "-a", args.agent, "-m", args.model,
               "-k", str(args.trials), "-n", str(args.concurrency), "-o", str(jobs), "--no-delete", "-y"]
    with open(args.destination / "harbor.log", "w") as log:
        completed = subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT)
    rows = read_trials(jobs)
    meta = {"agent": args.agent, "model": args.model, "trials": args.trials, "harbor_version": version,
            "command": command[:-4] + ["-o", "jobs", "--no-delete", "-y"], "harbor_exit": completed.returncode}
    summary = summarize(rows)
    (args.destination / "study.json").write_text(json.dumps({"meta": meta, "summary": summary, "trials": rows},
                                                            indent=2, sort_keys=True) + "\n")
    (args.destination / "study.md").write_text(markdown(meta, summary))
    print(markdown(meta, summary))


if __name__ == "__main__":
    main()
