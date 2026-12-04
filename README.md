# Coding Task Factory

**Innodata AI Hackathon, Track 1 (Coding Task Factory). Team PixelTrendAnalytics.**

An automated pipeline that reads a pristine checkout of **pallets/click 8.5.1**
(commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`), proposes feature-development
tasks, writes a contract, reference patch and independent tests, attacks those
tests with fault variants, and exports only accepted tasks as **Harbor 0.25.0**
packages.

**[Watch the 3-minute demo](https://youtu.be/u4Z0p24rUGY)** · **[Live app](https://factory-gate-592877787845.asia-southeast1.run.app)** (wakes in about 90 s) · **[Demo hub](https://mk-tdev.github.io/coding-task-factory/)**

| Result | Value |
| --- | --- |
| Task packages | 6 Click feature tasks (4 subsystems) in [`submission/release/tasks`](submission/release/tasks) |
| Harbor 0.25.0 `nop` / `oracle` | reward 0.0 / 1.0 on all 6 (12 trials, no exceptions) |
| Mutation testing | 21 deliberately broken implementations, all detected |
| Isolated factory observations | 114 fresh-container runs |
| Real agent study | Codex `gpt-5.6-sol` solved 18/18 Harbor trials ([study](submission/release/evidence/agent-study)) |
| Regression suite per task | 2,434 native Click pytest tests (`pass_to_pass.json`) |
| Factory self-tests | Unit, Docker and Harbor integration tests in [hosted CI](.github/workflows/ci.yml) |

Start here: [submission index](submission/README.md) ·
[task catalogue](docs/tasks.md) · [evidence dashboard](docs/dashboard.html) · [technical explanation](docs/submission-runbook.md) ·
[architecture](docs/architecture.md).

## Judge quickstart: verify the six tasks with Harbor 0.25

Requirements: Docker running, Python 3.12, [uv](https://docs.astral.sh/uv/).
No model credentials are needed to verify packages.

```bash
git clone https://github.com/mk-tdev/coding-task-factory && cd coding-task-factory
uv venv .harbor025-venv --python 3.12
uv pip install --python .harbor025-venv/bin/python -r tools/harbor025-requirements.txt
export PATH="$PWD/.harbor025-venv/bin:$PATH"

# The organizer's validation matrix, run directly on each task:
for t in submission/release/tasks/*/; do
  harbor run -p "$t" -a nop    -k 1 -o "jobs/nop/$(basename "$t")"    --no-delete -y   # expect reward 0.0
  harbor run -p "$t" -a oracle -k 1 -o "jobs/oracle/$(basename "$t")" --no-delete -y   # expect reward 1.0
done
find jobs -name reward.txt -exec sh -c 'printf "%s  %s\n" "$(cat "$1")" "$1"' _ {} \;
```

The first build downloads pinned dependencies; the task containers themselves run
with no network. For a stricter check (package hashes, Harbor lint, separate
verifier environments and per-trial inspection), use the bundled wrapper:

```bash
uv sync --locked
uv run python scripts/audit_release.py submission/release
uv run task-factory verify-package --tasks submission/release/tasks \
  --destination artifacts/reviewer-harbor --harbor .harbor025-venv/bin/harbor
```

## Run heavy work on a cloud VM

Campaigns, Harbor runs and agent studies can run on a Google Compute Engine VM
with a live mission-control dashboard: see [docs/cloud-runner.md](docs/cloud-runner.md)
and `scripts/cloud.sh`.

## Regenerate tasks with the pipeline

Fresh generation uses an authenticated Codex CLI (`codex login`) and Docker:

```bash
uv sync --locked
uv run python scripts/prepare_click.py            # clone, verify commit, build base image
uv run task-factory campaign propose \            # one bounded model call: new briefs
  --repository artifacts/click-pilot/retained-base \
  --codex-settings configs/codex.json --destination artifacts/new-proposals
uv run task-factory campaign run configs/campaign-click.json \
  --destination artifacts/click-run --harbor .harbor025-venv/bin/harbor
```

See the [runbook](docs/submission-runbook.md) for budgets, resume and recording.

## Why the environment copies a snapshot instead of cloning

Each `environment/Dockerfile` copies `environment/repo/`, a byte-exact snapshot of
the tracked Git blobs at `base_commit`, and `verify_base.py` checks every file
against `base-manifest.json` before installing Click. This keeps builds offline,
reproducible and immune to upstream changes. The image also carries
`org.opencontainers.image.revision=<base_commit>`. To confirm the snapshot matches
upstream:

```bash
git clone https://github.com/pallets/click /tmp/click && cd /tmp/click
git checkout cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
diff -r . <path-to-task>/environment/repo --exclude=.git && echo identical
```

## Development history (earlier pilots)

Before the Click submission, the same factory was developed on authored fixtures and
on the appdirs and addict repositories with a Python/unittest adapter and Harbor
0.27.0. That material is development evidence, not part of the submission:
[live pilot](research/13-live-open-source-pilot.md),
[second repository](research/14-second-repository-campaign.md),
[fresh cross-repository run](research/16-fresh-cross-repository-campaign.md).
The default `demo` command below is an **authored replay** with zero model calls.

### Run the fixture demo

Requirements: Python 3.12+, [uv](https://docs.astral.sh/uv/), and a running Docker
Engine or Docker Desktop. Run from this source checkout; private demo cases live
in `tests/fixture_cases` and are intentionally absent from the wheel.

```bash
uv sync --locked
uv run task-factory doctor
uv run task-factory sandbox prepare --pull
uv run task-factory demo --destination artifacts/demo
```

Use a new destination for each attempt. The demo constructs and verifies two
behavioral tasks on different repository layouts, then exports accepted tasks:

| Repository | Task | Controls |
| --- | --- | --- |
| records-cli | Optional status filtering, AND composition, defaults and errors | Three incorrect variants, removal, alternative implementation |
| row-codec | Comma/tab delimiter support, quoting and validation | Three incorrect variants, removal, alternative implementation |

Each task gets 18 fresh-container observations: repeated baseline/reference
regressions and requirements, alternative/removal suites, and compilation plus
requirements for three variants. JSON and Markdown summaries appear under the
destination. Full logs and normalized reports are retained in `.factory`.

### Verify the fixture exports with Harbor (0.27.0)

The fixture-demo adapter pins **Harbor 0.27.0 / task schema 1.4**; the designated
Click submission uses **Harbor 0.25.0**. This section verifies development fixtures;
the [submission runbook](docs/submission-runbook.md) verifies the official Click packages.

```bash
uv venv .harbor-venv --python 3.12
uv pip install --python .harbor-venv/bin/python -r tools/harbor-requirements.txt
uv run task-factory verify-package \
  --tasks artifacts/demo/tasks \
  --destination artifacts/harbor-check \
  --harbor .harbor-venv/bin/harbor
```

This command checks package hashes, requires clean Harbor lint, runs `nop` and
`oracle` locally, and inspects every completed trial. Expected rewards are 0 and 1
respectively, with no exceptions and separate verifier environments. A successful
CLI exit alone cannot pass this check. No jobs are uploaded; telemetry is disabled
for these subprocesses. Results include `summary.json`, `summary.md`, and raw jobs.

Exports include the base repository, instructions, reference patch/solution,
requirement checks, pinned test inventories and a content manifest. Only declared
implementation files are transferred into the fresh verifier, whose original
regression files come from the base image. The environment image is pinned by
registry digest and must resolve locally to the image used during acceptance.

## Build one task

For a replay task, first materialize its base repository:

```bash
uv run task-factory fixtures init records-cli --destination artifacts/records-base
uv run task-factory build \
  --repository artifacts/records-base \
  --destination artifacts/records-task \
  --replay-case tests/fixture_cases/records-cli \
  --brief 'Reproduce the authored status-filtering development task'
```

`build` performs construction, acceptance and export. Rejected/pending tasks keep
their evidence and receive no export. `generate`, `evaluate` and `export` expose
these stages independently; see `task-factory COMMAND --help`.

## Bring a local repository and use live construction

```bash
uv run task-factory repos ingest /path/to/repository \
  --repository-id inventory --test-directory tests \
  --destination artifacts/inventory-base
uv run task-factory repos profile artifacts/inventory-base
```

Ingestion copies at most 256 files / 8 MiB, rejects symlinks and special files, and
excludes caches, Git metadata, local configuration and common secret-file names.
Profile extraction parses Python syntax without importing target code. Source
changes require a fresh snapshot. The supported regression command is explicitly
`python -m unittest discover -s DIRECTORY -v`; installers and build commands are
not supported by this adapter. Use `--test-directory .` for root-level unittest
files; discovered `test*.py` files stay outside the allowed change scope.
Add another adapter for other languages/runners.

For live construction, copy `configs/live.example.json` to a local settings file.
Replace the model placeholder and both zero price rates with the selected model
and its current input/output USD-per-million-token rates. Zero rates deliberately
fail validation. Set `OPENAI_API_KEY` in your shell; `.env` is not loaded by the CLI.

```bash
uv run task-factory build \
  --repository artifacts/inventory-base \
  --destination artifacts/inventory-task \
  --live-settings configs/live.local.json \
  --config configs/factory.toml \
  --brief 'Describe a useful, concrete extension to an existing public interface'
```

Live mode first requires healthy baseline regressions in Docker. Four provider
requests then construct the contract, reference, independent tests and behavioral
controls. The test-writing request receives the contract and base source, without
the reference implementation. Every response is validated against a strict schema.
The constructor supports edits to existing, newline-terminated Python source files;
regression files cannot be in the allowed change scope.

Responses API calls reserve estimated cost before dispatch. Calls, token usage, configured
rates, reservations, inputs and output hashes are recorded in `construction.json`.
Failed/unknown calls keep their reservation. Estimates use the supplied rates and
are not provider invoices. There are no hidden retries or automatic repair loops.
Failed candidates remain reviewable. Re-run with a revised brief or settings in a
new destination. For an existing Codex login, use `--codex-settings configs/codex.json`
instead of `--live-settings`; subscription dollar cost is recorded as unknown,
and only call/time limits can be enforced. See the [live-generation guide](docs/live-generation.md).

`repair-tests` supports an explicit, bounded test-only repair in a new attempt.
It retains the parent contract and implementation/control artifacts, gives the
writer the original source and previous tests without reference code, and requires
the same mapped test IDs. A repair cycle must be enabled in the configuration.

## Automate local batches

```bash
uv run task-factory campaign run configs/campaign-both.json \
  --destination artifacts/campaigns/both --harbor .harbor-venv/bin/harbor
uv run task-factory campaign show artifacts/campaigns/both
uv run task-factory campaign resume configs/campaign-both.json \
  --destination artifacts/campaigns/both --harbor .harbor-venv/bin/harbor
```

The runner shares call/time/cost budgets across tasks, checkpoints before model
dispatch, diagnoses eligible semantic failures, and performs bounded test,
reference or control repairs. Contracts stay fixed; failed attempts remain saved.
Resume audits unchanged inputs and completed evidence without repeating unknown
model calls. The included all-fresh manifest covers appdirs and addict snapshots.
See [campaign configuration and limits](docs/campaigns.md) and
[the automated live run](research/15-automated-campaigns.md).

## Evidence and acceptance

| Policy | Scope | Meaning |
| --- | --- | --- |
| fixture-v1, F0–F8 | Development fixture | Authored assets passed executable controls |
| local-v1, L0–L8 | Ingested repository task | A local Python/unittest task passed the same controls |
| organizer-v1 | Reserved organizer scope | Requires separate adaptation to the supplied interface |

The executable gates check identity, requirement-to-test mapping, stable test
inventories, healthy baseline regressions, a genuine baseline gap, passing
reference, successful removal control, three detected behavioral variants,
a different valid implementation, and repeatability. Narrow declared
TypeError/AttributeError API gaps may count on the baseline; missing dependencies
and discovery errors cannot. Empty/skipped suites, malformed reports, timeouts and
output overruns cannot become useful behavioral failures.

Every observation uses a new Docker container: non-root execution, no host mounts,
no network, read-only root filesystem, dropped capabilities, no-new-privileges,
and CPU/memory/PID/output/time limits. Target code never runs on the host. Docker
setup and cleanup are bounded; cleanup failures prevent success. Candidate code
and tests still execute in a shared Python process, so this is not a proof against
an adversarial implementation that attacks its grader.

Runs have content-addressed blobs and a hash-chained journal. Re-reading a run
rehashes its source inputs and invalidates stale stages and dependants. Export
requires the exact accepted, committed report and validated source/case trees.
Changing source, tests, configuration or bound implementation files blocks reuse.

```bash
uv run task-factory runs list
uv run task-factory runs show RUN_ID
uv run task-factory resume --run-id RUN_ID
uv run task-factory schema task-contract
```

`resume` audits evidence; it does not rerun work. `runs record` records existing
manual artifacts and cannot certify acceptance. Put the global `--store PATH`
option before the subcommand when choosing another store.

Exit codes: 0 successful/accepted, 3 rejected or failed package checks,
4 acceptance pending due to infrastructure, 1 setup/availability failure,
2 invalid arguments/contracts. Detailed gate outcomes live in the saved report.

## Development and handoff

```bash
uv run pytest -q
TASK_FACTORY_DOCKER_TESTS=1 uv run pytest -q
uv build
```

The first test command explicitly skips Docker integration tests. The second
requires Docker and exercises real isolation, cleanup, timeouts, reports, accepted
and rejected tasks, plus an ingested repository through construction and export.
The GitHub Actions workflow also runs the complete demo and Harbor verification.
The workflow runs on the public GitHub repository after each push.

See [the demo script](docs/demo.md), [submission brief](docs/submission.md),
[architecture](docs/architecture.md), [campaign automation](research/15-automated-campaigns.md),
and [fresh campaign results](research/16-fresh-cross-repository-campaign.md).
The original [implementation plan](research/09-implementation-plan.md) describes a
larger roadmap. Multi-language/dependency adapters, archive ingestion, contract
repairs, automatic candidate selection and calibrated model difficulty
are future work. The submission collection holds six feature tasks on
the same pristine Click 8.5.1 commit. Final task, slide and recording results are
tracked in the [submission runbook](docs/submission-runbook.md).
