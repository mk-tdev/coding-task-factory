# Fresh cross-repository campaign and corrective generation

29 November 2026, Asia/Singapore. Initial runner version 0.5.0; fixes in 0.5.1.
All code, packages, reports and Harbor jobs remain local. Generation uses the
existing authenticated hosted Codex service, rather than offline inference.

## Fresh initial campaign

The request was to generate a fully fresh batch across appdirs and addict, fix
failures and retain the evidence. `configs/campaign-both.json` was run into the
new `artifacts/fresh-campaign` destination. Every task started with a new contract,
reference, independent tests and controls request. No earlier pilot or campaign
task was used as a seed. Both repository snapshots remained pinned and unchanged.

```bash
.venv/bin/task-factory campaign run configs/campaign-both.json \
  --destination artifacts/fresh-campaign \
  --harbor /private/tmp/innodata-harbor-venv/bin/harbor
```

The initial batch used 19 logical provider calls and ended **incomplete**:

| Task | Initial outcome | Automatic repair | Review outcome |
| --- | --- | --- | --- |
| Appdirs XDG user homes | Rejected: removed `inspect.getargspec` in generated checks | Tests; accepted on attempt 2 | Retain |
| Addict `get_path` | Rejected: constructor input identity asserted instead of stored identity | Tests; accepted on attempt 2 | Replace: contract example has the same contradiction |
| Addict recursive `to_dict` | Construction stopped at test stage | No automatic retry of an uncertain call | New construction after provider fix |
| Addict recursive freeze | Accepted on attempt 1 | None | Retain |

The three technically accepted packages passed six Harbor trials with clean lint,
all nop rewards 0 and all oracle rewards 1. This does **not** make the original
lookup instruction correct. Its explicit review hold is recorded separately in
`artifacts/fresh-campaign/manual-review.json`; that package is excluded from the
reviewed result. Raw attempts, packages, model events and checkpoints are preserved.

## Issues found and fixes

### Successful reconnect treated as a failed generation

The conversion test call's retained CLI events contain a reconnect `error` notice
followed by a completed turn and token usage. The provider adapter previously
rejected every `error` event, including that transient notice. A regression test
reproduced the rejection before the fix.

The adapter now permits only recognized reconnect notices occurring before one
successful completion. It still requires exit 0, a structured output file, valid
usage, no failed turn, no terminal/late error and no tool operations. The receipt
records `recovered_error_events`. Tests also cover incomplete reconnects, terminal
errors, errors after completion, nonzero exit and a failed turn.

The already-failed call was not silently repeated or removed from accounting.
Conversion receives an explicit new construction in a separate follow-up campaign.
The underlying CLI can perform its own transport retries; model-call counts refer
to logical factory invocations, not the CLI's internal network requests.

### Contradictory constructor-identity example

The first lookup contract requires returning the object already stored in a Dict
and preserving the established constructor. Its first example instead expects a
list passed into `Dict(...)` to retain its identity. The constructor copies that
list. The initial tests followed this bad example and rejected both valid
implementations. Automatic test repair corrected the assertions but left the
frozen example unchanged, so human review blocked the exported task.

Contract generation guidance now explicitly distinguishes stored-object identity
from constructor-input identity and requires examples to agree with preserved
semantics. Diagnosis has a typed `requires_contract_revision` flag. When set, the
campaign stops that task for review even if the model also selects test repair.
A Docker regression covers this conflicting recommendation and verifies that no
repair or export occurs while another repository's task can complete.

This is a detection-dependent stop, not a general proof that all contract prose
is consistent. Tasks that pass without diagnosis still need instruction review.
No original contract or committed ledger was edited to force acceptance. The
replacement lookup starts from a new contract and all new dependent model outputs.

The test-writing guidance also warns against removed stdlib helpers when the
source repository supports older Python versions. The original appdirs repair
preserved mapped IDs and strengthened signature/default and filesystem checks.

## Explicit follow-up

`configs/campaign-fresh-followup.json` has a separate 16-call limit, two repair
cycles per task and a 5,400-second deadline. It retains only appdirs and freeze
artifacts generated during this request and revalidates them under the corrected
engine. Lookup and conversion are generated from scratch. It uses no task artifacts
from the older pilots. This is a new campaign, not a resume that changes a frozen
manifest, source fingerprint or budget.

```bash
.venv/bin/task-factory campaign run configs/campaign-fresh-followup.json \
  --destination artifacts/fresh-campaign-followup \
  --harbor /private/tmp/innodata-harbor-venv/bin/harbor
```

The follow-up consumed 10 calls and also ended **incomplete**. The new lookup
contract's first example obtains the expected list from the constructed Dict,
resolving the original contradiction. Its reference and tests passed, but an
alternative implementation incorrectly assumed `dict.__getitem__` bypasses a
subclass's `__missing__`. The tests rejected that alternative. Automatic diagnosis
selected controls with `requires_contract_revision=false`; one control repair
produced an accepted task while retaining the contract and tests.

