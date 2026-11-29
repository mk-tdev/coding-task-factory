# Pre-release implementation progress

This records the first implementation slice of the [detailed plan](09-implementation-plan.md): CLI, internal contracts, run storage, and development fixtures. It does not mark the full pre-release pipeline complete. The next slice is now documented in [sandbox and acceptance progress](11-sandbox-acceptance.md); the verification counts and environment observations below describe the foundation slice at its completion.

## Implemented

| Component | Working behavior |
| --- | --- |
| Python package | Installable `task-factory` entrypoint, Python 3.12+, and locked runtime/test dependencies |
| CLI | Environment inspection, schema output, task-contract validation, fixture materialization, run creation/listing, input binding, stage recording, history, and resume audit |
| Contracts | Strict, versioned models for configuration, repository snapshots/profiles/adapters, candidates, requirements, artifacts, execution results, validation, exports, interventions, and run history |
| Run storage | Content-addressed input/output/state blobs, atomic writes, append-only hash-linked journal, and a per-run POSIX writer lock |
| Resume and invalidation | Refresh bound files/configuration; retain unchanged records; invalidate changed-input stages and descendants; keep stale evidence from reviving automatically |
| Failure handling | Reject invalid contracts, missing/corrupt committed blobs, invalid complete journal lines, and dependency cycles; recover an uncommitted partial journal tail |
| Fixture A | Flat records CLI with a healthy category-filtering baseline and a known status-filtering extension |
| Fixture B | Src-layout CSV library with a healthy baseline and a known comma/tab delimiter extension |
| Private task cases | For each fixture: explicit contract, reference/alternative/removal patches, three incomplete variants, feature checks, and requirement/test mapping |

The fixture repositories contain only baseline source, legitimate regression tests, and ordinary documentation. Private reference answers and requirement checks live separately in `tests/fixture_cases/` and are excluded from materialization and the wheel.

## Verification completed

- **54 tests pass** using `.venv/bin/python -m pytest -q`.
- Both fixtures pass their four baseline regression tests.
- Baseline and removal cases fail the private five-test requirement suite as expected; individual compatibility or invalid-option assertions can already pass on the baseline. Reference and alternative implementations pass the whole requirement suite and preserve regressions.
- All six incomplete variants compile and fail their intended behavioral assertion.
- End-to-end CLI tests demonstrate that editing a bound contract marks previously recorded stages stale.
- Storage tests cover transitive invalidation, unchanged-input reuse, configuration changes, unavailable inputs, writer exclusion, partial-journal recovery, corrupted artifacts, and interrupted atomic writes.
- A wheel was built and both fixtures were materialized directly from that wheel. Their baseline tests passed; the wheel excludes the private task-case assets.

These are authored fixture and factory tests on the host, not evaluation of generated or organizer-supplied code. They establish infrastructure behavior, not autonomous generation quality.

## Deliberate boundaries

`runs record` records existing artifacts with `manual_record` provenance. It does not execute a model, run a validator, or accept a task. `resume` audits the current state and lists pending work; automatic rerunning belongs to the executor still to be built.

Budget and timeout configuration is validated, stored, and fingerprinted. Usage accounting and enforcement await the executor/provider layer. No model/API calls occur in this slice.

The local `doctor` check found Docker's executable but no available daemon, and no Harbor executable on PATH in this session. No Docker or Harbor execution has been validated. The foundational tests do not require either.

The host run store currently supports macOS/Linux local POSIX filesystems, not Windows or distributed storage. The fixture examples cover two repository structures in Python, not multiple target languages.

## Next implementation slice

1. Implement the sandbox runner and cleanup/timeout behavior, with all arbitrary target code inside the sandbox.
2. Normalize execution and test-discovery results into the existing execution contract.
3. Implement the acceptance engine using the fixture reference, baseline, removal, incomplete-variant, and alternative-solution cases.
4. Persist actual execution evidence through the run store, distinct from manual records.
5. Add replay construction, live generation, and final Harbor integration after those gates work.

See [the root README](../README.md) for installation, command examples, storage semantics, and fixture usage.
