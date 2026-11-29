# Task catalogue

All six tasks start from pristine Click 8.5.1, commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, and each is applied to that commit
independently. Every task keeps the full native regression suite (2,434–2,437 tests
in `pass_to_pass.json`) and scores 0.0 on `nop` and 1.0 on `oracle` in Harbor 0.25.0.
The [evidence dashboard](dashboard.html) shows the same data per task.

| Task | Area of Click | Files a solver edits | Feature tests | Reference patch (changed lines) | Fault variants caught |
| --- | --- | --- | --- | --- | --- |
| [`click-context-iter-contexts`](../submission/release/tasks/click-context-iter-contexts/instruction.md) | Command runtime (`Context`) | `core.py` | 9 | 22 lines | 3 |
| [`click-helpformatter-write-table`](../submission/release/tasks/click-helpformatter-write-table/instruction.md) | Help formatting (`HelpFormatter`) | `formatting.py` | 10 | 51 lines | 3 |
| [`click-result-to-dict`](../submission/release/tasks/click-result-to-dict/instruction.md) | Testing harness (`CliRunner` / `Result`) | `testing.py` | 9 | 20 lines | 4 |
| [`click-delimited-list-param-type`](../submission/release/tasks/click-delimited-list-param-type/instruction.md) | Argument conversion: collections | `types.py`, `__init__.py` | 17 | 64 lines | 4 |
| [`click-key-value-param-type`](../submission/release/tasks/click-key-value-param-type/instruction.md) | Argument conversion: composite pairs | `types.py`, `__init__.py` | 14 | 98 lines | 3 |
| [`click-duration-param-type`](../submission/release/tasks/click-duration-param-type/instruction.md) | Argument conversion: grammar parsing | `types.py`, `__init__.py` | 17 | 143 lines | 4 |

## How the tasks differ

The organizer guide requires tasks that differ in behaviour, rules or
interactions. The six tasks touch four separate Click subsystems, and three of
them live outside argument conversion entirely. The
three parameter types share a base class (`ParamType`), which is where most real
Click feature requests land, but each one exercises a different part of Click:

| | DelimitedList | KeyValue | Duration |
| --- | --- | --- | --- |
| Core rule | Split one token into *N* typed items | Split one token at the *first* separator into exactly 2 typed parts | Parse a unit grammar (`1h30m250ms`) and sum it |
| Composition | Wraps an arbitrary inner type via `convert_type` | Wraps *two* inner types, reported in nested `to_info_dict` | No inner type; owns its own numeric semantics |
| Click interaction under test | Environment variables: must **not** override `split_envvar_value` | Composite arity, so `nargs` and `multiple` stay single-token | Prompt pipeline idempotency (re-converting converted values) |
| Hard edge cases | Empty fields after stripping, sequence input | Separator inside value, empty key vs empty value | Signs, overflow and non-finite values, `ms` before `m` |
| Output type | `tuple` | 2-tuple of typed values | `timedelta` or `float` by mode |

The other three tasks test different skills:

- **Context ancestry** is about object identity and snapshot semantics. Parent
  links captured at call time must not track later mutation, and subclass
  instances must come back unchanged.
- **HelpFormatter.write_table** is about layout: ANSI-aware column widths,
  wrapping only the last column, consuming one-shot iterables exactly once, and
  validating the whole table before writing anything.
- **Result.to_dict** is about faithfully reusing the existing decoding rules
  (charset, replacement, CRLF→LF), keeping bytes exact, and returning
  independent dictionaries.

## What "verified" means for each task

Every accepted task passed these checks in fresh, offline containers before
export:

1. Baseline: the new feature tests fail and the existing regression tests pass.
2. Reference: every test passes, repeated for stability.
3. Removal: deleting the feature makes the feature tests fail again.
4. Fault variants: 3–4 plausible but wrong implementations (for example
   `split_on_last_separator`, `root_first_defaults_true`, `reuses_cached_dictionary`)
   must each fail at least one feature test.
5. Alternative implementation: a different, independently written correct
   solution must also pass, so the tests do not overfit the reference.

Per-task patches and verdicts are in
[`submission/release/evidence/attempts`](../submission/release/evidence/attempts).
KeyValue and write_table each needed one bounded repair attempt; the original
failures are kept next to the accepted attempts.

## How the sixth task was added

`write_table` came from an *extension* proposal run
(`task-factory campaign propose --avoid submission/task-proposals.json`), which
told the model about the existing five tasks and asked for different subsystems.
Of the five proposals, the top-ranked `click.spinner` was skipped by the reviewer
(its thread- and timing-dependent tests would be flaky on a 1-CPU verifier) and
three were built:

| Proposal | Outcome |
| --- | --- |
| `HelpFormatter.write_table` | Accepted after one contract clarification and one automatic test repair |
| `click.verbosity_option` | Rejected in 3 campaigns: tests kept asserting incidental help text and completion order |
| `ClickException.add_hint` | Stopped twice at `needs_review`: tests asserted the handled exception in standalone mode |

Every flawed attempt was stopped by the pipeline's own gates or diagnosis stage;
the only human steps were choosing which proposals to build and clarifying one
contradictory clause per brief. Rejected
attempts are published under
[`evidence/extensions`](../submission/release/evidence/extensions), and the
reviewer decisions are in
[`REVIEW.md`](../submission/release/evidence/extensions/proposals/REVIEW.md).
