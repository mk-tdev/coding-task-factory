# Coding Task Factory

A CLI that turns a versioned repository and a behavioral contract into a coding
task, executes its quality controls, and exports a portable Harbor package.
The factory supports Python/unittest development cases and a native pytest
submission adapter for the designated Click repository.

The [submission bundle](submission/README.md) contains five verified Click tasks,
the official-template slides, an actual CLI demo recording and complete public
validation evidence. 96 factory observations detect 18 fault variants;
all ten Harbor 0.25.0 nop/oracle trials pass. The runtime passes 191 tests in hosted CI.

The default demo is an **authored replay**, with zero model calls. Live construction
supports the OpenAI Responses API or an authenticated Codex CLI. A recorded live
pilot on the real appdirs repository is described in [the pilot report](research/13-live-open-source-pilot.md).
Three more task families on addict are covered in [the second-repository campaign](research/14-second-repository-campaign.md).
The [fresh cross-repository run](research/16-fresh-cross-repository-campaign.md)
records new generation, failures found during review, and corrective work.
Replay evidence alone does not establish task-generation quality.

The supplied [submission guide and slide template](research/17-submission-requirements-and-slides.md)
require five tasks on Click, Zod or JsonCpp with Harbor 0.25.x. Version 0.6.0 adds
pristine Click ingestion, native pytest and Harbor 0.25.0. Earlier appdirs/addict
pilots and the Harbor 0.27.0 adapter remain separate development evidence.

## Run the complete local demo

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

## Verify the exports with Harbor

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
are future work. The current submission campaign targets five feature tasks on
the same pristine Click 8.5.1 commit. Final task, slide and recording results are
tracked in the [submission runbook](docs/submission-runbook.md).
