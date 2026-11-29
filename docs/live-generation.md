# Live generation on an open-source repository

For three additional task families and root-level unittest discovery on a second
repository, see [the addict campaign](../research/14-second-repository-campaign.md)
and `configs/campaign-addict.json`.

The real-repository pilot uses [ActiveState/appdirs](https://github.com/ActiveState/appdirs)
at commit `8734277956c1df3b85385e6b308e954910533884`. Its MIT license and unmodified
source remain in the local acquisition. The starting source-tree digest is
`e6b76c1b3bdbc75fab432dc8ad780cb698f6751fa9fbe58d295e5ae49e16f155`.

## Use an existing Codex login

The factory can invoke an installed, authenticated Codex CLI instead of requiring
an API key. This is live construction; it is distinct from fixture replay.

```bash
codex login status
uv run task-factory build \
  --repository artifacts/live-pilot/appdirs-base \
  --destination artifacts/live-pilot/new-attempt \
  --codex-settings configs/codex.json \
  --config configs/live-pilot.toml \
  --brief 'Describe only the behavior the task solver should implement'
```

Use a new destination. `configs/codex.json` explicitly selects the model used for
this pilot; edit it for a model supported by your own CLI account. The pilot budget
permits four logical generation turns and no automatic repair loop. Each stage
runs in a new empty temporary working directory with a read-only sandbox, user
configuration ignored, and shell, apps, plugins, web search and multi-agent tools
disabled. Unexpected tool-operation events are rejected. The model receives its
source context through stdin and returns structured JSON.

The adapter retains CLI reconnect notices and accepts a subsequent successful
completion only when the process exits cleanly, exactly one turn completes, its
structured output file and usage are present, and no terminal error, failed turn
or tool activity occurs. Recognized reconnect notices must precede completion;
their count is recorded as `recovered_error_events`. The factory does not add a
retry around a failed or ambiguous call. Such calls remain charged in the ledger.

The existing login remains in its normal credential location; the factory never
reads or copies authentication files. Generated code and tests execute only in
the Docker runner. Neither upstream changes nor task packages are pushed or
uploaded by these commands.

Codex returns token usage rather than a dollar-price receipt. The ledger therefore
records `estimated_usd: null`, `cost_accounting: subscription-unpriced` and
`usd_budget_enforced: false`. A configured USD cap cannot meter subscription usage;
the model-call and elapsed-time budgets still apply. Do not present this as free
API usage. Use the Responses API provider with explicit rates when USD accounting
is required.

## Localized construction edits

Reference and control writers can return exact edits:

```json
{
  "files": [],
  "edits": [
    {
      "path": "module.py",
      "old": "    value = old_expression",
      "new": "    value = new_expression"
    }
  ]
}
```

Each nonempty old string must match exactly once in its declared base. Repeated
edits to the same file apply sequentially in memory. The resolver preserves all
other text and never modifies the input snapshot. Ambiguous, missing, no-op and
out-of-scope edits fail. Full-file output remains available for compatibility, but
an implementation must choose files or edits, never both.

Alternatives apply to the original source; incorrect variants apply after the
reference. The factory converts these forms to the same constrained patches used
by sandbox acceptance. Tests still receive the base source and contract without
the reference, and they exercise public behavior rather than checking which edit
form was used.

## Read the result honestly

The construction ledger records requests, responses, usage and diagnostic event
streams. Acceptance reports record actual execution outcomes. A rejected attempt
remains saved and receives no export. After an implementation change, retain the
old attempt and start a new one; do not silently modify generated assets in place.

Check both executable evidence and task presentation. The first pilot exposed a
test-ID format mismatch, a broad full-file rewrite, and factory instructions leaking
into the solver-facing output contract. Fixing the pipeline and generating another
attempt preserves a useful account of what failed and what changed.

See [the live pilot research record](../research/13-live-open-source-pilot.md) for
final outcomes and artifact paths. The earlier replay record remains historical.

## Repair a diagnosed generated-test failure

Keep the rejected attempt unchanged and supply precise feedback. The command
retains the parent implementation and controls, makes one new test-writing call,
checks that mapped test IDs remain identical, runs the full acceptance matrix and
exports only if it passes.

```bash
uv run task-factory repair-tests \
  --repository artifacts/live-pilot/appdirs-base \
  --parent artifacts/live-pilot/attempt-2/construction/construction.json \
  --destination artifacts/live-pilot/new-repair \
  --codex-settings configs/codex.json \
  --config configs/live-repair.toml \
  --feedback 'Fix the diagnosed environment setup; preserve all test IDs, cases and behavioral assertions'
```

The supplied repair configuration allows one repair cycle and one model turn.
The ledger records parent identity, retained stages, feedback and prior usage.
This is an explicit repair operation, not an automatic loop that keeps retrying
until something passes. Acceptance still requires all controls to work.
