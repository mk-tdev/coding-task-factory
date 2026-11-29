# Live generation pilot on appdirs

Historical first-repository pilot. The [second-repository campaign](14-second-repository-campaign.md)
adds three task families and current version 0.4.0 verification.

29 November 2026, Asia/Singapore. Factory version 0.3.0. All code, acquired source,
packages and reports remain local. No push, publication or Harbor upload occurred.

## Result

A real live-generated task now passes the factory's local-v1 policy and real Harbor
verification on an open-source repository. The successful task fixes UNIX XDG
user-directory fallback handling in appdirs. Two rejected attempts were retained;
the successful lineage consists of four construction turns plus one explicit,
test-only repair turn. No fixture answers were used in the live calls.

| Check | Result |
| --- | --- |
| Factory regression suite, Docker enabled | **133 passed in 82.19 seconds** |
| Final task acceptance | L0–L8 all pass |
| Final fresh-container observations | **20** |
| Original regression tests | 3 |
| Independent requirement tests | 11 |
| Incorrect behavioral variants | 4, each compiled and detected on its intended requirement |
| Valid alternative | Both suites pass |
| Feature removal | Restores original base; requirement checks fail |
| Harbor 0.27.0 lint | No findings |
| Harbor nop reward | **0.0** |
| Harbor oracle reward | **1.0** |
| Harbor trial exceptions | None; separate verifier environments |
| Package integrity | Unchanged before/after Harbor verification |

The upstream regression suite is small and mostly smoke checks. Added behavioral
checks and controls strengthen evidence for this task; one successful task is not
a general estimate of generation success rate or model difficulty.

## Acquired repository and task

