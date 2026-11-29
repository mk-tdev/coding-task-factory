# Extending the collection and measuring real agents

Date: 29 November 2026. Base: Click 8.5.1, `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`.

## Why

Three of the original five tasks were `ParamType` subclasses in `types.py`.
Variation carries 20% of the judging weight, and no real coding agent had been run
against the packages. This round added tasks in other Click subsystems through
the pipeline itself, and measured agent performance with Harbor.

## Pipeline changes

| Change | Where |
| --- | --- |
| `campaign propose --avoid FILE --take N` sends the accepted tasks to the model, asks for other subsystems, drops and records invalid proposals instead of failing the batch | `src/task_factory/discovery.py` |
| Submission campaigns may build 1–5 tasks; the release audit requires at least 5 | `campaign.py`, `scripts/audit_release.py` |
| The exporter strips a repeated requirement ID and hidden test names ("Map to feature_checks.py::…") from solver-facing instructions. The five original instructions re-render byte-identically | `exporter.py` |
| Merge accepted extension tasks into a release, publishing every attempt | `scripts/extend_release.py` |
| Run Harbor agents on study copies (agent online, verifier offline) | `scripts/agent_study.py` |
| Static evidence dashboard | `scripts/build_dashboard.py`, `docs/dashboard.html` |

## Proposal and construction log

Model: Codex CLI 0.144.6, `gpt-5.6-sol`. 44 logical model calls in total.

| Step | Calls | Outcome |
| --- | --- | --- |
| Proposal batch 1 | 1 | Rejected: `shell_completion.get_completions` collides with an existing method name |
| Proposal batch 2 (after filtering change) | 1 | 5 valid proposals; reviewer skipped `click.spinner` (timing-dependent tests) |
| `click-extension` | 13 | Both tasks `needs_review`: diagnosis found a contradiction in each brief |
| `click-extension-revised` | 10 | `write_table` **accepted** (1 test repair); `verbosity_option` rejected at the inventory gate |
| `click-extension-verbosity-retry` | 9 | `verbosity_option` rejected after the 2-repair limit |
| `click-extension-hints` | 5 | `add_hint` `needs_review`: tests expected the handled exception in standalone mode |
| `click-extension-hints-revised` | 5 | Same assertion again despite the clarified brief; stopped |

Contract clarifications were single-clause edits, recorded in
`evidence/extensions/proposals/REVIEW.md` with the exact before/after briefs in
`configs/campaign-click-extension*.json`.

## What this shows

- The gates did their job. Contradictory briefs and tests asserting incidental
  output (help-text substrings, completion order, error wording) never reached a
  package. 1 of 3 attempted proposals became a task.
- Contract conflicts are caught but not resolved automatically. That is a
  deliberate design choice: the factory never rewrites a contract.
- Diagnosis has a limit. For `add_hint`, the clarified brief explicitly allowed
  `SystemExit` in standalone mode, yet diagnosis still classified the failing
  test as a contract conflict rather than a repairable test defect. Teaching
  diagnosis to prefer "test contradicts a clear clause" is the next improvement.
- Broad cross-subsystem features (`verbosity_option`) are harder for automatic
  test writing than self-contained APIs. Proposal ranking could weigh testability.

## Final collection

Six tasks across four Click subsystems: command runtime, testing harness, help
formatting and argument conversion. Harbor 0.25.0 lint, `nop` (0.0 × 6) and
`oracle` (1.0 × 6) pass on the combined collection. No original task was removed.

## Agent study

Harbor 0.25.0, Codex CLI agent with `gpt-5.6-sol`, 3 trials per task, agent online
and verifier offline (`scripts/agent_study.py`).

| Task | Solved | Mean reward | Input tokens per trial |
| --- | --- | --- | --- |
| Context.iter_contexts | 3/3 | 1.00 | 103k–185k |
| Result.to_dict | 3/3 | 1.00 | 88k–127k |
| DelimitedList | 3/3 | 1.00 | 187k–263k |
| KeyValue | 3/3 | 1.00 | 267k–369k |
| Duration | 3/3 | 1.00 | 261k–398k |
| HelpFormatter.write_table (cleaned instruction) | 3/3 | 1.00 | 112k–167k |
| HelpFormatter.write_table (original instruction, superseded) | 2/3 | 0.97 | 132k–186k |

No trial raised an exception or triggered a regression veto. The single
partial-credit trial (9 of 10 feature tests) shows fractional rewards working on
a real agent.

Interpretation: the tasks are unambiguous enough for a frontier agent to finish,
and token use tracks task size. They are not hard for this model, and because the
same model family generated them, this is not an independent difficulty estimate.
A second agent family (Claude Code via `CLAUDE_CODE_OAUTH_TOKEN`) is supported by
the script but was not run for this submission.