Conversion's generated checks contained mismatched delimiters in one nested
dict/list/tuple literal. The driver reported a syntax discovery error, so the
campaign correctly stopped with **pending**, without treating the failure as
behavioral evidence or sending it through automatic semantic repair. The other
three packages passed their six Harbor trials.

An explicit `repair-tests` invocation used `configs/live-repair.toml`, whose
maximum is one call and one repair cycle. Its feedback named the syntax error and
required every mapped ID and assertion to stay intact. The new attempt at
`artifacts/fresh-conversion-syntax-repair` passed all acceptance gates. Inspection
of the generated diff confirmed that it only corrected/reformatted the malformed
literal and its corresponding expected value. Contract, reference, alternative,
variants and requirement mapping were retained unchanged.

The final collection manifest, `configs/campaign-fresh-final.json`, retains these
four reviewed outputs and runs fresh validation/export/Harbor checks into
`artifacts/fresh-campaign-final`. It is an evidence collection, not another claim
of four new generations. Every parent traces to fresh construction during this
request; no old pilot task is reused. Final measurements are recorded below.

## Implementation verification

The full Docker-enabled suite passed **157 tests in 233.25 seconds** before the
follow-up began. Its durable report is `artifacts/fresh-campaign-tests.xml`:

```bash
TASK_FACTORY_DOCKER_TESTS=1 .venv/bin/python -m pytest -q \
  --junitxml=artifacts/fresh-campaign-tests.xml
```

The seven added cases comprise six reconnect/terminal-failure scenarios and one
two-repository Docker scenario that blocks a conflicting contract. Existing
successful/failed repair, zero-call resume, stale output and budget tests continue
to pass. No acceptance gate was relaxed.

Local 0.5.1 source and wheel distributions were built and inspected. The wheel was
installed in an isolated temporary Python 3.12 environment; outside the checkout,
its diagnosis schema and completed four-task campaign audit both passed with zero
model calls. Source packaging excludes run data and machine-specific settings.
Both upstream Git worktrees stayed clean and no containers remained running.

## Final reviewed dataset

All four tasks passed L0–L8 in the final collection, using 76 fresh-container
acceptance observations. These are final validation counts, not a count of every
failed attempt or preflight container used during this experiment.

| Task | Original regressions | Requirement tests | Detected variants | Final observations |
| --- | --- | --- | --- | --- |
| appdirs-xdg-absolute-user-homes | 3 | 14 | 4 | 20 |
| addict-get-path-001 | 128 | 8 | 3 | 18 |
| addict-to-dict-deep-recursion | 128 | 11 | 3 | 18 |
| addict-freeze-nested-containers | 128 | 7 | 4 | 20 |

Every reference and different valid alternative passed, removal was detected, and
all 14 incorrect variants compiled and failed their intended behavioral assertion.
The final collection made no new model calls. Its artifacts derive only from
fresh tasks and explicit repairs produced during this request.

The collection finished **complete**. Harbor lint was clean and all **eight**
trials completed without exceptions in separate verifier environments: all four
nop rewards were 0.0 and all four oracle rewards 1.0. Package hashes stayed
unchanged. A completed `campaign resume` audited package identities, committed
reports and retained Harbor evidence, then returned complete with **zero new
model calls**.

## Generation accounting

The initial run used 19 logical calls, the follow-up 10, and explicit conversion
test repair one: **30 calls total**. This comprises 23 initial-construction stage
calls (including the interrupted conversion), four repair writers and three
diagnoses. The final collection uses retained artifacts and adds no model calls.

Observed usage is **614,790 input tokens** and **42,355 output tokens**. Twenty-nine
calls have normal usage receipts. For the initially rejected reconnect call, the
18,778 input and 1,959 output tokens come from its retained completed-turn event,
not a validated factory receipt; these are included once in the total. The call
stays reserved in its original ledger. These records are not billing statements
or a measurement of every internal transport retry.

Provider: Codex CLI 0.144.6, explicit gpt-5.6-sol. USD cost remains unknown under
subscription accounting. Limits were separate and explicit: 30 calls for the
initial run, 16 for the follow-up, one for manual test repair, and four reserved
for possible final-collection repairs (none used). No limit was changed through
resume. The reconnect parsing fix was regression-tested; subsequent live calls
did not emit reconnect notices, so it is not claimed as a second live reconnect
experiment.

## Local evidence

- Initial fresh batch and review hold: `artifacts/fresh-campaign`.
- Corrective generation and preserved pending conversion: `artifacts/fresh-campaign-followup`.
- Explicit syntax repair, full acceptance and export: `artifacts/fresh-conversion-syntax-repair`.
- Reviewed four-task collection: `artifacts/fresh-campaign-final`.
- Final task measurements: `artifacts/fresh-campaign-task-summary.json`.
- Combined final status and release checks: `artifacts/fresh-campaign-summary.json`.
- Detailed call accounting: `artifacts/fresh-campaign-accounting.json`.
- Docker-enabled test report: `artifacts/fresh-campaign-tests.xml`.
- Immutable provider/source/validation evidence: `.factory`.

This selected four-task dataset does not establish broad generation quality,
calibrated difficulty, adversarial grader isolation, or organizer compatibility.
Original repositories and publication status are unchanged.
