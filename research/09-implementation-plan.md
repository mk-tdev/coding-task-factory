# Coding Task Factory implementation plan

Prepared 19 November 2026, Asia/Singapore. This is a build plan, not a record of implemented functionality.

Build a command-line factory that takes a pinned software repository, generates realistic development tasks, creates reference changes and requirement-specific tests, validates the resulting packages, and exports accepted tasks with inspectable evidence. Begin with additive features, while keeping task kinds and repository adapters extensible for behavior changes and bug fixes.

We can build the orchestration, contracts, execution infrastructure, validation, reporting, and provisional Harbor integration before the organizer releases repositories. Exercise these components on two clearly labeled fixture repositories. After release, concentrate on target-repository setup, realistic task selection, final interface compatibility, and evidence from actual organizer inputs.

## 1. Requirements and planning assumptions

The governing inputs are the [original brief](challenges), [19 November session notes](08-session-2026-11-19.md), and [preserved transcript](sessions/2026-11-19-transcript.md). Harbor mechanics are documented in [the existing research](02-harbor-documentation.md); those findings are dated to 15 November and must be reconciled with the organizer's final template and installed version.

| Organizer guidance | Implementation consequence |
| --- | --- |
| The factory is the deliverable, not just individual tasks; 6:54–7:28 and 44:51–45:45 | Build a repeated, inspectable workflow rather than a set of hand-authored task folders |
| Repositories should be replaceable; 6:54–7:28 | Keep source acquisition, install recipes, test runners, and interfaces behind repository adapters |
| New features, changed behavior, and bug fixes are permitted; 6:14–6:48 | Record `task_kind`; support additive features first without treating that choice as an organizer restriction |
| Requirements, reference code, tests, and evidence are expected; 7:38–9:38 | Every exported package must have a complete, versioned artifact set |
| Original behavior works, implementation works, removal is detected; 14:24–16:03 | Run the baseline/reference/removal matrix and preserve its actual test outcomes |
| Meaningful variation matters; 16:54–17:56 | Filter cosmetic duplicates and report differences in behavior and integration points |
| Verification method is left to participants; 40:08–41:10 | Use execution as the acceptance authority; manual and model reviews are supporting methods |
| Main submission artifacts are specified; 30:48–31:39 and 42:01–42:10 | Prepare source, documentation, examples, evidence, public GitHub link, demo video, and the required deck template |

Prototype submissions are announced to close on **6 December 2026**, with the finale on **20 December 2026**. The exact cutoff time and timezone remain unspecified in the transcript. Final repository choices, delivery format, package schema, usage limits, and restrictions on security/performance tasks remain pending. The session announces teams of 1–4, while indexed public program content still says 3–4; resolve that if it affects participation.

All task counts, schedules, acceptance thresholds, components, and command names below are proposed project decisions. They are not additional organizer requirements.

## 2. Prototype scope and completion criteria

### Required scope

- One reusable factory CLI with saved configuration and resumable runs.
- Pinned repository ingestion from a local checkout or extracted archive, with an optional Git acquisition adapter.
- A certified baseline build and trusted regression inventory.
- Repository-grounded candidate generation and duplicate filtering.
- Versioned behavioral contracts linked to visible instructions and test assertions.
- Reference patches, hidden requirement tests, and deliberately incomplete variants.
- Execution-based task acceptance and a rejection log.
- A version-aware Harbor exporter and package-level reference/baseline runs.
- Markdown and JSON reports covering correctness, diversity, repeatability, provenance, and measured cost.

### Proposed submission target

Aim for **three to five accepted tasks** across at least three genuinely different behavioral families on a chosen organizer repository. Aim to demonstrate the same orchestration on a second suitable repository when available. The second repository is our evidence strategy for portability, not a claim that the organizers require generation on all planned repository choices.

For each accepted task, require healthy regressions, an expected baseline failure, a passing reference, a detected removal/undo case, and three meaningful incomplete variants where feasible. Repeat clean baseline/reference runs at least twice. Demonstrate an alternative valid implementation for one showcase task to check that grading does not require the reference's exact design.

