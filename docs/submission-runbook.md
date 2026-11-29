# Click submission pipeline

Team: PixelTrendAnalytics. Leader: Muthukumar Arunachalam.

Source: https://github.com/mk-tdev/coding-task-factory

Full historical traces: https://github.com/mk-tdev/coding-task-factory-evidence
(private). Public submission packages and concise evidence belong under
`submission/`; earlier appdirs/addict pilots are development evidence.

## Target and setup

The designated target is Click 8.5.1 at the real release commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, licensed BSD-3-Clause.
The source tree digest is
`d1b0e07d55f21f08fa4549f5c67d00f5d297604a0870adce7c6adc21b1834b83`.
The dependency recipe pins the Python base image, less 668-1, pytest 9.0.2,
flit_core 3.11.0 and pytest's Linux dependencies.

```bash
uv sync --locked
uv run python scripts/prepare_click.py
uv venv .harbor025-venv --python 3.12
uv pip install --python .harbor025-venv/bin/python -r tools/harbor025-requirements.txt
codex login status
```

Preparation clones the release if needed, verifies the commit and pristine Git
state, builds the dependency image, and snapshots immutable Git blobs. Ignored and
untracked files cannot enter the snapshot. Every task uses the same original
snapshot independently; generated features are not accumulated onto its base.

The unchanged default upstream pytest suite produced 2,434 passed, 24 platform
skips and one expected failure. Its own configuration deselects 31,000 stress
cases. These counts are recorded explicitly; skipped/deselected cases are not
claimed as passing. Existing skip dispositions must remain unchanged for every
candidate, and feature checks cannot be skipped.

## Automated proposals and fresh construction

One recorded live proposal call produced the five briefs in
`submission/task-proposals.json`. They span context ancestry, structured test
results, delimited collections, duration conversion and typed key/value inputs.
Declared API definitions were absent from the pinned release and the inspected
current official main commit `08b803cf32ceb2ae6a772c62d5da42757a897d44`.
This source inspection supports API novelty, not a claim of globally novel ideas.

Generate a different proposal batch with one bounded, recorded call:

```bash
uv run task-factory campaign propose \
  --repository artifacts/click-pilot/retained-base \
  --codex-settings configs/codex.json --destination artifacts/new-proposals
```

Use the generated manifest for its batch, or use the frozen five proposed briefs
to reproduce this submission workflow with fresh model outputs:

```bash
uv run task-factory campaign run configs/campaign-click.json \
  --destination artifacts/click-submission --harbor .harbor025-venv/bin/harbor
uv run task-factory campaign show artifacts/click-submission
uv run task-factory campaign resume configs/campaign-click.json \
  --destination artifacts/click-submission --harbor .harbor025-venv/bin/harbor
```

The campaign has a shared 50-call ceiling, two repair cycles per task, a three-hour
deadline and 120-second observation timeouts. Proposal discovery is a separate
one-call operation. Contract, reference, tests and controls are new model stages;
this is distinct from the authored fixture replay. Tests receive the original
repository and contract without reference output. Codex subscription USD usage is
unknown; call/token/time receipts are retained.

The runner rejects bug-fix contracts for submission snapshots. Submission
campaigns build one to five tasks from one designated repository; the published collection must hold at least five. Every
candidate must pass the original execution-based gates; a diagnosis that reports
a contract contradiction stops for review. Unknown paid operations are not
automatically repeated.

## Extending the collection

A second proposal call can extend an accepted collection without repeating it.
The model receives the existing tasks, is steered toward other subsystems, and
invalid proposals are recorded and dropped:

```bash
uv run task-factory campaign propose \
  --repository artifacts/click-pilot/retained-base --codex-settings configs/codex.json \
  --avoid submission/task-proposals.json --take 2 --destination artifacts/new-proposals
uv run task-factory campaign run artifacts/new-proposals/campaign.json \
  --destination artifacts/click-extension --harbor .harbor025-venv/bin/harbor
```

Accepted tasks are merged with `scripts/extend_release.py`, which publishes every
attempt (accepted or not), re-verifies the combined collection with Harbor and
rewrites checksums. The 29 November extension, including three rejected
proposals and the reviewer decisions, is described in
[research/19](../research/19-extension-and-agent-study.md).

## Real-agent study

