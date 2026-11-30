# Demo runbook

For the 3-minute video, follow [demo-video-script.md](demo-video-script.md). This runbook covers the terminal walkthrough.

## Prepare

Run from the source checkout with Docker available. The first image download and
Harbor environment setup can take longer than the demo itself.

```bash
uv sync --locked
uv run task-factory sandbox prepare --pull
uv venv .harbor-venv --python 3.12
uv pip install --python .harbor-venv/bin/python -r tools/harbor-requirements.txt
```

Choose new output directories. The exact local release evidence is in
`artifacts/final-demo` and `artifacts/final-harbor`; rerunning the commands below
creates independent evidence rather than overwriting those records.

```bash
uv run task-factory demo --destination artifacts/recording-demo
uv run task-factory verify-package \
  --tasks artifacts/recording-demo/tasks \
  --destination artifacts/recording-harbor \
  --harbor .harbor-venv/bin/harbor
```

The factory demo typically takes about a minute on the tested local machine;
Harbor then runs four independent trials. Record actual progress, or clearly label
an edited time lapse. Do not present stored output as a new live run.

## Four-minute narrative

1. **0:00–0:30 — Problem.** “A coding task can look convincing while its reference
   is broken or its tests reward an incomplete solution. We make each accepted
   task carry executable evidence.” Show the input base repository and contract.
2. **0:30–1:15 — Construction.** Run `demo`. Explain that this recording uses
   authored replay, not paid model calls. Open a `construction.json` ledger and
   show contract, reference, tests and controls. The test request contains the
   contract and original source without the reference implementation.
3. **1:15–2:15 — Validation.** Open `artifacts/recording-demo/report.md` and one
   saved per-task report. Show baseline regression pass / requirement failure,
   reference pass, feature removal failure, three detected variants, and a different
   passing implementation. Explain that timeouts and missing dependencies cannot
   stand in for behavioral failures.
4. **2:15–3:15 — Portability.** Open an exported `task.toml`, its artifact paths,
   the base Dockerfile, instructions, `solution/solve.sh` and `tests/test.sh`.
   Run the Harbor verification command and show the actual completed trial rewards:
   nop 0, oracle 1, no exceptions, separate verifier.
5. **3:15–4:00 — Reuse and limits.** Show the second repository's task and the same
   flow. Explain the live provider option and the explicit Python/unittest adapter
   boundary. End with the next evidence needed: real organizer repository,
   credential-backed generation trials, and the supplied submission interface.

## Demonstrate a negative control

The executable integration test replaces one alleged incorrect variant with a
correct alternative. Acceptance must reject it. Run this focused test in a separate
segment; do not alter the final demo evidence.

```bash
TASK_FACTORY_DOCKER_TESTS=1 uv run pytest -q \
  tests/test_sandbox_integration.py::test_cli_rejects_a_surviving_variant_and_keeps_its_evidence
```

For staleness, work on a fresh copy/run: change a bound source file and execute
`task-factory resume --run-id RUN_ID`. Show invalidated stages and an export refusal.
Do not use the release-evidence inputs for this demonstration.

## Claims to keep precise

- Replay is authored construction replay, with zero model calls and zero API cost.
- Two development tasks pass 36 factory observations and four Harbor trials.
- An integration test also exercises an ingested local repository under local-v1.
- Passing controls are evidence for these tasks and checks, not universal task
  quality or adversarial security.
- Live transport/schema/budget handling has mocked tests; successful paid model
  construction has not yet been demonstrated.
