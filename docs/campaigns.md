# Local campaigns and bounded automatic repairs

A campaign reads a strict JSON manifest, constructs tasks sequentially across local
repository snapshots, runs acceptance, diagnoses eligible failures, performs a
bounded stage repair, exports accepted packages and optionally verifies the dataset
with Harbor. It never pushes code or uploads jobs.

## Run, observe and resume

The included full manifest has one appdirs task and three addict task families.
It uses the pinned local snapshots created during the previous pilots. Paths in
manifests resolve relative to the manifest file, not the shell working directory.

```bash
uv run task-factory campaign run configs/campaign-both.json \
  --destination artifacts/campaigns/both \
  --harbor .harbor-venv/bin/harbor

uv run task-factory campaign show artifacts/campaigns/both

uv run task-factory campaign resume configs/campaign-both.json \
  --destination artifacts/campaigns/both \
  --harbor .harbor-venv/bin/harbor
```

Use a new output directory for a new campaign. `show` reads the latest atomic
checkpoint while the writer runs. `resume` requires unchanged manifest, settings,
repository snapshots, seed ledgers, implementation and run store. A completed
campaign is audited without making additional model calls. Changing budgets on
resume is rejected; create an explicitly new campaign instead.

Install/configure the provider and Docker before starting. Codex mode reuses the
normal CLI login. Responses API mode uses its existing explicit-rate settings and
OPENAI_API_KEY. For Harbor, use the pinned installation described in the README.
No source acquisition or dependency installers run automatically: ingest the
required local repositories first, and set their expected snapshot tree hashes.

## Manifest

Print the complete schema with `task-factory schema campaign`. The key fields are:

- `name`: campaign identifier.
- `provider`: `codex` or `openai`, with a local `provider_settings` JSON path.
- `repositories`: unique repository IDs, local snapshot paths and pinned tree hashes.
- `tasks`: unique task names, repository IDs and solver-facing briefs.
- `limits`: one shared model-call, elapsed-time and estimated USD budget, plus a
  per-task repair-cycle cap, validation retry cap and command timeout.
- `verify_harbor`: whether final local lint/nop/oracle verification is required.

`configs/campaign-both.json` is the normal all-fresh example. The smaller
`configs/campaign-automation-smoke.json` adds a clearly labeled `seed_parent` task.
A seed retains the committed parent outputs and validates them under the current
engine; it is not fresh model generation. It is useful for replaying a known
failure through automatic diagnosis and repair. Parent ledgers must be exact
committed construction records in the same run store, and their contracts must
match the pinned repository. Seed paths from the local pilots are not distributed
inside the wheel/source package.

The default repair cap is two cycles. Retaining a repaired seed preserves its
existing cycle usage; a new campaign does not reset that lineage counter.
`configs/campaign-recovery-example.json` shows replaying committed outputs from
the local automation experiment. It performs no fresh initial generation.

## Budgets

All tasks share the same durable provider ledger. Diagnosis turns count too.
Before dispatch, each logical provider call consumes a reservation in `state.json`.
Timeouts, invalid responses, disconnects and interrupted/unknown calls remain
counted. A candidate is not started unless four generation calls remain; a repair
is not started unless its required calls remain.

Each repair cycle uses a diagnosis turn, followed by:

| Selected stage | New construction turns | Retained artifacts |
| --- | --- | --- |
| Tests | 1 | Contract, reference, alternative and variants |
| Reference | 2: reference and controls | Contract and tests |
| Controls | 1 | Contract, reference and tests |
| None | 0 | Stop for review |

Reference repairs regenerate controls because variant patches are relative to the
reference. Contracts never change in the loop. Test repair preserves the exact
requirement mapping and mapped test IDs. Control repair cannot broaden/change
expected baseline error exceptions. Every repair receives a fresh full acceptance
matrix before any export.

The wall-clock deadline persists across resumes and includes downtime. The runner
stops starting work after it expires. Provider/test timeouts use remaining time;
Docker/CLI setup and cleanup retain their separately bounded control timeouts.
This is not a guarantee of exact termination at the deadline's millisecond.