These targets must be revised openly if the released repository's test costs or task opportunities make them impractical. Preserve validation quality before pursuing volume.

### Stretch scope

Add realistic bug-fix generation, an additional runtime adapter, extra solver configurations, or a lightweight report viewer only after the required path works. A production web application, vector database, multi-agent framework, hosted registry, model fine-tuning, and broad PR-mining service are outside the initial build.

## 3. Architecture and module boundaries

Use one Python application for orchestration. Keep the target application's language and native build/test tooling unchanged. A Python orchestrator can run another language's commands without translating its source or tests into Python.

Suggested lightweight dependencies are Typer for the CLI and Pydantic for explicit data validation. Use pytest for factory tests and Python fixtures, while the target adapter retains its native runner. These are implementation choices supported by the [Typer documentation](https://typer.tiangolo.com/), [Pydantic model documentation](https://docs.pydantic.dev/latest/concepts/models/), and [pytest reporting documentation](https://docs.pytest.org/en/stable/how-to/output.html). Resolve and lock compatible versions during the first implementation step rather than assuming a current version from this plan.

Use a local container runner first, behind a small `SandboxRunner` interface. Harbor is a separate harness integration for task packages, not the factory's internal data model. Use filesystem artifacts and append-only JSONL events initially; a database or queue is unnecessary for one local worker.

| Module | Responsibility | Stable output | Can build now? |
| --- | --- | --- | --- |
| `ingest` | Materialize a pinned source snapshot and record provenance | `RepositorySnapshot` | Yes, using local fixtures and archives |
| `profile` | Inspect manifests, source, docs, test conventions, and extension points | `RepositoryProfile` | Yes; real findings follow release |
| `adapters` | Supply target setup, build, test, and report-parsing recipes | `RepositoryAdapter` | Interface and fixture adapters now |
| `generate` | Propose grounded development tasks | `Candidate[]` | Yes, with replay and live-provider modes |
| `contracts` | Freeze behavior, compatibility, examples, and task kind | `TaskContract` | Yes |
| `construct` | Build reference changes and contract-derived tests | `TaskArtifacts` | Yes, on fixtures |
| `sandbox` | Execute commands in clean bounded environments | `ExecutionResult` | Yes |
| `validate` | Apply acceptance gates and classify failures | `ValidationReport` | Yes |
| `diversity` | Detect near-duplicates and explain semantic variation | `DiversityReport` | Yes |
| `harbor` | Render task packages and invoke the pinned harness | `PackageManifest` | Provisional adapter now; final compliance later |
| `evaluate` | Run independent solver attempts against frozen tasks | `SolverRun[]` | Interface now; official models and settings later |
| `report` | Aggregate evidence and generate technical/demo material | `RunReport` | Yes |

Suggested future source layout:

```text
pyproject.toml
src/task_factory/
  cli.py
  models/
  ingest.py
  profile.py
  adapters/
  generate.py
  contracts.py
  construct.py
  sandbox.py
  validate.py
  diversity.py
  harbor/
  evaluate.py
  report.py
configs/
  factory.toml
  repositories/
prompts/
templates/
tests/
  unit/
  integration/
  fixtures/
research/
.factory/                     # generated runs, snapshots, and evidence
exports/                      # accepted portable task packages
```

This tree is proposed. Do not create empty modules simply to match it; implement modules when the corresponding workflow slice is built.

## 4. Data contracts and provenance

Define these records before provider prompts or exporters. Validate them on every load, not just when first generated.

| Record | Required information |
| --- | --- |
| `RepositorySnapshot` | Source origin, commit when available, canonical snapshot hash, acquisition time, exclusions, archive hash if applicable |
| `RepositoryProfile` | Snapshot ID, working directory, language/runtime evidence, manifests, install/build commands, test recipes, public entrypoints, extension-point evidence |
| `Candidate` | Task kind, family, user need, proposed behavior, source evidence, expected integration points, novelty checks, rejection reasons |
| `TaskContract` | Stable ID and revision, base identity, requirements, compatibility obligations, examples, error/boundary behavior, permitted scope, output contract |
| `TaskArtifacts` | Reference patch, instruction, hidden tests, requirement/test mapping, variants, construction versions, content hashes |
| `ExecutionResult` | Command and stage, sandbox/image identity, timings, exit status, timeout, logs, discovered/executed/skipped tests, assertion results, infrastructure errors |
| `ValidationReport` | Gate outcomes, baseline/reference/removal results, variant outcomes, repeat runs, unresolved review findings, overall decision |
| `PackageManifest` | Exporter version, target interface identity, package hashes, included files, harness results, lineage back to the contract |
| `Intervention` | Who or what changed an artifact, reason, old/new hashes, affected stages, revalidation result |

Use `task_kind = new_feature | behavior_change | bug_fix`. Preserve the same acceptance framework across kinds; only candidate selection and the requirement gap differ.

A source commit alone is insufficient if local files differ from it. Require a clean checkout for commit-based ingestion or explicitly capture and hash the actual snapshot. For a ZIP, retain the original archive hash and normalized tree identity; do not invent a Git commit. Handle source deletion, new files, permissions, and symlinks deliberately when computing and reconstructing changes.

Every stage result must record its input hashes, prompt/template version, configuration, and output hashes. A change to the base or contract invalidates all dependent construction and validation evidence. A test change invalidates grading evidence. A reference-only change requires reference and variant revalidation. Preserve the old revision for comparison.

## 5. Orchestration, CLI, and repeatability

Separate repository readiness from per-task progress:

```text
Repository:
  acquired -> profiled -> environment_ready -> baseline_certified

Task:
  proposed -> screened -> contract_frozen -> constructed
  -> locally_validated -> package_staged -> harness_validated
  -> accepted -> exported

Any stage:
  rejected, repair_requested, or infrastructure_error
```

Use explicit stage transitions, atomic result writes, and a single-writer run lock. Resume only if stored input hashes and configuration still match. Start with serial execution; add bounded parallelism after execution and caching are correct.

Proposed commands, to implement rather than assume already available:

```bash
task-factory doctor
task-factory ingest --source ./path-to-repo --config ./configs/repositories/example.toml
task-factory profile --repo-id <repo-id>
task-factory certify --repo-id <repo-id>
task-factory propose --repo-id <repo-id> --count 8
task-factory build --candidate-id <candidate-id>
task-factory validate --task-id <task-id>
task-factory package --task-id <task-id> --interface <interface-id>
task-factory validate --task-id <task-id> --harness
task-factory export --task-id <task-id> --output ./exports
task-factory report --run-id <run-id>
task-factory resume --run-id <run-id>
```

Provide a later `run` convenience command that composes these stages from one configuration. Keep individual commands for debugging and demos. `doctor` should check the runtime, container daemon, disk capacity, configured provider availability, and pinned harness installation without printing secrets or claiming that all target dependencies are known.

Support two generation modes:

- **Replay mode:** saved structured provider responses and known fixture artifacts exercise orchestration without credentials or model cost. Label every run as replay.
- **Live mode:** model-generated candidates and construction through a provider interface. Record provider/model identifiers, settings, prompts, usage, and outputs. Credentials come from runtime configuration outside exports.

Repeatability means a saved package and pinned environment reproduce their grading outcomes. Do not promise that repeated stochastic generation calls produce byte-identical tasks. Cache unchanged stages by content identity and distinguish cached execution from fresh evidence.

## 6. Work we can complete before repositories are released

### P0 — Foundation and schemas

Implement the CLI entrypoint, configuration loader, validated records, run store, event log, and hash-based revision rules. Add a global budget and stage timeout configuration. Use a small set of model-provider methods such as structured generation and construction execution; avoid embedding one provider's response format throughout the pipeline.

**Exit checks:** malformed contracts are rejected; unknown model output cannot silently become an accepted contract; interrupted writes do not create complete-looking results; resume skips unchanged work and reruns invalidated stages. This work needs no organizer repository or model credentials.

### P1 — Two fixture repositories and adapter contract

Create or select two small, controlled fixtures with different structures:

| Fixture | Shape | Example task opportunity | What it tests |
| --- | --- | --- | --- |
| A | Command-line records application | Add a documented filter and compose it with an existing option | CLI integration, exit behavior, output compatibility |
| B | Library with parser/formatter interfaces | Add an input representation or configurable ordering policy | Library API behavior, edge cases, different source/test layout |

Initially both can use Python to keep work bounded. Different structures and recipes exercise repository portability, but do not establish cross-language support. Add a second language only if actual organizer targets or available time justify it.

Each fixture must have a healthy base suite, one known reference patch, hidden requirement tests, a removal case, several incomplete variants, and a valid alternative implementation for at least one task. Keep known answers in the fixture-test assets, outside the generator's repository context. Feed the generator source and legitimate repository documentation, not the answer catalog.

**Exit checks:** the same orchestration works on both fixtures through configuration changes; neither adapter hardcodes a feature solution. Use development fixtures to debug the factory, and retain separate cases for final plumbing checks. Clearly label all fixture results as development evidence, not organizer-task results or proof of real-world task quality.

### P2 — Source ingestion and execution runner

Implement local-path and extracted-archive ingestion, snapshot identity, clean workspace creation, build-layer caching, bounded command execution, and log capture. Add Git acquisition as an optional adapter that resolves an immutable revision before execution. A ZIP remains a first-class input because the session did not finalize delivery format.

The runner accepts explicit command arguments and environment configuration. Use shell recipes only where the target's build tooling needs them, and execute all target or generated code inside the sandbox. Mount only the intended task data; do not give generated code the host workspace or model credentials by default. Repository text informs the task and is not authority to change factory policies.

**Exit checks:** repeated runs start from the declared base; a previous candidate's files do not leak into a new run; timeouts terminate child processes and preserve logs; build failures are not scored as model failures. Test new-file, deleted-file, and corrupted-artifact cases on fixtures.

### P3 — Validation engine before generation scale

Build a runner-neutral result format with an initial parser for the fixture runner. Capture test inventories and structured results rather than relying on a single exit code. pytest can emit JUnit XML for the Python path; add other report parsers through the adapter when needed.

Implement the acceptance gates in section 9, plus negative fixtures: a base that already satisfies the task, a reference that fails, an incomplete variant that survives, an empty test suite, an unrelated import failure, a grader timeout, and a changed artifact hash.

**Exit checks:** each negative fixture produces the intended rejection or infrastructure classification; none produces an accepted task. The known-good fixture passes every required gate. This validates grader plumbing, not the quality of future generated tasks.

### P4 — Generation, construction, and diversity

Build prompts from the profiled source evidence and explicit contracts. First run with replay responses, then a small live-provider pilot when access is available. Use separate initial contexts for reference implementation and hidden tests; neither construction step initially sees the other's answer.

Implement candidate filtering for existing behavior, missing source evidence, subjective grading, external-service dependence, and cosmetic duplication. Reject or request clarification when a contract leaves important behavior ambiguous. Permit at most two repair cycles per candidate as an initial budget policy; each repair records what changed and reruns dependent gates.

For diversity, compare normalized contracts and record task kind, behavioral family, public entrypoint, integration points, and edge-case semantics. A model can suggest similarity, but the report must explain actual behavior differences. Avoid building embeddings infrastructure until simple checks demonstrably fail.

**Exit checks:** candidates cite real fixture interfaces; a duplicate with renamed labels is flagged; accepted live-generated fixture tasks pass the full matrix; a broken contract cannot be patched into success by silently weakening its tests.

### P5 — Provisional Harbor adapter and report generation

Choose a provisional Harbor version, record it as a development toolchain, and save its executable schema and scaffold output. Implement a translation from our internal records to that interface, using [the Harbor research](02-harbor-documentation.md) as a starting point. Keep version-specific fields and runner invocation in the adapter.

Exercise a complete fixture package through the harness, including baseline and reference execution. Where the selected version supports separate verifiers, explicitly transfer candidate source artifacts and verify that grading observes the edits. If development constraints prevent this run, report the adapter as unverified rather than marking P5 complete.

Generate reports from the same machine-readable evidence used for acceptance. Include task provenance, transition matrices, diversity, rejected candidates, interventions, duration, and known/unknown costs. Prepare a demo script and presentation content outline now; format the final deck only after obtaining the required template.

**Exit checks:** a clean exported fixture package works without the factory's private run directory; original/reference/removal outcomes are preserved through packaging; the report's totals reconcile with raw evidence. Repeated replay outputs are visibly labeled.

## 7. What must wait for organizer inputs

| Dependency | Can prepare now | Work after release | Completion evidence |
| --- | --- | --- | --- |
| Actual repository choices | Ingestion and adapter interfaces | Inspect options, select a tractable target, pin its starting identity | Acquisition record and selection rationale |
| Real dependency environment | Container recipe mechanism and fixture builds | Resolve native packages and exact runtime/toolchain | Clean target build and lock/image identity |
| Real regression suite | Result parser and gate engine | Determine commands, inventory, runtime, and upstream failures | Certified baseline report |
| Real task opportunities | Candidate/contract schemas and prompt templates | Ground features or fixes in actual source and use cases | Evidence-linked candidates and reviewed contracts |
| Official task package | Provisional version-aware exporter | Map final fields, layout, and verification behavior | Final schema/template conformance and harness runs |
| Target agents and usage limits | Provider and evaluation interfaces, cost accounting | Select available systems and set budgets | Resolved evaluation config and measured runs |
| Required presentation template | Narrative, screenshots, evidence tables | Fill organizer template and comply with submission fields | Final deck and submission checklist |

Do not predetermine target file paths, public API signatures, a bug to repair, a dependency lock, or final task metadata before the source and template exist. Do not assume the organizer's repositories will be Python because the factory uses Python.

## 8. Release-day onboarding and real task generation

### R0 — Select and certify the first target

Compare the released choices on build tractability, test health, observable interfaces, feature opportunities, external dependencies, and cost. Record why the chosen target is suitable. Do not choose solely because a model already solves it or because a public patch is easy to copy.

Materialize the official starting version. Create a repository configuration, build it in a clean sandbox, inventory tests, and run the original suite. If upstream failures exist, preserve the results and decide a documented policy before constructing tasks. Do not erase failing checks merely to certify the base.

**Gate:** at least one target has a reproducible environment and a frozen regression policy. If setup is expensive, prioritize one healthy target before pursuing portability.

### R1 — Generate the first real task

Propose a bounded batch, initially eight candidates, then screen for realism, feasibility, novelty relative to the base, and semantic variety. Review the top candidate's contract before construction. Add behavior at an existing interface rather than a disconnected utility.

Create the reference patch and tests in isolated workspaces. Ensure every new checked behavior has a visible requirement or defensible repository convention. Produce the requirement/test map, removal case, and incomplete variants. If the task is a bug fix, require a concrete reproducer and a justified expected behavior.

**Gate:** one real task passes local validation, package validation, and repeated reference/baseline runs before scaling generation.

### R2 — Grow task diversity and prove reuse

Select remaining tasks by behavioral difference, not small changes to text or fixtures. Apply the same workflow, retain rejects, and report manual interventions. Configure a second suitable repository and run the same orchestration if feasible. Report whether portability is demonstrated on an organizer repository or only on fixtures.

**Gate:** three to five accepted tasks is the initial target; each passes the same acceptance policy. If fewer tasks are possible, explain their scope and evidence rather than padding the set with near-duplicates.

### R3 — Freeze, evaluate, and reproduce

Freeze the task revisions and tests before reported solver trials. Start with a low-cost pilot. Expand to two configurations and three attempts per task only if budget and infrastructure permit. Use the same scaffold and comparable limits when comparing models; report model and scaffold changes separately.

Inspect both successes and failures. If an audit finds a broken requirement or test, create a new revision and rerun affected results. Finally reproduce from the exported submission package in a clean environment, not from the author's cached workspace.

## 9. Validation and acceptance policy

All requirements below are proposed prototype gates informed by [the validation research](05-validation-and-evaluation.md) and the session at 14:24–16:03.

| Gate | Required outcome | Failure handling |
| --- | --- | --- |
| V0 Provenance | Base, contract, artifacts, and environment identities are present and consistent | Reject incomplete or mismatched lineage |
| V1 Healthy base | Original build/regressions satisfy the frozen baseline policy | Stop target generation; investigate environment or upstream behavior |
| V2 Contract alignment | Every important requirement has a check; every graded behavior has justification | Repair contract or tests and invalidate dependent evidence |
| V3 Baseline requirement gap | Relevant new checks fail for expected missing/incorrect behavior | Reject already-satisfied or broken tests |
| V4 Reference correctness | Reference passes requirement checks and trusted regressions | Repair within budget or reject |
| V5 Removal/undo | Removing required behavior makes the relevant checks fail again | Strengthen the tests or reject |
| V6 Incomplete variants | Selected valid, non-equivalent variants are rejected at intended assertions | Investigate surviving variants; do not count syntax errors as kills |
| V7 Repeatability | At least two clean baseline/reference repetitions agree | Investigate flakiness before acceptance |
| V8 Package fidelity | Staged package preserves base, changes, tests, and expected harness results | Repair exporter; do not substitute native-run results |
| V9 Final review | No unresolved material issue; evidence and export hashes agree | Keep the task pending or rejected |

At least one showcase task also needs a different valid implementation that passes the same suite. This probes false rejection of alternative solutions; it is not proof of universal correctness.

The baseline's entire requirement suite must not pass, but compatibility assertions can legitimately pass before implementation. An intentional missing public interface may explain an initial collection error; it does not replace behavioral coverage once the interface exists. Reject zero-test runs, unexplained skipped coverage, and unrelated runtime errors.

Freeze trusted regression tests outside candidate authority. Prefer the full suite. If a subset is necessary, declare the subset and limitations before grading candidates; never select it to favor a patch.

### Candidate reconstruction for separate verification

Keep a trusted baseline outside artifact restore paths. Transfer the declared candidate source into the verifier, derive its changes against that baseline, then reconstruct a clean workspace using the accepted changes. Preserve new files, deletions, and legitimate build configuration changes. Candidate test files and cached binaries must not replace trusted grading assets.

Check that the final reference diff reproduces the implementation actually validated. The reference script applies that change to the exact base. Source snapshots can simplify early transfer; requiring a solver to emit a patch is an additional public output requirement and should be chosen deliberately.

Separate verification reduces persistence from the agent environment but is not complete protection against arbitrary submitted code manipulating its own test process. Use trusted launchers, sandbox the whole verification run, and inspect suspicious passes.

### Classification

Report semantic failure, invalid task, infrastructure error, and budget exhaustion separately. Preserve native test evidence and the pinned harness's valid-reward/error classification rather than coercing every error to a model failure. A model's legitimate task-budget exhaustion differs from the verifier itself timing out. Missing cost data is `unknown`, not zero.

## 10. Test strategy for the factory

Prioritize tests that establish real failure boundaries rather than reproducing implementation details.

| Test group | What it establishes | Before release? |
| --- | --- | --- |
| Data validation | Bad or incomplete contracts cannot progress | Yes |
| Invalidation and resume | Changed inputs cannot reuse stale acceptance evidence | Yes |
| Snapshot/change reconstruction | Added, deleted, and modified source produces the intended candidate | Yes |
| Runner lifecycle | Isolation, process cleanup, timeouts, and log preservation work | Yes |
| Result classification | Assertion failure differs from no tests, collection problems, or infrastructure failure | Yes |
| Acceptance fixtures | Known-good and known-bad tasks receive the intended decisions | Yes |
| Replay integration | The complete pipeline is reproducible without provider calls | Yes |
| Two-fixture portability | Repository setup changes without rewriting core orchestration | Yes |
| Harness export round trip | Exported fixtures retain the validation matrix | Yes, against a provisional pinned version |
| Real target adapter | Actual build, regression suite, and report parsing work | After release |
| Real generated task audit | Requirements, code changes, and grading agree | After release |
| Clean submission reproduction | Deliverables work outside author caches and run-store paths | Final preparation |

Keep separate tests for fixture tasks and the factory itself. Passing a handcrafted fixture does not establish autonomous task-generation quality. Maintain a distinct live-generation smoke run and disclose its construction/review steps.

## 11. Reporting, budgets, and failure recovery

Each accepted task report should contain its user need, task kind/family, base identity, contract revision, visible instruction, reference-change summary, requirement/test map, baseline/reference/removal matrix, variants, regressions, repeat runs, interventions, package identity, and any solver results.

The factory summary should reconcile:

- Generated, screened, rejected, repaired, and accepted candidate counts.
- Acceptance yield and reasons for rejection.
- Time and cost per accepted task, including rejected work.
- Semantic family coverage and near-duplicate decisions.
- Fresh versus cached runs and fixture versus organizer results.
- Valid solver attempts, retries, and infrastructure errors.

Let `T` be accepted tasks, `M` solver configurations, and `K` independent attempts. Solver trials total `T × M × K` before retries. Five tasks, two configurations, and three attempts means 30 solver trials; build, generation, validation, review, and variant work are additional costs.

Start with one worker, eight candidates per batch, at most two repair cycles, and three meaningful incomplete variants per task. Treat these as configurable starting limits. Measure the first complete run before raising concurrency or increasing counts. Set global elapsed-time and usage caps; stop before issuing new paid calls when a cap is reached. Preserve completed artifacts so a resume does not repeat expensive successful work.

Cache dependency builds by base/runtime/lock identity and generated stages by their full input identity. Do not cache an old validation result as a fresh repeatability run. Retries should address classified transient infrastructure failures; do not retry semantic failures repeatedly until a preferred answer appears.

## 12. Calendar and dependency plan

Dates are proposed working milestones in Singapore local dates; the submission portal's cutoff governs actual delivery. Repository-release timing is unknown, so the target onboarding track runs as soon as usable inputs arrive rather than waiting for a calendar block.

| Target window | Workstream | Concrete checkpoint |
| --- | --- | --- |
| 19–21 November | P0 foundation and P1 fixture design | Validated records, CLI skeleton, two baseline fixtures |
| 22–24 November | P2 execution and P3 validation | Known-good/bad fixtures, isolated runs, resume and invalidation |
| 25–27 November | P4 generation and diversity | Replay plus small live fixture pipeline; documented rejects |
| 28–30 November | P5 packaging and end-to-end hardening | Provisional Harbor round trip, clean fixture export, evidence reports |
| Immediately after release | R0 and R1 | Healthy real base, final interface mapping, first accepted real task |
| By 2 December if inputs permit | R2 diversity and reuse | Accepted task set and portability evidence |
| 3–4 December | R3 evaluation and freeze | Audited results, reproducible submission package |
| 5 December | Submission preparation | Required-template deck, demo video, repository/setup review, upload readiness |
| 6 December | Announced submission day | Submit before the portal's actual cutoff, leaving a buffer |

Once one real task passes, scale only after the pipeline is stable. A practical relative target is baseline certification within one working day of receiving a tractable repository and the first validated task within the next one to two working days. These are estimates, not guarantees; failed dependencies or slow suites may change them.

### Late-release contingency

If repositories arrive while P0–P5 are in progress, switch one workstream immediately to target certification and reuse the fixture-tested components. Keep interface mapping separate so a packaging update does not rewrite generation or validation.

If no usable target or template is available by 30 November, keep the fixture prototype demonstrable, record the dependency, and request organizer guidance through the program's actual contact channel. Do not silently substitute fixture tasks for required organizer tasks. After a late release, reduce task count and optional solver comparisons before cutting validation or misrepresenting portability.

After 2 December, prioritize one complete target path and the required deliverables over new task kinds, additional languages, or UI work. If final rules change, isolate the change in the exporter or evidence adapter and rerun affected gates.

## 13. Team allocation and critical path

| Workstream | Responsibility | Useful parallel work if teammates are available |
| --- | --- | --- |
| Core execution | Run store, ingestion, sandbox, adapters, baseline certification | Environment setup and fixture runner tests |
| Task construction | Profiling, proposals, contracts, reference/tests | Prompt/replay assets and candidate review |
| Validation | Matrix, variants, reconstruction, classification, Harbor round trip | Negative fixtures and independent task audits |
| Evidence and submission | Diversity, reports, documentation, deck, video | Rubric mapping and demo rehearsal |

A solo participant follows the vertical sequence P0 → P1 → P2/P3 → one complete task → P4/P5 → real onboarding. A larger team can parallelize work behind the shared data contracts. Agree on those contracts before splitting implementation; avoid having multiple people independently invent task formats.

Critical path: reproducible base → explicit contract → working reference and meaningful tests → accepted package. A dashboard, extensive model comparisons, or polished slides cannot compensate for a broken link in that path.

## 14. Submission and demo completion checklist

- [ ] Factory runs from documented configuration and the declared source identity.
- [ ] Final organizer interface/template is applied and its required fields are present.
- [ ] Every exported task has requirements, reference diff/script, trusted tests, and validation evidence.
- [ ] Baseline, reference, removal, incomplete variants, and regression outcomes are inspectable.
- [ ] Task variation is explained through different behaviors, not cosmetic changes.
- [ ] Reuse is demonstrated with its actual scope stated honestly.
- [ ] Model generation, replay, caching, and manual interventions are disclosed.
- [ ] Clean reproduction succeeds without author-only files or credentials.
- [ ] Source, dependency locks, prompts/templates, configurations, sample outputs, and technical explanation are prepared.
- [ ] Public GitHub repository, prototype brief, technologies, demo video, and required-template deck are ready for the submission workflow.
- [ ] Exact cutoff, video/upload limits, resource disclosures, and participation requirements have been checked against participant resources.

Suggested demo sequence: show the input repository and one request; run or replay the factory with its mode visible; show the baseline/reference/removal matrix; expose an incomplete implementation rejected by a relevant assertion; show a different task family and portability evidence; finish with the portable task package and measured factory report. Prepare a recorded fallback for slow builds or provider outages.

## 15. First actionable backlog

Begin with these tickets; none requires an organizer repository:

1. **Define contracts and run storage.** Implement the core records, revision/hash rules, event log, and resume semantics. Done when an edited contract invalidates old acceptance evidence.
2. **Create two fixture bases and reference assets.** Keep normal repository context separate from hidden answers. Done when both bases build and their known task matrices are established.
3. **Implement the sandbox runner and result normalization.** Done when assertion failures, empty runs, collection errors, and timeouts are correctly separated and logged.
4. **Implement the acceptance engine.** Done when known-good tasks pass and the curated negative cases fail for the right reasons.
5. **Add replay construction and provisional export.** Done when a self-contained fixture package preserves the matrix through the chosen harness.
6. **Add live generation and semantic diversity filtering.** Done when an evidence-grounded fixture candidate is constructed, checked, accepted or rejected, and reported without silent manual edits.

The result before release should be a functioning development factory with honest fixture evidence. The result after release should be the same factory producing defensible tasks from the organizer's repositories, with final-format packages and a reproducible submission.
