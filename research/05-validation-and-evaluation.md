# Validation and evaluation design

The factory should admit a task only when its packaged reference passes, its untouched base fails for the expected requirement gap, relevant incomplete implementations are rejected, and trusted regression checks remain healthy. This is our proposed acceptance policy. The [19 November session](08-session-2026-11-19.md) announces 25% for working repeatability and 25% for validity and evidence; those rubric weights do not prescribe every gate or repetition count below.

At 14:24–16:03, the speaker describes the original repository working, the implemented version passing, and requirement-specific tests failing after the feature is removed. Our matrix is therefore: baseline regressions pass, baseline requirement checks fail; reference regressions and requirement checks pass; removal or undoing of required behavior makes the relevant checks fail again. For bug-fix tasks, reproduce the defect rather than a missing feature. The promised organizer matrix has not yet been supplied.

## Acceptance gates

| Gate | Required result | Evidence |
| --- | --- | --- |
| G0 Base health | Original build and regression checks pass | Runtime identity, command, exit status, test inventory |
| G1 Contract review | Every graded behavior is visible or supported by established conventions | Requirement-to-test map and resolved ambiguities |
| G2 Package validity | Correct files and configuration for the pinned interface | Schema validation and lint report |
| G3 Missing feature | Untouched base fails the new checks for expected reasons | Baseline assertions, not just a zero reward |
| G4 Reference correctness | Reference passes every required feature and regression check | Clean Oracle run and detailed test results |
| G5 Incomplete behavior | Valid, relevant incomplete variants fail the intended checks | Requirement-level variant outcomes |
| G6 Repeatability | Baseline/reference outcomes repeat in clean environments | At least two clean repetitions as an initial project policy |
| G7 Review and export | No unresolved material mismatch or leakage | Acceptance record tied to artifact hashes |

Model solver performance is diagnostic evidence after these gates. A low solve rate does not excuse an invalid task, and a high solve rate does not automatically invalidate a well-designed task.

Separately measure portability by running the same orchestration against another configured repository, and report behavioral diversity across generated tasks. These provide evidence for session expectations beyond per-task correctness; a task's validation matrix alone does not demonstrate a reusable factory.

## Feature and regression transitions

Use the same hidden feature suite against the base and candidate implementation. The complete feature suite must not pass on the base; tests specifically intended to expose each missing requirement should fail there where applicable. Existing-behavior assertions included in that suite can legitimately pass before implementation.

Trusted regression checks must pass on both base and reference. Prefer the full existing suite if it is feasible. If a subset is necessary, freeze it before testing solver patches, include nearby and broad smoke coverage, and report the limitation. Never select regressions based on which tests a candidate happens to pass.

An expected missing interface can cause an import or collection failure in a feature test, but pair it with explicit interface checks and later behavioral assertions. Missing unrelated dependencies or indiscriminate collection crashes should reject the package.

## Requirement-level test strength

Maintain a table for each task:

| Requirement | Relevant tests | Base behavior | Reference behavior | Incomplete variant |
| --- | --- | --- | --- | --- |
| R1 | Explicit test identifiers | Expected failure or documented existing support | Pass | Variant that omits R1 fails |
| R2 | Explicit test identifiers | Expected failure or documented existing support | Pass | Variant that mishandles R2 fails |
| C1 | Existing regression identifiers | Pass | Pass | A compatibility-breaking variant fails |

Suggested initial policy: create three to five meaningful incomplete variants per task and cover all its major new requirements. This is a budget choice, not a universal sufficiency threshold.

A variant counts as rejected by a behavioral check only if it reaches the relevant execution path and fails an appropriate assertion. Exclude syntax errors, irrelevant crashes, and equivalent variants from the denominator; report those exclusions. Review surviving variants because they may expose weak tests or may actually satisfy the contract.

`variant_rejection_rate = behaviorally_rejected_variants / valid_non_equivalent_variants`

Report the numerator and denominator alongside the rate. A perfect rate over three hand-selected variants is supporting evidence, not proof of complete grading.

## Avoid false rejection of valid solutions

For at least one showcase task, implement the feature another reasonable way and check that it passes. Also review whether assertions accidentally require private helper names, a particular algorithm, internal call order, exact incidental error text, or a single source-file arrangement.