```bash
CODEX_FORCE_AUTH_JSON=1 uv run python scripts/agent_study.py submission/release/tasks \
  --agent codex --model gpt-5.6-sol --trials 3 --destination artifacts/agent-study/codex
# Claude Code: CLAUDE_CODE_OAUTH_TOKEN=... CLAUDE_FORCE_OAUTH=1 ... --agent claude-code --model claude-sonnet-5-5
uv run python scripts/build_dashboard.py submission/release \
  --study artifacts/agent-study/codex --output docs/dashboard.html
```

Study copies give the agent network access to its model while the verifier stays
offline; published packages are not modified.

## Native execution and export

Target setup and tests execute in Docker. Each observation gets an offline,
editable installation in a disposable virtual environment, using fixed build/test
dependencies from the image. The pytest adapter preserves native node IDs and
records setup, call and teardown failures. Temporary scripts can execute inside
the pytest container because the unchanged upstream pager tests require them.
The runner still has no network, host mounts or credentials, runs as UID 65532,
and constrains resources and output.

Native exports target Harbor **0.25.0**, task schema **1.4**, verified from the
installed public release. Legacy unittest exports continue to target 0.27.0.
Verification selects the exact version declared by the package manifest and
refuses mixed interfaces.

Each native task contains repository/commit/license metadata, the original BSD
license, a verified source manifest, a dependency-building Dockerfile, instructions,
reference patch, feature checks, and `fail_to_pass.json` / `pass_to_pass.json`.
Original platform skips are listed separately and cannot conceal new skipped
checks. Existing/new compatibility checks veto rewards when they fail. Otherwise,
reward is the fraction of passing fail-to-pass feature checks. An incomplete,
crashed or malformed execution cannot write a valid numeric reward.

Harbor runs the oracle and nop with separate verifier environments and explicit
handoff of only the allowed implementation files. Raw rewards, trial completion,
exceptions, inventories and unchanged package contents determine verification.

## Tests and real recording

```bash
TASK_FACTORY_DOCKER_TESTS=1 \
TASK_FACTORY_HARBOR025="$PWD/.harbor025-venv/bin/harbor" uv run pytest -q
uv run python scripts/record_campaign.py \
  --manifest configs/campaign-click.json --destination artifacts/click-submission \
  --harbor .harbor025-venv/bin/harbor --recording artifacts/click-submission.cast
```

Use a new destination; the recording command runs the campaign itself. It records
actual process output and observed atomic checkpoints in asciicast v2 format,
with original event timestamps and no environment/keystroke capture. Its idle
limit allows shortening waits during playback. A terminal recording and any
edited walkthrough must identify accelerated/shortened idle periods honestly.

Six feature tasks across four Click subsystems; 114 isolated factory observations; 21 detected fault variants; twelve passing Harbor 0.25.0 nop/oracle trials. 82 logical model calls (38 original, 44 extension) including proposal and rejected attempts. Codex gpt-5.6-sol solved 18/18 agent trials.
See [the final submission index](../submission/README.md) and its public evidence.

## Verify the published collection

The organizer's validation matrix runs directly on any task folder with the
Harbor 0.25 CLI (expected rewards: `nop` 0.0, `oracle` 1.0):

```bash
harbor run -p submission/release/tasks/click-duration-param-type -a nop    -k 1 -o jobs/nop    --no-delete -y
harbor run -p submission/release/tasks/click-duration-param-type -a oracle -k 1 -o jobs/oracle --no-delete -y
```

`environment/Dockerfile` copies `environment/repo/`, a byte-exact snapshot of the
tracked files at `base_commit` that `verify_base.py` hash-checks before install.
It does not clone at build time, so builds stay offline and reproducible. The
snapshot is identical to `git checkout cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
of `pallets/click` (`diff -r` with `.git` excluded shows no differences).

The wrapper below adds package-hash, lint and per-trial checks:

```bash
uv run python scripts/audit_release.py submission/release
uv run task-factory verify-package --tasks submission/release/tasks \
  --destination artifacts/reviewer-harbor --harbor .harbor025-venv/bin/harbor
```

The portable `configs/campaign-click.json` generates fresh tasks after source
preparation. Recovery manifests preserve exact historical paths and require the
corresponding archived artifacts; they are evidence, not a replacement for the
fresh-generation command. The native execution matrix is Python 3.12 on Linux.
It does not certify every Click-supported Python/platform or run the deselected
stress suite. No model credentials are required to verify the submitted packages.
