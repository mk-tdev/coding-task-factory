"""Record an actual campaign process and observed checkpoints as asciicast v2.

No model output or environment variables are fabricated or added to the recording.
The optional player idle limit shortens waits; original event timestamps remain.
"""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import selectors
import shlex
import subprocess
import sys
import time

from task_factory.campaign import load_campaign
from task_factory.storage import StoreError


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--harbor", required=True)
    parser.add_argument("--recording", type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    command = [sys.executable, "-m", "task_factory", "campaign", "resume" if args.resume else "run", str(args.manifest),
               "--destination", str(args.destination), "--harbor", args.harbor]
    args.recording.parent.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    with args.recording.open("x") as recording:
        recording.write(json.dumps({"version": 2, "width": 120, "height": 32,
            "timestamp": int(time.time()), "title": "PixelTrendAnalytics: live task-factory campaign",
            "idle_time_limit": 2.0, "command": shlex.join(command), "env": {"TERM": "xterm-256color"}}) + "\n")
        def output(value):
            text = value.replace("\r\n", "\n").replace("\n", "\r\n")
            recording.write(json.dumps([round(time.monotonic() - started, 6), "o", text]) + "\n")
            recording.flush()
            print(value, end="", flush=True)
        output("PixelTrendAnalytics | Coding Task Factory\nActual live generation and validation. Player idle waits may be shortened.\n")
        output("$ " + shlex.join(command) + "\n")
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   stdin=subprocess.DEVNULL)
        previous = None
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            while process.poll() is None or selector.get_map():
                for key, _ in selector.select(1.0):
                    data = key.fileobj.read1(65536)
                    if data:
                        output(data.decode(errors="replace"))
                    else:
                        selector.unregister(key.fileobj)
                try:
                    state = load_campaign(args.destination)
                except StoreError:
                    continue
                snapshot = {"status": state["status"], "calls": len(state["calls"]),
                    "active_task": state.get("active_task"),
                    "last_call": [(c["stage"], c["status"]) for c in state["calls"][-1:]],
                    "tasks": {name: {"status": task["status"], "attempts": len(task["attempts"]),
                        "phase": task["attempts"][-1]["phase"] if task["attempts"] else "planned"}
                        for name, task in state["tasks"].items()}}
                if snapshot != previous:
                    output(f"\n[{time.monotonic()-started:.1f}s] {snapshot['status']} | calls={snapshot['calls']} | active={snapshot['active_task']}\n")
                    if snapshot["last_call"]:
                        output("Latest provider stage: " + str(snapshot["last_call"][0]) + "\n")
                    for name, task in snapshot["tasks"].items():
                        output(f"  {name}: {task['status']} | attempts={task['attempts']} | {task['phase']}\n")
                    previous = snapshot
        code = process.wait()
        output(f"\nCampaign process finished with exit code {code}.\n")
    args.recording.with_suffix(".metadata.json").write_text(json.dumps({"command": command,
        "exit_code": code, "elapsed_seconds": time.monotonic()-started,
        "ended_at": datetime.now(timezone.utc).isoformat()}, indent=2) + "\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
