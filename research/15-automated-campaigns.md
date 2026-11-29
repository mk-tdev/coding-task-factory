# Automated local campaigns and bounded repair loops

29 November 2026, Asia/Singapore. Factory version 0.5.0. Everything is retained
locally; no source push, publication, scheduled job or Harbor upload occurred.
Model generation uses the existing authenticated hosted Codex service, not offline
inference.

## Implemented

The new `campaign run`, `campaign show` and `campaign resume` commands process
strict manifests across pinned local repository snapshots. The included normal
manifest, `configs/campaign-both.json`, contains one appdirs task and three addict
families, all requesting fresh initial construction.

The runner constructs, validates, diagnoses eligible failures, repairs the selected
stage, exports accepted packages and optionally runs dataset-level Harbor checks.
It is sequential, with one atomic checkpoint and one shared budget ledger.

| Capability | Behavior |
| --- | --- |
| Shared budgets | Calls, wall-clock deadline and configured-rate USD estimates are reserved across the entire batch; diagnoses count |
| Bounded repairs | Fixed contract; configurable lineage cap; no reset when retaining a repaired parent |
| Test repair | Retain implementations/controls; preserve requirement map and mapped IDs; independent context |
| Reference repair | Retain contract/tests; regenerate reference and relative controls |
| Control repair | Retain contract/reference/tests; cannot change expected baseline error exceptions |
| Safe stop | Ineligible infrastructure, identity, inventory or stability failures stop for review/pending; unknown/incomplete generation is not silently repeated |
| Resume | Check inputs/implementation/store identity; recover committed stages; audit completed packages/reports; no repeated unknown model requests |
| Outputs | Per-attempt evidence, diagnostic decisions, accepted dataset, Markdown report and raw Harbor jobs |

A diagnosis may choose no repair. No model is asked to rewrite a contract to make a
task pass. Every repaired task must pass the complete existing acceptance matrix.
These controls bound automation; they do not prove universal grading correctness.

## Live experiment and failures retained

The experiment used two fresh generations (appdirs XDG validation and addict deep
conversion) plus a clearly labeled retained failure from the earlier freeze task.
The retained task was included to exercise the automatic repair loop; it was not
presented as fresh model generation.

### First automated batch

`artifacts/automated-campaign` used an 18-call global cap and one repair cycle.
It consumed **10 logical live turns**: eight fresh construction turns, one
automatic diagnosis and one automatic test repair.

- Addict conversion passed initially and its Harbor baseline/reference checks passed.
- Appdirs passed behavioral controls but failed its test-map gate: generated
  references to original tests were module-qualified, while driver observations
  use canonical Class.method IDs. The runner correctly stopped this inventory
  mismatch without spending repair calls or exporting it.
- The retained freeze case was diagnosed and repaired automatically at the test
  stage. That fixed its incorrect conversion compatibility check and improved
  invariant checks, but one declared variant still missed its intended assertion.
  The runner stopped at its one-cycle cap and preserved the rejection.

The batch ended **incomplete**, with one accepted task and two rejected tasks. Its
checkpoint, all attempts, paid-call records and accepted subset remain unchanged.

### Factory fixes and recovery batch

TestMapping now normalizes standard module-qualified unittest names to the same
Class.method form emitted by the standalone driver. It retains the class name:
this is equivalent identifier normalization, not fuzzy matching or gate weakening.
Tests verify both qualified forms and distinct classes with identical method names.

The recovery manifest explicitly allowed two total lineage cycles. It retained the
committed outputs from the first batch, so appdirs and conversion needed **no
additional generation calls**. The original test source, reference and contract
were not manually edited to resolve the identifier mismatch.

The remaining freeze failure was diagnosed automatically as a control-target
problem. Its declared R1 mutant bypassed tuples only at the outer Dict-value
boundary, which its named R1 test did not exercise. A live control repair changed
the mutant so its intended mapped assertion actually detected it. The existing
contract, reference and tests remained retained. This consumed **two more turns**:
one diagnosis and one control writer.

`artifacts/automated-recovery` finished **complete** with all three tasks accepted:

| Task | Original regressions | Requirement tests | Variants | Final observations |
| --- | --- | --- | --- | --- |
| appdirs-xdg-user-home-absolute-paths | 3 | 13 | 5 | 22 |
| addict-recursive-to-dict | 128 | 8 | 4 | 20 |
| addict-recursive-container-freeze | 128 | 8 | 3 | 18 |

