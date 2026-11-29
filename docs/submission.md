# Submission brief

**Team:** PixelTrendAnalytics  
**Leader:** Muthukumar Arunachalam  
**Project:** Coding Task Factory

Public source: https://github.com/mk-tdev/coding-task-factory  
Private complete evidence: https://github.com/mk-tdev/coding-task-factory-evidence  
Editable official-template deck: https://docs.google.com/presentation/d/1yf_Q5B4uPIftFpC01ZKhuRuEqAg9D52Ybbyx1T3YjNM/edit

## What it does

The factory generates repository-grounded coding tasks, tests their grading
quality in isolated containers and exports only accepted packages. It freezes a
behavioral contract, separates test writing from reference implementation,
challenges the tests with removals and fault variants, and checks a different
valid implementation. Immutable evidence links source, model receipts, execution
reports, acceptance decisions and exports. Bounded repairs preserve rejected
attempts and avoid silently repeating interrupted model calls.

## Submission target and interface

Version 0.6.0 supports the designated Click repository through its native pytest
suite. All submission tasks use pristine Click 8.5.1 at commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, BSD-3-Clause. Only tracked Git blobs
enter the snapshot. Its original default suite passes with 2,434 passing tests,
24 platform skips and one expected failure. Upstream configuration deselects
31,000 stress tests; those are not counted as passing.

Submission packages target **Harbor 0.25.0 / task schema 1.4**. They include
repository/commit/license metadata, native test inventories, reference patches,
pristine source verification and dependency setup. Regression failures veto
credit; otherwise the reward is the passed feature-test fraction. Infrastructure
failures produce no numeric reward. A separate verifier receives only declared
candidate source files.

The written guide requires five distinct feature tasks from one designated
repository and excludes bug fixes. This takes precedence in our submission over
the earlier session's broader bug-fix examples. The supplied mandatory 11-slide
template has been copied and filled with the actual implementation.

## Verification status

The published adapter commit passed **191 tests in hosted GitHub Actions**,
including Docker execution and actual Harbor 0.25.0 integration. The full fixture
demo and legacy Harbor 0.27.0 package checks also passed in that workflow:
https://github.com/mk-tdev/coding-task-factory/actions/runs/46257017292

Six feature tasks across four Click subsystems; 114 isolated factory observations; 21 detected fault variants; twelve passing Harbor 0.25.0 nop/oracle trials. 82 logical model calls (38 original, 44 extension) including proposal and rejected attempts. Codex gpt-5.6-sol solved 18/18 agent trials.
The [submission index](../submission/README.md) links the runnable packages, evidence, slides and recording. The [runbook](submission-runbook.md) gives exact reproduction commands.

Earlier appdirs/addict pilots and authored fixture runs are development evidence,
not the submission dataset. Research reports 12–16 preserve their exact
results, failures and repairs. The Responses API provider has not had a live pilot.

## Tools, accounting and limits

Python, Pydantic, Typer, pytest, uv, Docker and Harbor form the runtime. The live
workflow uses Codex CLI 0.144.6 with gpt-5.6-sol. Model proposals and all generation
stages have recorded dispatches, token receipts and artifact hashes. Subscription
USD cost is unknown, rather than reported as zero. The campaign limits logical
calls, elapsed time and repair cycles; a configured USD cap cannot establish an
actual charge when the provider supplies no price data.

The controls establish the observed behavior of this dataset. They do not prove
complete grading soundness or calibrated agent difficulty. Upstream source
inspection establishes absence of the proposed APIs at the inspected commits;
it does not establish absence from every issue, PR or unpublished idea.

## Submission handoff

Public source, the official-template slide deck, six verified task packages,
logs/metrics/failure history, a technical explanation and a recorded end-to-end
demonstration are prepared in the submission folder. The user handles portal
upload. Organizer acceptance has not occurred. The earlier session announced 6 December
2026; the supplied documents do not specify a precise cutoff/timezone or form
fields. Confirm those in the actual submission portal before uploading.
