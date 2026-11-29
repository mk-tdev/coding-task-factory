# Submission form copy

This is a prepared handoff, not a record of a submitted form. Portal field names
and exact limits were not supplied; shorten prose to fit the actual form.

## Team and project

- Team: PixelTrendAnalytics
- Team leader: Muthukumar Arunachalam
- Track: Coding Task Factory
- Project: Coding Task Factory
- Source repository: https://github.com/mk-tdev/coding-task-factory
- Technical explanation: https://github.com/mk-tdev/coding-task-factory/blob/main/docs/submission-runbook.md
- Research and failure history: https://github.com/mk-tdev/coding-task-factory/blob/main/research/18-click-submission-and-publication.md
- Editable organizer-template presentation: https://docs.google.com/presentation/d/1yf_Q5B4uPIftFpC01ZKhuRuEqAg9D52Ybbyx1T3YjNM/edit

## Short description

Coding Task Factory turns a pristine open-source repository into executable
feature tasks with auditable grading evidence. It separates public requirements,
reference implementation and independent test writing, then uses fresh isolated
containers to test the baseline, reference, feature removal, fault variants and a
different valid implementation. A bounded repair loop preserves failed attempts
and freezes the contract. Accepted tasks export to Harbor 0.25.0 with native
regression tests, fractional feature scoring and strict handling of crashes.

## Problem and contribution

A plausible task, patch and test suite can still be a poor benchmark. Tests may
reward an incomplete implementation, reject a different correct solution or miss
an existing regression. This project treats those questions as executable
acceptance gates and retains the source hashes, dispatch receipts, per-test
reports and repair lineage behind each decision. Its contribution is a working
evidence lifecycle and a native Click adapter, rather than a claim to have
invented synthetic coding tasks.

## Dataset and variation

Six independent feature tasks use Click 8.5.1 at pristine release commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, licensed BSD-3-Clause. Families cover
context ancestry, structured captured results, delimited typed collections,
compound durations, typed key/value pairs and ANSI-aware help tables. All start from the same base.
Original source and license notices remain in every task environment.

## Models and tools

Actual live proposal, construction, diagnosis and repair use Codex CLI 0.144.6
with gpt-5.6-sol. The runtime uses Python, Typer, Pydantic, pytest, uv, Docker,
Harbor 0.25.0 and GitHub Actions. The optional Responses API provider was not used
for the live submission dataset. Google Slides preserves the official template;
Poppler verifies exported pages; Pillow and ffmpeg render the actual terminal
recording. No web dashboard, multimodal generation or Claude usage is claimed.

## Evidence boundaries

The native default Click suite has 2,434 passing tests, 24 platform skips and one
expected failure. Its default configuration deselects 31,000 stress tests. Skips,
expected failures and deselected cases are not counted as passed tests. Execution
uses Python 3.12 Linux containers; it is not a full certification across every
Click-supported Python version or platform. The controls are empirical evidence,
not a proof of complete grading soundness or calibrated solving difficulty.
Subscription USD cost is unknown; token and call receipts are retained.

## Final links and metrics

The definitive downloadable assets and exact final metrics are listed in
[the submission index](README.md), the public release and `release/evidence/summary.json`.

## Final measured result

Six feature tasks across four Click subsystems; 114 isolated factory observations; 21 detected fault variants; twelve passing Harbor 0.25.0 nop/oracle trials. 82 logical model calls (38 original, 44 extension) including proposal and rejected attempts. Codex gpt-5.6-sol solved 18/18 agent trials.

191 factory tests pass in hosted CI. All six nop rewards are 0 and oracle rewards are 1. Downloadable assets are in the submission index and release v0.6.0.
