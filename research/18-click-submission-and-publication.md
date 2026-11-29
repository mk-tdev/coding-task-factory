# Click submission adapter, recovery and publication

Date: 29 November 2026. Team: **PixelTrendAnalytics**. Leader: **Muthukumar Arunachalam**.

## Submission scope and source

The user authorized GitHub publication to `mk-tdev`, superseding the earlier
local-only instruction. We created the public
[coding-task-factory](https://github.com/mk-tdev/coding-task-factory) repository
and the private [complete evidence archive](https://github.com/mk-tdev/coding-task-factory-evidence).
The private archive preserves historical run journals, raw model artifacts and
failed attempts; concise submission evidence and runnable packages are public.

The written submission guide requires exactly five feature/behavior tasks from
one of Click, Zod or JsonCpp, and excludes bug fixes. This is more restrictive
than examples in the earlier session, so the submission uses feature tasks only.
The mandatory 11-slide organizer template was copied and filled, preserving its
branding and artwork. The editable deck is
[PixelTrendAnalytics — Coding Task Factory](https://docs.google.com/presentation/d/1yf_Q5B4uPIftFpC01ZKhuRuEqAg9D52Ybbyx1T3YjNM/edit).

The designated repository is [Pallets Click](https://github.com/pallets/click),
release **8.5.1**, pristine stable commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, BSD-3-Clause. The source-tree hash is
`d1b0e07d55f21f08fa4549f5c67d00f5d297604a0870adce7c6adc21b1834b83`.
Ingestion reads immutable Git blobs, rejects dirty tracked source, symlinks and
submodules, and excludes ignored/untracked files. Every task starts from this
same source; tasks are independent, not cumulative patches.

The untouched default native suite reports **2,434 passed, 24 platform skips,
one expected failure and 31,000 stress cases deselected**. The stress exclusion
comes from upstream's default pytest configuration. Skips, expected failures and
deselected cases are not counted as passing tests.

## Native execution and package interface

Version 0.6.0 adds a pytest adapter alongside the existing dependency-free
unittest fixtures. The runtime uses a pinned Python base digest, exact pytest and
build dependencies, `less` for the existing pager tests, and an offline editable
Click install inside a disposable environment. The target code executes in a
non-root Docker container with no network, a read-only root, no host mounts and
CPU, memory, PID, output and time bounds. Writable temporary mounts permit
execution for the native suite because its existing tests create shell scripts.

The driver reports native pytest IDs, complete selected inventories, individual
statuses and typed diagnostics. Original skip identities must stay unchanged;
feature checks cannot skip. The acceptance matrix repeats pristine/reference
runs and checks feature removal, a different valid implementation, and at least
three distinct compiled fault variants. Source and artifact changes invalidate
the corresponding evidence.

Submission packages target **Harbor 0.25.0**, whose actual installed task schema
is **1.4**. The earlier 0.27.0 fixture adapter is separate development evidence.
The exporter includes exact repository/commit/license metadata, source hashes,
native fail-to-pass/pass-to-pass inventories, reference patches and dependency
setup. The separate verifier receives only declared implementation files. It
runs the untouched original tests before feature scoring. Any original-test
failure vetoes credit; otherwise the score is the passing feature-test fraction.
Collection crashes, missing reports and invalid inventories write no numeric
reward.

Harbor 0.25 computes `reward_valid` as a property but does not serialize it in
trial JSON. Verification therefore checks actual completion, verifier timing,
separate-environment mode, absence of exceptions/step errors, and exact numeric
rewards. An explicitly false validity field is still rejected. Tests cover these
conditions, including missing or unfinished verifier results.

## Fresh model proposals and variation

One actual Codex CLI call proposed five feature briefs from focused source
context. It used **78,121 input tokens and 2,023 output tokens**. The raw request,
response, token receipt and diagnostics are preserved. Subscription USD cost is
unknown, not zero. Codex CLI **0.144.6** with **gpt-5.6-sol** supplied the live
proposal and construction stages.

| Proposal | Public API | Behavior family |
| --- | --- | --- |
| Context ancestry | `Context.iter_contexts` | Ordered snapshot introspection without lifecycle effects |
| Structured results | `Result.to_dict` | Captured output, original objects and optional exact bytes |
| Delimited collection | `DelimitedList` | Typed tuple conversion, whitespace/empty policies and outer CLI composition |
| Duration conversion | `Duration` | Compound decimal units, signed policy, timedelta/seconds modes |
| Typed pair | `KeyValue` | First-separator split, typed keys/values and one-token composite composition |

All five API definitions were absent from both the pinned release and the full
Python source of inspected upstream main commit
`08b803cf32ceb2ae6a772c62d5da42757a897d44`. This is source-level absence evidence,
not a claim about every issue, pull request or unpublished idea. Task difficulty
has not been calibrated against a held-out solving agent.

## Observed failures and corrections

Environment preparation initially exposed a copied venv interpreter on a noexec
mount, native temporary script execution and the missing pager dependency.
Symlinked venv interpreters, native execution mounts and pinned `less` resolved
these issues before live model construction. Each failed baseline remains saved.

A first recorded campaign stopped with **zero model calls** because Docker's
moving local build tag had replaced an attestation manifest used as its image
identity. Preparation now disables build provenance for a stable local execution
manifest and retains an additional immutable image tag. A new pristine snapshot
was made; no checkpoint or image identity was silently overwritten.

The subsequent five-task fresh batch used **17 logical model dispatches**:

- Context ancestry and structured results passed their first acceptance attempts
  and all four initial Harbor nop/oracle trials.
- DelimitedList's feature and regression tests passed both implementations, but
  its mapping referenced nonexistent `tests/test_imports.py::test_import_star`.
  One deliberate fault also triggered pytest's `Failed` assertion exception from
  `pytest.raises`, which the adapter had not recognized as an assertion failure.
- Duration's first contract reused R4/R5 as compatibility IDs, so strict contract
  validation rejected it before implementation generation. A fresh attempt kept
  the same feature brief with globally unique R/C IDs explicitly requested.
- KeyValue's mapping referenced nonexistent
  `tests/test_info_dict.py::test_parameter`; its test also incorrectly expected
  exit code 2 from a caught `BadParameter` with `standalone_mode=False`. Existing
  Click reports exit code 1 in that mode. Both implementations failed only this
  incorrect new assertion; all native original tests passed.

The native assertion gate now accepts pytest `Failed` only for failed test
assertions; runtime errors and error dispositions do not qualify. Raw diagnostic
exception types are preserved. Tests distinguish these outcomes.

The first two test-repair calls exposed an overly broad guard: it froze every
mapping entry, preventing correction of an invalid original-test reference.
Those calls remain counted and their raw completed event traces are retained;
the rejected outputs were not silently applied. The corrected guard retains all
requirements and exact fault-target identities under their original requirement.
It allows compatibility mapping corrections, with the full acceptance matrix
still required afterward. Tests reject removed requirements, moved fault targets
and renamed control methods. Final constrained repairs preserve all original
feature method/class names and implementations. Both repaired tasks passed the
full acceptance matrix. No contract is weakened.

## Reward semantics demonstrated through real Harbor trials

Separate diagnostic copies of the context task use the unchanged accepted
verifier and intentionally wrong oracle candidates. They are explicitly marked
as diagnostic, excluded from the five submission tasks, and have no accepted
factory manifest. Real Harbor 0.25.0 results were:

| Candidate | Reward | Observation |
| --- | --- | --- |
| Partial ancestry ordering | 4/9 | Partial feature credit with healthy originals |
| Deliberately broken command path | 0 | Native original regression failure vetoes credit |
| Deliberate module import crash | null | No reward file; Harbor records the expected environment exception |

The original accepted package remained byte-for-byte unchanged. An earlier
`find_root` diagnostic did not fail the original tests and therefore received
feature-fraction credit; that probe was retained and replaced by a command-path
regression actually covered by the native suite. This illustrates that a
regression veto protects observed original tests, not every imaginable behavior.

## Automated checks and remaining interpretation limits

The published adapter commit passed **176 tests**, the full fixture demo and
legacy Harbor verification in
[hosted CI](https://github.com/mk-tdev/coding-task-factory/actions/runs/46252765619).
Additional assertion and repair-guard tests were added after the live failures.
Distribution builds include both native driver and scorer modules.

The demo is rendered from actual asciicast output with original timestamps.
Idle waits are shortened explicitly; there is no synthetic success output.
Native editable presentation shapes and diagrams preserve the organizer template.

The final collection and exact final metrics are recorded below after the
recovery campaign completes. Portal upload and organizer acceptance are separate
from artifact preparation. The supplied session announced 6 December 2026, but
its exact cutoff/timezone and final form fields were not supplied. No invented
portal status, deadline precision, charge or calibrated difficulty is claimed.

## Additional failures exposed during recovery

Duration's second generated attempt imported `math` during `import click`,
violating the existing light-import regression test. Its independent test also
miscomputed `2s1d3h4m` as 97,202 instead of 97,442 seconds. Click prompts can
convert an already converted value again; seconds-mode conversion needed an
explicit finite-float pass-through contract to preserve that pipeline. The
replacement brief retained all original features, clarified that public behavior
and import compatibility, and prohibited test-node names in the contract.

That replacement exposed a case-sensitive reference parser and a new test
incorrectly treating an uninstantiated ParamType class as a generic callable.
The alternate parser handled uppercase units, while both implementations
correctly retained Click's existing rejection of an uninstantiated ParamType.
These failures entered the final bounded campaign for separate test and
reference/control repair.

Hosted testing also exposed a mixed-unittest-subtest regression introduced while
adding native pytest assertion handling. A single canonical unittest record may
contain a legitimate AssertionError from one subtest and TypeError from another.
The existing control policy accepted that actual assertion evidence. Restoring
that behavior fixed the fixture path, with 10 targeted Docker checks passing.
Native `Failed` still requires a failed disposition, and runtime errors alone do
not qualify.

A scorer edge case was fixed before the final campaign: an original-test failure
could return zero before validating a malformed feature report. Both reports
now pass inventory/validity checks before any numeric reward can be written.
Tests cover a regression failure combined with a crash, missing check or skip.

The first multi-stage diagnosis stopped with stage `none` even though it correctly
identified two independent, repairable faults and confirmed the contract was
consistent. Diagnosis now selects the next useful stage rather than requiring
one step to cure every failure. A subsequent live run completed test repair,
then reference/control repair within exactly two cycles and accepted Duration.
The complete model sequence used two diagnosis calls and three construction calls.

Final baseline review exposed pytest's native disposition behavior: an uncaught
call-time exception is reported as a failed call, not necessarily an error. The
baseline-gap gate now inspects every failed/error diagnostic and accepts only
assertions or an explicitly declared narrow API gap. Undeclared RuntimeError,
ValueError and AttributeError do not establish a useful missing feature. This
revealed unguarded KeyValue access in baseline checks; the final campaign repairs
those checks to assert API presence before invocation, preserving the contract,
implementations, test IDs and fault targets.

## Final collected result

Five feature tasks; 96 isolated factory observations; 18 detected fault variants; ten passing Harbor 0.25.0 nop/oracle trials. 38 logical model calls including proposal and rejected attempts.

The final campaign completed under the stricter baseline policy. KeyValue used
one additional bounded test repair to assert the missing API before access.
Duration retained its successful two-cycle repair lineage. All accepted cases
were revalidated after policy changes. No original test, contract, reference or
fault target was weakened to obtain acceptance.

The runtime passed 191 tests in [hosted CI](https://github.com/mk-tdev/coding-task-factory/actions/runs/46257017292).
Full public receipts, requests, responses, raw diagnostic events, normalized
reports and historical failure cases are in `submission/release/evidence`. Their
checksum inventory is `submission/release/checksums.json`. Subscription USD
remains unknown. The user will perform the participant portal upload.
