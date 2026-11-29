# Implementation architecture

Implementation snapshot: 29 November 2026. Version: 0.5.1.

The authenticated Codex provider and Responses API provider support live
construction with exact localized edits. Campaigns now coordinate batches across
pinned local repositories with shared budgets, automatic stage diagnosis and
bounded repairs. See [live generation](live-generation.md),
[campaign operation](campaigns.md) and the
[automation evidence](../research/15-automated-campaigns.md).

```mermaid
flowchart LR
    A[Local repository] --> B[Bounded snapshot and AST profile]
    B --> C[Behavioral contract]
    C --> D[Reference writer]
    C --> E[Independent test writer]
    D --> F[Alternative and incorrect variants]
    E --> F
    F --> G[Fresh Docker observations]
    G --> H[Acceptance gates]
    H --> I[Accepted task export]
    I --> J[Harbor lint and nop/oracle trials]
```

## Construction boundaries

`repository.py` copies a bounded, explicit local repository and writes its starting
identity. Python code is parsed with `ast`, never imported on the host. The current
adapter supports Python with stdlib unittest, no installation or build commands,
and changes to existing newline-terminated source files. Adding another adapter
is explicit work; the CLI does not guess an arbitrary project's setup command.

`generation.py` makes four typed provider requests. The contract fixes observable
behavior and a permitted change scope. Reference construction and test writing
are separate calls; the latter receives the base source and contract but no
reference output. A final controls request sees both so it can create a valid
alternative and targeted incorrect implementations. File replacements become
constrained unified diffs; the factory generates the reversal itself.

The replay provider reconstructs those same stage outputs from the private fixture
assets. It is deliberately limited to their exact fixture bases and records its
provider name, mode, and zero model calls. The Responses API provider uses strict
JSON Schema, no tools, no automatic retries, an explicit model and configured
price rates. It checks baseline regressions in Docker before making model calls.
Each request gets a conservative cost reservation and a persisted ledger entry
before dispatch. Failed or unknown calls retain that reservation. Recorded token
usage adjusts the estimate; configured price estimates are not billing records.

One construction attempt produces one candidate. Acceptance does not call a model;
revisions are new attempts. `campaign.py` coordinates diagnosis and stage repair
after eligible semantic rejections. `repair.py` retains the fixed contract and
unchanged stages, records parent lineage, and regenerates tests, reference plus
controls, or controls alone. Independent test repair receives sanitized execution
feedback without reference code or diagnostic model prose. Each repaired candidate
must pass the complete acceptance matrix. Candidate discovery, contract repair
and difficulty calibration remain future work.

Diagnosis can flag a required contract revision, which stops the task for review
even when a repair stage is also proposed. Contradictory examples require a new
construction instead of repairing tests around the fixed contract. This depends
on detecting the issue; executable gates do not establish all prose consistency.

Campaigns persist a checksummed atomic checkpoint under a single-writer lock.
Provider calls, including diagnosis and failed calls, consume durable reservations
against one shared ledger. The wall-clock deadline survives resume; repaired seed
lineage retains its cycle usage. Completed stages can be reused after integrity
checks, while ambiguous model requests are not repeated. Completed resumes audit
packages, committed validation and Harbor evidence without new model calls.

## Execution and policy

`sandbox.py` is the only target-code execution boundary. Its Docker runner creates
one disposable container per observation, copies regular source/test files into
ephemeral storage, checks isolation settings, and executes as UID 65532. It exposes
neither host paths nor credentials. Network, root filesystem, capabilities and
resource limits are constrained. It retains container/image identity and isolation
metadata, bounds output and process time, and removes containers on completion or
failure. Missing Docker is an error, with no host fallback.

The standalone unittest driver records canonical class/method IDs and diagnostic
exception types. `reports.py` validates structured output instead of recognizing
console strings. Empty, skipped, duplicate, missing, inconsistent or malformed
inventories cannot pass. Infrastructure failure cannot substitute for a useful
behavioral failure.

`acceptance.py` runs 18 observations per default task: baseline and reference
regression/requirement suites twice each; both suites on an alternative and on the
removed feature; and compilation/requirements on three behavioral variants. Gates
check identities, complete mappings and unchanged inventories, healthy regression
behavior, the expected baseline gap, passing reference/alternative, detected undo
and variants, and fresh-container repeatability. A local task receives `local-v1`
and L0–L8; a development fixture receives `fixture-v1` and F0–F8. Neither label is
an organizer approval.

Only narrow declared TypeError/AttributeError API gaps are permitted on the
baseline. Dependency/discovery errors are excluded. Variants must compile and
fail an assertion mapped to their intended, distinct requirements. An alternative
must differ from the reference and still pass all checks.

## Evidence lifecycle

`storage.py` uses immutable content-addressed blobs and a hash-chained append-only
journal. A transaction stores durable blobs before committing a journal line.
Partial trailing lines can be recovered; corrupt committed evidence fails closed.
Short writer locks protect commits, and an execution lock excludes concurrent
attempts on one run.

Validation freezes source and case trees, records individual file identities, and
binds implementation/configuration/image identities. The commit rechecks those
inputs. On later reads, changed or unavailable sources invalidate dependent stages.
Export requires the exact current committed accepted report and matching source,
case and contract identities. Manual stage records cannot supply acceptance proof.

Construction requests, responses and receipts live in content-addressed storage;
the ledger links them. Per-observation stdout/stderr, raw and normalized reports,
and inspected sandbox metadata remain available even when a task is rejected.
`resume` audits those relationships and reports stale work; it does not rerun it.

## Portable task boundary

`exporter.py` targets public Harbor task schema 1.4 and CLI 0.27.0. It creates the
instruction, base image context, reference solution and tests. The image is pinned
by registry digest and checked against the runtime used for validation. Original
regressions live in the base image; requirement checks stay outside the agent
image. Artifact declarations transfer only permitted implementation files into a
fresh verifier. Both suite inventories are fixed from acceptance evidence.

`harbor.py` validates package hashes before running Harbor. It requires an exact
CLI version and zero lint findings, executes local nop/oracle jobs, and inspects
every per-trial reward, completion and exception field. It also checks that the
packages did not change during execution. Jobs are not uploaded.

The separate verifier protects the baseline and its regression files from agent
workspace edits, but candidate code and tests still share a Python grading process.
This MVP does not claim adversarial grader isolation. Official repository support,
organizer-specific schema adaptation and model difficulty calibration require
separate evidence.
