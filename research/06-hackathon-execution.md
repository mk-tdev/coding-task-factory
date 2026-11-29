# Hackathon implementation and demonstration plan

Build a complete path from a supplied repository to an accepted Harbor task before expanding generation volume. The proposed showcase is three to five distinct feature tasks, with one generated live if runtime permits. These counts are project targets, not organizer requirements.

Updated for the [19 November explainer session](08-session-2026-11-19.md): the announced prototype deadline is 6 December 2026, finalists are expected 7–14 December, mentor connects begin 15 December, and the finale is 20 December. The exact submission cutoff time/timezone remains to be read from the portal. This is the nationwide Hack2skill program, not the NYC one-day event linked in the initial research.

The session expects reuse across repositories and permits bug fixes. Implement additive features first, but make repository setup replaceable and record task kinds. Once one repository works, demonstrate another suitable repository using the same orchestration rather than hardcoding the first repository's paths and commands.

## First implementation milestone

Produce one task with all of the following:

- A pinned, healthy repository environment.
- A feature contract tied to actual application interfaces.
- A reference source patch and hidden behavioral tests.
- Baseline, reference, regression, and incomplete-variant results.
- A runnable Harbor package and machine-readable acceptance record.

Choose the feature only after inspecting the supplied code. Preserve its existing language, framework, package manager, and test runner. Python is a reasonable option for the factory orchestrator if the team is comfortable with it, but it is not a reason to rewrite or replace the target application.

## Suggested implementation modules

| Module | Responsibility | Keep out of the first version |
| --- | --- | --- |
| Repository profiler | Source identity, build recipe, interfaces, tests | Universal semantic indexing |
| Candidate generator | Repository-grounded feature proposals | Large-scale public PR harvesting |
| Contract builder | Structured requirements and public instructions | Open-ended subjective tasks |
| Artifact builder | Reference changes and contract-derived tests | Multiple agent frameworks |
| Validator | Execution gates, variants, reports | A learned grader for correctness |
| Harbor exporter | Version-aware package assembly | Hosted publication and account management |
| Report generator | Task evidence and aggregate factory metrics | A complex dashboard |

Use persisted intermediate files and explicit state transitions. That makes it possible to resume after a failed build and to inspect why a candidate was rejected. Keep prompts and configuration versioned alongside the factory code.

## Build order

1. Inspect the supplied repository, example task, and Harbor installation. Record the base identity and executable schema.
2. Build the target environment and certify the original tests.
3. Hand-review one generated candidate and freeze its behavioral contract.
4. Generate implementation and tests in separate construction contexts.
5. Implement validation and evidence collection before generating more candidates.
6. Export and run baseline and Oracle controls through Harbor.
7. Run incomplete variants and repair or reject weak tests.
8. Apply the same pipeline to additional candidates.
9. Demonstrate portability to a second repository when available, and produce a semantic diversity report.
10. Run a small solver pilot, review outcomes, and freeze the demonstrated revision.

A manual review gate during a hackathon is compatible with a reusable automated pipeline. Record which stages require review and do not imply unattended operation if human decisions remain necessary.

## Align evidence with the announced rubric

| Weight | Focus | Concrete artifact |
| --- | --- | --- |
| 25% | Working implementation and repeatability | Clean reproduction command and repeated factory run |
| 25% | Validity and validation evidence | Baseline/reference/removal matrix, test reports, and task hashes |
| 20% | Meaningful variation | Behavioral diversity report and near-duplicate rejection examples |
| 15% | Originality and engineering judgment | Explain quality controls, reuse, tradeoffs, and failure handling |
| 15% | Practical impact and communication | Clear use case, concise demo, and an evidence-backed narrative |

These weights come from the session at 16:07–19:13. A second-repository demonstration and our particular report formats are proposed ways to substantiate the criteria, not exact organizer-mandated artifacts.

## Suggested allocation of available build time

| Portion | Focus |
| --- | --- |
| First 20% | Toolchain compatibility and healthy base environment |
| Next 30% | One complete task and functioning validation loop |
| Next 25% | Repeated generation, incomplete variants, and rejection handling |
| Next 15% | Solver pilot and failure inspection |
| Final 10% | Clean reproduction, packaging, and demo rehearsal |

If environment setup overruns, narrow the feature family and accepted task count. Preserve correctness and reproducibility gates.

## Budgeting

Let `T` be accepted tasks, `M` solver configurations, and `K` independent attempts per task. Solver evaluation requires `T × M × K` attempts before retries. Five tasks, two configurations, and three attempts means 30 solver attempts; it excludes generation, review, reference, baseline, and variant execution.

Measure the cost and duration of the first complete task. Use that measurement to cap candidate count, repair attempts, solver concurrency, and total budget. Do not invent a monetary estimate without the actual models, provider rates, token usage, and sandbox costs.

## Demo narrative

Show a real extension point in the repository, then the feature request and its behavioral contract. Display the unchanged base failing the new checks, the reference passing, and an incomplete implementation failing the exact requirement it omits. Show preserved regression results and the exported package.

Then show the factory applying the same workflow to other tasks, including a rejected candidate. If solver trials are available, show one success and one instructive failure with the associated test evidence. A recorded clean run is a sensible fallback for a slow live container build.

The most defensible pitch is: **the factory produces feature tasks with inspectable evidence of solvability, compatibility, and grader strength**.

## Main risks and responses

| Risk | Response |
| --- | --- |
| Supplied Harbor version differs from current docs | Generate and validate against the installed schema; retain a small exporter adapter |
| Reference and tests share a wrong interpretation | Contract review, separate construction contexts, and a valid alternative solution |
| Proposed feature already exists | Repository evidence check before implementation |
| Test suite is too slow | Reuse build layers and disclose a fixed regression subset if necessary |
| Tasks differ only superficially | Vary behavior and integration points; identify related task families |
| Generated references depend on live services | Prefer deterministic repository-local features or controlled fixtures |
| API or sandbox outage disrupts evaluation | Preserve local evidence and classify infrastructure errors explicitly |
| Attractive model pass rate conceals bad grading | Inspect successes, incomplete variants, and requirement coverage |

## Submission contents to prepare

Package the factory source, dependency lock, configuration, generated tasks, acceptance evidence, task provenance, and a concise reproduction guide. Include resolved runtime versions and source hashes. Do not embed credentials in exported packages.

The session specifically requests a prototype brief, technologies used, a public GitHub repository link, demo video link, and a PPT deck using the template in participant resources (30:48–31:39). Source, documentation, working prototype, and demo are all expected (42:01–42:10). Obtain the official deck template before building the presentation. Preparing these artifacts does not automatically authorize publishing them.

The exact archive format, required task count, video duration, final package schema, security/performance task restrictions, and usage limits remain to be resolved from organizer resources. The rubric weights and main deliverables are now known from the session. Team size is announced as 1–4, including solo entries; indexed public site content still says 3–4, so check portal behavior if that affects the submission.
