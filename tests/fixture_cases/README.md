# Private development task assets

These are authored checks and known answers for the two packaged fixture bases.
They establish factory plumbing outcomes, not autonomous task-generation quality
or organizer-repository results. `fixtures init` copies neither this directory
nor its contents into the materialized repository.

For each fixture:

- `contract.json` defines the new requirements and the exact base tree hash.
- `feature_checks.py` runs the private checks against `TASK_FACTORY_FIXTURE_REPO`.
- `reference.patch` applies to the original base.
- `alternative.patch` also applies to the original base.
- `removal.patch` applies after `reference.patch` and restores the baseline.
- `variants/*.patch` apply after `reference.patch` and introduce specific semantic
  errors without syntax errors.
- `requirement-test-map.json` maps behavioral IDs to feature/regression checks.
- `case.json` records variant lineage and the intended failed assertion.

The tests build each candidate in a fresh temporary directory. Baseline and
removal cases must fail the new feature checks; reference and alternative cases
must pass; all four preserve the baseline regression suite. Each incomplete
variant must fail its intended assertion. A changed-default variant is also
expected to break a legacy assertion.
