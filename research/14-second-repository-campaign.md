# Three live tasks on a second open-source repository

Historical manual-orchestration campaign. See [automated campaigns](15-automated-campaigns.md)
for the version 0.5.0 runner, automatic repairs and current verification.

29 November 2026, Asia/Singapore. Factory version 0.4.0. Source, generated tasks,
reports and packages remain local; no push, publication or Harbor upload occurred.

## Outcome

The second repository campaign produced **three accepted tasks in three distinct
behavioral families**, using the same factory and acceptance policy. Conversion
passed initially; lookup and freeze each needed one explicit, model-written test
repair. Both rejected attempts are preserved. These are human-briefed live tasks,
not evidence of autonomous candidate selection or unattended first-attempt success.

| Task | Kind | Original regression tests | Requirement tests | Incorrect variants | Final observations | Repair calls |
| --- | --- | --- | --- | --- | --- | --- |
| addict-get-path | New feature | 128 | 13 | 3 | 18 | 1 |
| addict-to-dict-deep-conversion | Bug fix | 128 | 8 | 4 | 20 | 0 |
| addict-recursive-container-freeze | Behavior change | 128 | 8 | 3 | 18 | 1 |

All nine L0–L8 gates pass for each final task. The final matrices contain **56
fresh-container observations** and detect **10 distinct incorrect variants** on
their intended mapped assertions. References and different valid implementations
pass both suites. Removing each implementation restores its base and re-exposes
the requirement gap. Repeated baseline/reference outcomes and test inventories
agree.

Harbor 0.27.0 lint returned no findings. All **six real Harbor trials** completed
without exceptions using separate verifier environments: every nop reward was
**0.0**, and every oracle reward was **1.0**. Package hashes stayed unchanged.

The full regression command passed **135 tests in 82.91 seconds**, with Docker
integration tests enabled:

```bash
TASK_FACTORY_DOCKER_TESTS=1 .venv/bin/python -m pytest -q
```

## Repository and task selection