Responses API USD limits use explicit configured rates and conservative pre-call
reservations, then recorded token usage. Codex subscription mode has no USD
receipt: cost stays unknown, and the USD cap cannot meter subscription usage.
Call/time/repair limits still apply. Counts are logical provider invocations, not
an assertion about an external CLI's internal HTTP behavior.

## Repair eligibility and independence

Only repeatable semantic rejections with healthy base regressions, correct input
identity and stable mapped inventories are eligible. Infrastructure failures,
flakiness, identity/inventory failures, incomplete construction and unavailable
environments stop for review/pending rather than spending model calls to conceal
them. A diagnosis may choose no repair when uncertain. A diagnosis that sets
`requires_contract_revision=true` stops that task as `needs_review`, even if it
also selects a repair stage. Contradictory examples require a new construction;
the loop cannot repair tests around an inconsistent frozen contract. This flag
depends on the diagnosis detecting the conflict and does not replace contract
review for tasks that pass without diagnosis. Failed repairs stop at the
configured cycle cap, and every failed attempt stays recorded.

The diagnostic model may inspect construction artifacts to decide which stage is
wrong. Its free-form prose is never forwarded to a test writer. Test writers get
the base repository, fixed contract, previous tests, behavioral target metadata and
sanitized observations. Diagnostic messages from reference/alternative/variant
executions are withheld so they cannot quote implementation code into that
context. Reference/controls writers receive the artifacts needed for their roles.

The acceptance gates remain unchanged. Automated test repair can improve required
coverage or correct mistaken compatibility expectations, but passing known controls
is not proof of complete grading or task quality. Keep campaign-level outcomes,
repair choices and limitations in any presentation of results.

## Checkpoints and failure handling

`state.json` is an atomic, checksummed checkpoint protected by a non-blocking writer
lock. It contains every task/attempt phase and shared call reservation. The existing
run store remains authoritative for immutable construction and execution evidence.
A report committed before interruption can be recovered without repeating model
calls. Interrupted validation can be retried up to its configured attempt cap.

An uncommitted/ambiguous model operation is never silently reissued on resume.
It becomes `needs_review`; other eligible tasks can continue within the budget.
Uncommitted/duplicate exports and interrupted Harbor jobs also require review
rather than guessing. Completed packages/reports and Harbor evidence are checked
before reuse; changed inputs or outputs fail closed.

The runner is sequential. This keeps one shared budget and checkpoint writer
simple and makes the repair lineage easy to inspect. It does not schedule future
runs, watch in the background or create hosted jobs.

## Outputs and exit codes

- `manifest.json`: normalized campaign manifest.
- `state.json`: durable task/call checkpoint and diagnosis decisions.
- `report.md`: compact task/status table.
- `attempts/TASK/attempt-N`: factory configuration, construction ledger, diagnosis
  linkage and validation report.
- `packages/TASK_ID`: accepted Harbor packages only.
- `harbor`: optional lint, nop/oracle jobs and per-trial evidence.

CLI exit 0 means the batch completed with every task accepted and requested Harbor
checks passed. Exit 3 means incomplete/rejected/review work remains; exit 4 means
the shared budget was exhausted. Setup or invalid-input errors use the existing
CLI error conventions. Accepted subsets remain available even if another task
fails. See the latest research record for the measured automation run.

The follow-up example `configs/campaign-fresh-followup.json` revalidates appdirs
and freeze outputs from `artifacts/fresh-campaign`, and generates new lookup and
conversion candidates from scratch. It requires that local campaign's committed
outputs and does not reuse older pilot tasks. It is a separate campaign with its
own explicit budget, rather than a resume that changes limits or source hashes.

`configs/campaign-fresh-final.json` collects the reviewed outputs after the
explicit conversion syntax repair. It retains all four parents, reruns acceptance
and verifies the dataset with Harbor. Its inputs must already exist locally.
See the [fresh campaign record](../research/16-fresh-cross-repository-campaign.md)
for the initial failures, repairs and provenance; this final collection is not
fresh initial generation itself.
