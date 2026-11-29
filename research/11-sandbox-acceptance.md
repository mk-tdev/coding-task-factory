# Sandbox execution and fixture acceptance

Historical implementation slice. See [29 November local MVP status](12-local-mvp.md) for construction, general local-repository acceptance, Harbor export and current verification.

Implemented 20 November 2026 as the second slice of the [implementation plan](09-implementation-plan.md). This extends the [foundation slice](10-implementation-progress.md) with real Docker execution, structured unittest reporting, and execution-based acceptance for the authored development fixtures.

## Working execution path

`task-factory validate --fixture <materialized-directory> --case <private-case-directory>` freezes source, contracts, checks, patches, implementation versions, settings, and the selected image identity. It then creates clean candidates for baseline, reference, alternative implementation, removal, and incomplete variants. Repository code is not executed on the host to build these candidates; a constrained text-patch applicator changes only declared existing files.

Each observation starts a new Docker container with networking disabled, no host mounts, a non-root execution user, read-only root filesystem, dropped capabilities, `no-new-privileges`, and CPU/memory/PID bounds. The runner verifies the effective Docker settings and records them. Files stream into temporary container storage through a fixed receiver, avoiding a writable host bind mount. The runner removes the container on completion or error; timeout cleanup kills the container's descendants as well as the local Docker client.

Commands have bounded wall time and captured output. Container-control commands have separate bounded timeouts. When the validation attempt's elapsed-time budget is spent, new observations are not launched. Provider-cost and candidate-generation budgets remain for the next generator layer.

Image preparation is explicit: `task-factory sandbox prepare --pull`. Validation resolves the available image to an immutable local ID and does not silently download or execute outside Docker. Docker Desktop was started for this session's real integration verification.

## Normalized reports

The standalone standard-library unittest driver records the discovered inventory and each top-level test's status and diagnostic exception types. Subtest failures are attached to their parent rather than counted as extra discovered tests. A bounded raw JSON report, stdout, stderr, image/container identity, and inspected isolation settings become content-addressed evidence.

Normalization distinguishes passed/failed checks from infrastructure errors. Missing or malformed reports, empty inventories, discovery errors, skipped checks, duplicate or incomplete test records, conflicting exit statuses, output limits, and timeouts never become a pass. Console text claiming success is not authoritative.

A runtime error within a test remains visible as an error, not an assertion failure. The codec fixture explicitly permits narrowly specified missing-keyword `TypeError` diagnostics on its unimplemented baseline/removal state. An unrelated missing dependency cannot satisfy that expected gap.

## Acceptance policy

The new policy is `fixture-v1`, with scope `development_fixture`. The existing organizer-oriented V0–V9 schema is retained separately. Fixture acceptance does not imply a finished organizer task, final task-format compliance, Harbor compatibility, or autonomous generation quality.

| Gate | Required evidence |
| --- | --- |
| F0 | Fixture/config/contract identities agree and the source matches its pinned tree |
| F1 | Every requirement maps to observed tests; regression and requirement inventories are preserved across candidates |
| F2 | Baseline regression suites pass in clean repeated runs |
| F3 | Baseline requirement checks expose missing behavior without unrelated runtime errors |
| F4 | Reference implementation passes both suites in clean repeated runs |
| F5 | Removal restores the baseline and requirement checks reject the undone behavior |
| F6 | At least three distinct variants cover different requirement IDs, compile, and fail their intended assertion |
| F7 | A different valid implementation passes the same suites |
| F8 | At least two baseline/reference repetitions agree and all observations have unique container IDs |

The default matrix runs 18 observations per fixture: eight baseline/reference suite observations, four alternative/removal observations, and six variant syntax/requirement observations. A variant cannot count as detected solely because it has a syntax error, fails an unrelated test, or raises an unrelated exception. A surviving variant causes rejection even if the reference passes.

Exit code `0` means accepted under this fixture policy; `3` means rejected; `4` means pending because of infrastructure problems. Setup/availability errors use `1`, and invalid input/arguments use `2`.

## Evidence and invalidation

Every attempt writes `report.json` and `report.md` under its run directory. The stage is recorded with `fixture_execution` provenance. It references normalized observations and their raw logs/reports directly, so deleting a referenced log causes later integrity checks to fail.

Directory bindings detect new/deleted files and executable-bit changes in addition to individual content changes. The actual execution uses frozen input bytes. Commit checks reject evidence if a source, implementation input, or factory configuration changes during the attempt. A second execution lock prevents concurrent executors for the same run while allowing short journal writes.

Stage completion and task acceptance are distinct: a correctly completed validation job may report a rejected task. Resume still audits and invalidates records; automatic rerunning of pending jobs is not implemented. Reinvoke `validate` for a fresh attempt.

## Verification coverage

Final verification: **98 tests passed** with Docker integration explicitly enabled. Both retained fixture runs passed all nine gates with 18 fresh-container observations each. The CLI rejection test also passed. These results establish the development-fixture policy only.

The suite covers structured report corruption, empty/skipped/discovery-error cases, wrong exit codes, incorrect variants, missing dependencies, missing controls, dropped tests, duplicate container identities, source changes during execution, evidence integrity, and executor locking.

Real Docker tests exercise both fixtures through the CLI, including all nine gates, persisted reports, and subsequent source invalidation. A separate CLI rejection test substitutes a second correct implementation for an allegedly incorrect variant and verifies F6 rejection. Isolation checks confirm non-root execution, an unwritable root filesystem, blocked outbound routing, absent host credentials/socket/mounts, and fresh workspaces. Other real tests cover child-process timeout cleanup, output caps, and missing/symlinked reports.

The wheel includes the standalone container driver and acceptance modules while excluding private task answers. Run all tests with `TASK_FACTORY_DOCKER_TESTS=1 .venv/bin/python -m pytest -q`; without the environment flag, Docker tests are explicitly skipped. Enabled Docker tests fail if the runtime is unavailable.

## Remaining boundaries

- This adapter supports the dependency-free Python unittest fixtures. General native test adapters, dependency builds, JUnit parsing, and arbitrary target languages are not implemented.
- The patch applicator currently supports existing-file text diffs, not binary changes, renames, or new-file patches.
- Structured reporting and containers do not prove resistance to malicious grading manipulation. Candidate code can still interact with its own interpreter/test process; additional protections and review are needed for adversarial evaluations.
- No task generator, model/API calls, final organizer acceptance, or Harbor exporter is present yet.

See [the root README](../README.md) for runnable commands and prerequisites.
