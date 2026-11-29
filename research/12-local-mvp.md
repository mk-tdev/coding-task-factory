# Local MVP implementation and verification

Historical pre-pilot snapshot. See [the live open-source pilot](13-live-open-source-pilot.md) for version 0.3.0, live generation, fixes and current verification.

29 November 2026, Asia/Singapore. Version 0.2.0. This is the current implementation
record; the foundation and sandbox notes describe earlier slices.

## Status

The local Python/unittest prototype now has a complete construction → acceptance
→ Harbor-export → Harbor-verification workflow. Publishing is deferred at the
user's request. The workspace still has no Git repository or configured remote.

The implementation is a bounded MVP of the larger implementation plan. It does
not yet establish generation quality on the organizer repositories or satisfy the
entire submission checklist.

## Added in this slice

| Component | Working behavior |
| --- | --- |
| Local repository adapter | Snapshot explicit source/test directory; reject symlinks/special files; cap 256 files / 8 MiB; exclude local caches and common secret-file names |
| Profiling | Parse Python interfaces and collect bounded source context without importing repository code |
| Construction | Four typed requests: contract, reference, independent tests and controls; deterministic patch/reversal construction |
| Replay | Reconstruct stage outputs from private fixture assets only for the exact development base; explicitly zero model calls |
| Live provider | Optional OpenAI Responses API, strict JSON Schema, baseline preflight, explicit model/rates, per-call reservations and token receipts; no automatic retries |
| Local acceptance | local-v1 / repository_task alongside fixture-v1 / development_fixture; stable inventories and source scopes enforced |
| Export | Reject stale/uncommitted/rejected evidence; pin the runtime image; create instructions, base context, reference and verifier assets with manifest |
| Harbor verification | Require CLI 0.27.0, clean lint, exact trial identities/rewards, completed trials without exceptions, separate verifier, unchanged packages |
| CLI | repos ingest/profile, generate, evaluate, export, build, demo and verify-package |
| Handoff | README, architecture, demo runbook, submission brief, wheel/source distribution and prepared GitHub Actions workflow |

The test-writing context receives the contract and original repository, without
the reference output. Controls receive both. This is context separation, not proof
that the same model's outputs are statistically independent.

## Verified results

The final full test command was:

```bash
TASK_FACTORY_DOCKER_TESTS=1 .venv/bin/python -m pytest -q
```

**115 passed in 72.43 seconds.** Docker tests were enabled, not skipped. Coverage
includes real isolation, cleanup, timeout/output limits, malformed/missing reports,
both fixture matrices, rejection of a surviving variant, and an ingested local
repository through recorded construction, local-v1 acceptance, export, package
integrity and stale-evidence refusal. The local-repository test uses recorded
development responses; it does not simulate a successful paid model pilot.

The saved complete demo was:

```bash
.venv/bin/task-factory demo --destination artifacts/final-demo
.venv/bin/task-factory verify-package \
  --tasks artifacts/final-demo/tasks \
  --destination artifacts/final-harbor \
  --harbor /private/tmp/innodata-harbor-venv/bin/harbor
```

| Task | Mode | Factory observations | Gates | Harbor nop | Harbor oracle |
| --- | --- | --- | --- | --- | --- |
| records-cli-extension | Authored replay | 18 | F0–F8 pass | 0 | 1 |
| row-codec-extension | Authored replay | 18 | F0–F8 pass | 0 | 1 |

Harbor lint returned an empty finding list. Both nop and oracle jobs completed two
trials with zero exceptions. Every trial reported a separate verifier environment
and valid rewards. The verification command checked that package files remained
unchanged. Model calls: **0**; model/API cost: **$0** for this demo.

### Local evidence locations

- Aggregate construction/acceptance results: `artifacts/final-demo/results.json`
  and `artifacts/final-demo/report.md`.
- Exported tasks: `artifacts/final-demo/tasks/records-cli-extension` and
  `artifacts/final-demo/tasks/row-codec-extension`.
- Construction ledgers: `artifacts/final-demo/construction/NAME/construction.json`.
- Harbor summary: `artifacts/final-harbor/summary.json` and `summary.md`.
- Raw Harbor trials: `artifacts/final-harbor/jobs/nop` and `jobs/oracle`.
- Records run: `run-2464e134d39c48ebac95fc962f51980c`, report under
  `.factory/runs/run-2464e134d39c48ebac95fc962f51980c/attempts/63e23d2479304fe6941506dd9738e96c/report.json`.
- Codec run: `run-6746c5ecf3e84e0e8ba7acca455d640e`, report under
  `.factory/runs/run-6746c5ecf3e84e0e8ba7acca455d640e/attempts/3d84034dae6446c3b57daf665e4d0d8a/report.json`.

Logs and generated artifacts are intentionally excluded from future Git commits;
the source checkout and CI workflow can reproduce them. No container is intended
to remain running after either matrix. Docker Desktop itself is left available.

## Packaging and reproducibility

Factory dependencies remain locked in `uv.lock`. The separately installed, tested
Harbor environment is pinned in `tools/harbor-requirements.txt`, including Harbor
0.27.0. The portable image is:

```text
python@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b
```

Wheel and source archive are built under `artifacts/dist`. Archive inspection
confirmed that the source distribution includes private development cases and CI,
while the wheel includes runtime modules, driver and base fixtures without private
case assets. Neither archive includes `.factory`, `.venv` or generated artifacts.

## Remaining work and claims boundary

1. **Organizer integration:** no supplied target repository, final interface or
   presentation template is present. The tested public Harbor interface is not an
   assertion about the organizer installation.
2. **Live generation evidence:** no API key is available in the execution
   environment. Transport, schema, refusals, accounting and budget controls have
   mocked tests; a real paid generation attempt and resulting task quality remain
   unverified.
3. **Submission materials:** the working brief and recording script are complete;
   the template-based deck, recorded video, public repository and submitted form
   are not complete. Publishing is explicitly deferred.
4. **Roadmap:** dependency/language adapters, archive ingestion, candidate-pool
   diversity selection, automatic repairs, larger datasets and model difficulty
   calibration are beyond this bounded MVP. Two authored feature families are not
   a generated multi-family benchmark.
5. **Grader boundary:** separate Harbor verification preserves the original
   regression files, but candidate code shares a Python process with its checks.
   No adversarial grader-security proof is claimed.

## Documentation rechecked

Harbor's current public docs describe schema 1.4, separate verifier configuration,
explicit artifact handoff and numeric reward files. PyPI lists stable Harbor 0.27.0;
that exact release was installed and exercised locally. [Configuration](https://docs.harborframework.com/tasks/configuration.md),
[verifier](https://docs.harborframework.com/tasks/verifier.md),
[solution](https://docs.harborframework.com/tasks/solution.md),
[Harbor 0.27.0](https://pypi.org/project/harbor/0.27.0/).

The live provider follows the documented Responses API structured-output shape
and validates responses locally. Model/rate choices remain explicit configuration
rather than embedded assumptions. [Structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs).