Exact strings, internal symbols, and file paths are fair constraints only when the task contract or existing public compatibility requirements establish them. Strengthen the public contract when an exact API is genuinely required, instead of leaving the requirement implicit in tests.

## Clean candidate reconstruction

Recommended approach for separate verification:

1. Keep a trusted copy of the pinned base in the verifier image outside artifact restore paths, for example `/opt/baseline`.
2. Restore the submitted repository artifact at `/app/repo` and treat every byte as untrusted.
3. Derive the candidate changes against the trusted baseline. Include newly created files and deletions, not just tracked modifications.
4. Check only restrictions declared in the public contract, plus integrity restrictions needed to protect the grader.
5. Reconstruct a clean candidate workspace from the trusted baseline and accepted implementation changes.
6. Install or build using the pinned recipe, then run trusted tests supplied by the verifier.

Keep regression tests and hidden tests out of the restored source authority. Avoid importing grading helpers from candidate-controlled paths. Ignore or rebuild uploaded caches and binaries. Handle project configuration changes explicitly; legitimate feature work may require them, but a candidate must not silently disable test discovery or lint checks.

A patch-only submission is another option, but requiring the agent to export a patch becomes part of the visible task and introduces new-file and binary handling requirements. Transferring the edited source first is simpler for an initial prototype.

## Leakage and reward integrity

Inspect the agent image, not only its Dockerfile. Hidden tests, reference patches, answer-bearing comments, and upstream solution commits must not be accessible to the evaluated agent. Copy a clean source snapshot or remove inaccessible history in the packaged environment. Preserve ordinary existing tests because they are legitimate repository context.

Do not transfer candidate-written rewards or verifier logs as authoritative evidence. A hidden test suite placed outside the agent's view is useful, but arbitrary candidate code still runs during grading. Review suspicious successes and keep the sandbox boundary around the entire verifier execution.

Freeze the behavioral contract and grading revision before collecting reported solver results. If test repair follows a solver failure, version the task and rerun affected comparisons; do not selectively preserve favorable earlier outcomes.

## Distinguish failures from infrastructure problems

Current Harbor's error policy distinguishes agent budget exhaustion from sandbox, provider, harness, and verifier failures. Some agent-caused errors still have valid rewards, while infrastructure failures generally do not. Preserve `failure_cause`, `reward_valid`, and exception information rather than interpreting every missing success as an incorrect implementation. [Error classification](https://github.com/harbor-framework/harbor/blob/main/docs-mintlify/jobs/error-classification.mdx)

Our report should additionally capture test discovery and build status. A grader timeout is not automatically the model's fault; determine whether the candidate created pathological runtime or whether the grading budget was inadequate. Use a policy fixed before evaluation and retain ambiguous cases for review.

## Factory metrics

| Metric | Definition | Why it matters |
| --- | --- | --- |
| Acceptance yield | Accepted candidates divided by all generated candidates | Measures usable output rather than generation volume |
| Time to accepted task | End-to-end elapsed time, including rejected work | Captures actual throughput |
| Cost per accepted task | Total generation and validation cost divided by accepted count | Prevents hiding failed-candidate cost |
| Reference reliability | Successful clean reference runs over attempted reference runs | Detects packaging and environment fragility |
| Variant rejection | Rejected valid variants over all valid variants | Checks selected incomplete behaviors |
| Requirement coverage | Requirements with executable checks over total requirements | Exposes ungraded requirements |
| Regression coverage | Named full suite or explicitly listed subset | States the practical scope of compatibility evidence |

Keep diagnostic metrics separate from the binary task reward.

## Solver evaluation

Start with a small pilot using the same agent scaffold, comparable budgets, and recorded model identifiers. Use a stronger or differently configured system as a comparison when accessible. Three independent attempts per task is a reasonable initial budget choice.

Report first-attempt success separately from success in any of multiple attempts. With a small number of tasks, show per-task outcomes and raw counts rather than a precise-looking aggregate ranking. If repeats share a task, uncertainty analysis should respect that clustering.

For every run, retain task revision, model and agent versions, reasoning settings where supported, time/token limits, resolved configuration, runtime, measured cost, trajectory, build logs, test results, and failure classification. Count retries separately from independent attempts.

Review successful patches for incomplete behavior and failed patches for grader mistakes. The objective is an explanation of what the tasks measure, supported by execution evidence.