Repository: [mewwts/addict](https://github.com/mewwts/addict), MIT license. Pinned
commit:
[`75284f9593dfb929cadd900aff9e35e7c7aec54b`](https://github.com/mewwts/addict/tree/75284f9593dfb929cadd900aff9e35e7c7aec54b).
The acquired checkout remains unchanged under `artifacts/upstream/addict`.

Starting source-tree digest:
`697ad7cde5e06fd959a18fc15168eb69162e0d5a63d45a443252de8b4dab7057`.
Snapshot: `artifacts/second-pilot/addict-base`. Upstream tests live at the repository
root and pass as 128 unittest cases. No project installers or dependencies were
needed; target code executed only in Docker/Harbor.

The human-authored briefs are included in `configs/campaign-addict.json`, alongside
the source pin, test layout and provider/budget settings. The tasks use the same
starting snapshot independently; their patches are not combined.

- **Nested lookup:** add get_path with literal key sequences, default/terminal
  identity, an empty-path rule, type validation and no autovivification/mutation.
- **Conversion:** recursively produce plain dictionaries through arbitrary finite
  dict/list/tuple structures, preserving shape and leaf identity while copying
  mutable containers.
- **Freeze propagation:** reach Dict values through nested lists/tuples, preserve
  existing-key updates and container identities, and restore new-key insertion
  through unfreeze.

Source review confirmed localized changes: lookup only adds get_path; conversion
only changes to_dict; freeze changes freeze and adds a private container helper.
No original methods were removed. Raw review hashes are saved in
`artifacts/second-pilot/source-review.json`.

## Failures and fixes

### Root-level unittest discovery

The adapter rejected `--test-directory .`, although unittest supports root-level
discovery. Ingestion, profiling and acceptance now permit that layout. Root-level
`test*.py` files remain protected from implementation edits, including tests inside
packages. A new Docker integration test verifies actual root discovery, and unit
coverage checks the source/test boundary.

The protection helper lives in repository.py. Validation now fingerprints that
module as an explicit dependency, so changes invalidate validation evidence. All
three final matrices were rerun after this fix, with **zero additional model
calls**, and new final packages were exported from those current reports.

### Lookup: invalid baseline failures and an identity assumption

The initial generated checks invoked an absent get_path method. Addict's dynamic
attribute behavior produced undeclared Dict/ChildDict-not-callable TypeErrors.
Acceptance rejected those as useful baseline gaps. The valid implementations also
failed a test that assumed the constructor retained its input list object, even
though the existing constructor recursively copies list containers.

A single live test repair added method-callability assertions before API-specific
checks, leaving old-API-only compatibility checks independent. Identity assertions
now refer to the terminal object actually stored after construction, with equality,
stored-object identity and non-mutation checks retained. Baseline gaps are ordinary
assertion failures; both valid implementations pass.

### Freeze: out-of-scope compatibility and weak observation timing

A compatibility check demanded deep plain-dictionary conversion inside nested
sequences, which the existing to_dict does not implement and this task explicitly
leaves unchanged. Both valid implementations correctly failed that incorrect
expectation. The repaired check asserts the real legacy type and identity.

Two variants also exposed coverage gaps:

- A list-only traversal variant passed its intended R1 test because that fixture
  did not place a tuple directly at the Dict-value boundary. The repaired R1 test
  adds that required boundary case while preserving the existing cases.
- A list-reversal variant reversed once during freeze and again during unfreeze,
  hiding the damage before the test's only assertions. The repaired test checks
  identities, order, contents and leaves after **each** operation, and also checks
  freezing and restored mutability.

One live test repair fixed these issues. Every contract, implementation patch,
alternative, removal patch, requirement mapping and variant file is byte-identical
to the rejected attempt. Only feature_checks.py changed. The retained variants now
fail their intended R1/R4 assertions. This strengthened the required checks rather
than changing implementation behavior to satisfy an incorrect test.

### General writer guidance

The test prompt now calls out absent-API guards, grounding compatibility in actual
base behavior, distinguishing stored-object identity from constructor-input
identity, and observing invariants after each mutating operation. Initial test
writing and repairs receive no reference implementation. Repair feedback includes
human diagnosis of semantic/control failures; repaired tests are not claimed to be
independent of that feedback.

## Usage and intervention record

Provider: authenticated Codex CLI 0.144.6, explicit model gpt-5.6-sol. Each task
initially used four independent structured turns. The two repairs used one turn
each, retaining committed parent artifacts. Total: **14 logical live turns**,
**265,926 input tokens**, **18,783 output tokens**. Dollar cost is **unknown**, not
zero; the subscription provider records no USD invoice. Model-call, time and
repair-cycle limits apply; the USD cap cannot meter subscription usage.

First-attempt acceptance was **1 of 3**. After human-diagnosed, bounded model test
repairs, acceptance was **3 of 3**. These tiny, selected results cannot estimate a
general success rate, grading completeness or model difficulty. No generated tests
or patches were manually edited in place, and no failed attempts were discarded.

Final validation/export stages are current. Conversion's immutable construction
record predates the test-prompt refinement and is marked stale for generator-code
reuse; its original model artifacts remain retained. Fresh validation independently
re-established acceptance of those exact artifacts. No claim is made that a later
prompt would regenerate identical model output.

## Local evidence

- Campaign summary: `artifacts/second-pilot/summary.json`.
- Source acquisition: `artifacts/second-pilot/acquisition.json`.
- Briefs and settings: `configs/campaign-addict.json`.
- Original/repair ledgers and reports: `artifacts/second-pilot/NAME/attempt-N`.
- Final per-task pointers: `artifacts/second-pilot/NAME/final.json`.
- Accepted dataset: `artifacts/second-pilot/tasks`.
- Harbor summary: `artifacts/second-pilot/harbor/summary.json` and `summary.md`.
- Raw Harbor jobs: `artifacts/second-pilot/harbor/jobs/nop` and `jobs/oracle`.
- Retained-artifact equality audit: `artifacts/second-pilot/repair-audit.json`.

Final runs and reports:

| Task | Run | Attempt report directory |
| --- | --- | --- |
| lookup | run-6ab0fae50c75436c8b99efc73f0ba0d8 | 143966b69971442ebc5fae0f406d5bfd |
| conversion | run-18772aa0286b4ecbb95ca80bae69f793 | 876079c5fe74464f9a024db1fc889f65 |
| freeze | run-b2ccd0d044844325b9ff4ea339210595 | 3da411e114064639ae336cf2ae981e69 |

Full JSON/Markdown reports are under `.factory/runs/RUN/attempts/DIRECTORY`.
Individual logs, provider outputs, request contexts, test outcomes, image/container
identities and policy hashes remain content-addressed in `.factory/blobs`.
Generated artifacts and upstream checkouts are Git-ignored.

## Reproduce

Clone the pinned source, then ingest it with root discovery:

```bash
uv run task-factory repos ingest artifacts/upstream/addict \
  --repository-id addict --test-directory . \
  --destination artifacts/new-campaign/addict-base
```

Use the saved briefs with `build`, selecting new output directories. Reproduce a
diagnosed test repair with `repair-tests` and the retained parent ledger; see
[the live-generation guide](../docs/live-generation.md). Model output may vary.
For the saved final dataset, run independent Harbor verification with:

```bash
uv run task-factory verify-package \
  --tasks artifacts/second-pilot/tasks \
  --destination artifacts/second-pilot/new-harbor-check \
  --harbor .harbor-venv/bin/harbor
```

The new campaign extends the earlier [appdirs pilot](13-live-open-source-pilot.md)
to a second repository and all three task kinds. Organizer-repository integration,
automatic candidate/repair selection, dependency/language adapters, difficulty
calibration and submission/publishing remain separate work.