All nine gates passed per task. The final dataset has **60 fresh-container
observations** and **12 detected incorrect variants**. Harbor lint was clean;
all six trials completed without exceptions using separate verifier environments.
Every nop reward was **0.0** and every oracle reward **1.0**. Package hashes stayed
unchanged.

A completed-batch resume returned complete with the same **two recovery calls**;
it made **zero additional model calls**. It audited the retained packages and
committed execution evidence before returning.

## Accounting

Provider: Codex CLI 0.144.6, explicit gpt-5.6-sol. Across these two automation runs,
new usage was **12 logical live turns**, **251,478 input tokens** and **15,966 output
tokens**. The original retained freeze artifacts had pre-existing generation
history, which is linked in the lineage and excluded from this new-call total.

USD cost is unknown, not zero, because subscription usage has no dollar receipt.
Call/time/repair limits apply; the USD cap cannot meter this provider. Direct
Responses API mode retains configured-rate reservations and is supported but was
not exercised in this live automation experiment.

The recovery run was explicitly new because source and limits changed. It was not
a resume that reset or enlarged the original campaign's budget. No initial model
requests were repeated to recover the already committed artifacts.

## Verification coverage

The final full suite passed **150 tests in 170.13 seconds** with Docker enabled:

```bash
TASK_FACTORY_DOCKER_TESTS=1 .venv/bin/python -m pytest -q \
  --junitxml=artifacts/campaign-tests.xml
```

Version 0.5.0 source and wheel distributions were built locally. The wheel's
campaign schema and run/resume/show commands were checked in an isolated temporary
environment outside the source checkout. Source-archive inspection verified that
portable configuration/documentation is included and local evidence plus the
machine-specific recovery manifest are excluded.

Unit and integration coverage includes manifest uniqueness and source pins,
shared call/USD reservations, retained unknown charges, corrupted checkpoints,
changed-input/budget rejection, interrupted generation without repeat dispatch,
reference/control repair dependencies, immutable error allowances, and no reference
diagnostic text in independent test repair.

Real Docker campaign tests cover two repositories, a deliberate rejection,
automatic diagnosis/test repair, successful completion, a failed repair that stops
at the cap, zero-call resume and changed-package refusal. Those tests use recorded
transport responses and do not count as live generation evidence. The separate
experiment above supplies the actual live proof. Reference-stage repair was unit
verified; live runs exercised test- and control-stage repair.

The first end-to-end test caught a repair-lineage serialization error caused by a
variable shadowing the requested stage name. That was fixed before the live runs.
The live ID-format failure supplied the additional canonicalization regression.

## Evidence and reproduction

- Guide: [local campaigns](../docs/campaigns.md).
- All-fresh manifest: `configs/campaign-both.json`.
- Initial mixed smoke manifest: `configs/campaign-automation-smoke.json`.
- Portable recovery example: `configs/campaign-recovery-example.json`.
- Combined measured summary: `artifacts/campaign-automation-summary.json`.
- Original batch: `artifacts/automated-campaign/state.json`, `report.md` and `attempts`.
- Recovery: `artifacts/automated-recovery/state.json`, `report.md` and `attempts`.
- Final packages: `artifacts/automated-recovery/packages`.
- Final Harbor evidence: `artifacts/automated-recovery/harbor/summary.json`,
  `summary.md` and raw `jobs/nop`, `jobs/oracle`.

Each checkpoint is checksummed and atomically replaced under a writer lock. Model
requests/responses, reservations, receipts and diagnostics link to immutable run
store blobs. Attempt records point to the exact committed construction and
validation artifacts. Local acquisition and experiment directories remain
Git-ignored. The machine-specific recovery manifest is also excluded from source
publication; the portable example uses relative paths.

Run a fresh batch from the source checkout after installing Docker, provider and
pinned Harbor tools and creating the pinned repository snapshots:

```bash
uv run task-factory campaign run configs/campaign-both.json \
  --destination artifacts/campaigns/both \
  --harbor .harbor-venv/bin/harbor
```

Results depend on future model output. The checkpoint and captured outputs, not a
promise of identical generation, are the exact record of this experiment.
Automatic candidate discovery, contract repair, additional dependency/language
adapters, calibrated difficulty and organizer-specific integration remain future
work. Publishing stays deferred.
