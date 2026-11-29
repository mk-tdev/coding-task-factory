# Agent study

Real coding agents run through Harbor 0.25.0 on study copies of the packages:
the agent environment has network access to reach its model; the verifier keeps
`no-network`. The published packages are unchanged. Reproduce with
`scripts/agent_study.py` (see the script's docstring).

- `codex-initial`: Codex CLI with `gpt-5.6-sol`, 3 trials on five tasks. Its
  `write_table` trials used the earlier instruction text, which named hidden
  test functions; they are superseded but kept here.
- `codex-followup`: 3 trials each on `DelimitedList` and on `write_table` with
  the cleaned instruction.

Raw Harbor job directories are not published because agent setup copies local
model credentials into them. Per-trial rewards, test counts and token usage are
in each `study.json`.

`gpt-5.6-sol` also generated the tasks, so these numbers show the tasks are clear
and solvable; they are not an independent difficulty estimate.