Repository: [ActiveState/appdirs](https://github.com/ActiveState/appdirs), MIT license.
Pinned upstream commit:
[`8734277956c1df3b85385e6b308e954910533884`](https://github.com/ActiveState/appdirs/tree/8734277956c1df3b85385e6b308e954910533884).

Starting normalized source-tree digest:
`e6b76c1b3bdbc75fab432dc8ad780cb698f6751fa9fbe58d295e5ae49e16f155`.

The upstream checkout remains unmodified under `artifacts/upstream/appdirs`.
Acquisition metadata is in `artifacts/live-pilot/acquisition.json`; the immutable
factory input is `artifacts/live-pilot/appdirs-base`.

The task affects user_data_dir, user_config_dir, user_cache_dir and user_state_dir.
Absolute matching XDG_*_HOME overrides are honored; missing, empty and relative
values fall back to the existing expanded-user defaults. Application/version
suffixes and macOS/Windows behavior remain compatible. Site-directory helpers and
unrelated source stay unchanged. This follows the published absolute-path and
empty-value rules. [XDG Base Directory Specification](https://specifications.freedesktop.org/basedir/latest/).

## Live provider and accounting

No API key was available. The installed Codex CLI was already authenticated, so
this slice added a provider using that login. CLI version: **0.144.6**. The revised
attempt and repair explicitly selected **gpt-5.6-sol**, verified in the available
CLI catalog. The initial attempt used the CLI default and records no explicit
model identifier; do not retrospectively assign one.

Each logical generation turn gets an empty temporary working directory, read-only
sandbox, strict output schema, ignored user configuration and disabled shell,
apps, plugins, web-search and multi-agent tools. Tool-operation events are rejected.
The factory does not read or copy credential files. Requests, responses, usage and
diagnostic event streams are preserved in the run store. The implementation uses
the documented noninteractive and structured-output CLI interface. [Codex noninteractive mode](https://developers.openai.com/codex/noninteractive).

| Attempt | New live turns | Input tokens | Output tokens | Outcome |
| --- | --- | --- | --- | --- |
| 1: full-file generation | 4 | 85,679 | 15,344 | Rejected: target test-ID format mismatch; review also found unrelated rewrites and solver-instruction contamination |
| 2: localized edits | 4 | 82,670 | 6,118 | Rejected: generated tests cleared HOME inconsistently |
| 3: test-only repair of attempt 2 | 1 | 23,008 | 3,034 | Accepted; same contract and implementation/control artifacts |

Total pilot usage: **9 logical live turns, 191,357 input tokens, 24,496 output
tokens**. The accepted task lineage uses **5** of those turns; the first four-turn
attempt is separate rejected evidence. CLI usage includes model processing context.
USD cost is **unknown**, not zero: the provider returns subscription token usage,
not a dollar invoice. Ledgers explicitly record `estimated_usd: null` and that the
USD cap cannot be enforced for this provider. Call/time/repair limits are enforced.
The Responses API provider retains its separate configured-rate USD accounting;
that direct API transport was not exercised by this pilot.

## Problems found and fixes

### Missing repository documentation

Profiling previously ignored `.rst` files, omitting this project's README and
changelog from construction context. The profiler now includes reStructuredText.

### Broad full-file rewrites

The initial reference replaced a 603-line module with 400 lines, stripping public
documentation and modifying unrelated helpers. Added exact localized edits as an
alternative to full-file responses. Old text must match exactly once; edits apply
sequentially in memory to declared existing files. Missing, ambiguous, no-op or
out-of-scope edits fail without modifying the input tree.

The revised reference uses **four exact edits**, producing 611 lines from 603.
AST/source review confirmed that only the four intended function definitions
changed and all existing docstrings were preserved. Reference output decreased
from **3,855 to 429 tokens**. The accepted alternative and four variants use the
same constrained patch boundary.

### Factory instructions in the solver contract

The initial brief mixed task behavior with requests for factory-generated
alternatives and variants. The contract repeated those in the solver output
instructions. The contract prompt now explicitly separates solver implementation
requirements from factory responsibilities; the revised brief contains only the
solver's task. The successful instruction asks for implementation changes only.

### Canonical test IDs versus method names

The first control writer returned `Class.test_method`; the engine compared it
only with `test_method` and rejected variants that had failed the intended
assertions. Acceptance now recognizes exact canonical IDs or bare method names,
while still requiring the target to belong to the intended requirement mapping.
An incorrect class prefix does not match. New generation schemas request a bare
method name to avoid ambiguity. Regression tests cover both valid representations
and rejection of the wrong class.

### Invalid generated HOME setup

The second test writer computed expected expanded paths before using
`mock.patch.dict(os.environ, ..., clear=True)`. Clearing HOME changed path expansion
for the numeric container UID. Consequently even correct reference and alternative
implementations failed. Acceptance rejected the task; no package was exported.

Added an explicit bounded `repair-tests` operation. It retains the exact committed
parent contract/reference/control outputs, gives a fresh writer only the original
repository, contract, previous tests and diagnostic feedback, and requires the same
requirement mapping and test IDs. Its ledger records parent identity and feedback.
A configured repair-cycle budget is mandatory. The general test prompt now also
instructs writers to control HOME consistently when clearing the environment.

One live repair call introduced deterministic HOME values and moved expected path
expansion inside the matching context. Review confirmed the behavioral cases and
assertions remained. Every case file except `feature_checks.py` is byte-identical
to attempt 2, including all patches, contract, mapping and control metadata. No
implementation, assertion or generated asset was manually patched to obtain a pass.

## Saved evidence

- First rejected attempt: `artifacts/live-pilot/attempt-1`; run
  `run-588a5077ff3e4d7395d82bfd23e0afbe`.
- Second rejected attempt: `artifacts/live-pilot/attempt-2`; run
  `run-f430b9d1392b4b09ab33b241d62ddf5b`.
- Accepted repaired attempt: `artifacts/live-pilot/attempt-3`; run
  `run-88cbb62582384340a8ba20cfb8f0e7f4`.
- Final factory report:
  `.factory/runs/run-88cbb62582384340a8ba20cfb8f0e7f4/attempts/5c86b2de56f64e5eb308b9534c3dc62f/report.json`
  and sibling `report.md`.
- Accepted package: `artifacts/live-pilot/attempt-3/task`.
- Harbor summary and raw trials: `artifacts/live-pilot/harbor/summary.json`,
  `summary.md`, and `jobs/nop`, `jobs/oracle`.
- Reference review: `artifacts/live-pilot/reference-review-2.json`.
- Per-attempt construction ledgers link to raw provider events and outputs in
  `.factory/blobs`; both failed attempts retain their reports.

The final runs and package hashes were re-audited, and no factory or Harbor
containers remained. Docker Desktop itself stays available. Generated artifacts
and acquired repositories are Git-ignored; publishing remains deferred.

## Reproduce and extend

See [live-generation instructions](../docs/live-generation.md) and the included
`configs/codex.json`, `configs/live-pilot.toml` and `configs/live-repair.toml`.
Use new destinations and retain failed attempts. A model may produce different
outputs on another run; the captured outputs and source hashes are the exact
reproduction record for this experiment.

Next evidence should come from more tasks and repositories, including the released
organizer inputs. Automatic repair selection, other language/dependency adapters,
model-difficulty calibration, organizer template/deck/video and publishing remain
separate work. This pilot establishes a successful human-diagnosed, model-repaired
live task, not unattended first-attempt success.
