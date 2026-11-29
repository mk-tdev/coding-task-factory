# Coding Task Factory research

Initial research: 15 November 2026. Updated with the explainer session on 19 November and local MVP verification on 29 November 2026, Asia/Singapore.

Build a repository-grounded factory for software-development tasks, with executable evidence that each accepted task is achievable and meaningfully graded. The 19 November session explicitly allows new features, changed behavior, and bug fixes, and expects reuse across repositories. Start with additive features on one repository, while keeping repository setup and task kinds configurable. The strongest contribution would be the quality controls around generation: explicit behavioral contracts, tests written from those contracts, deliberately incomplete implementations, and reproducible acceptance reports.

The original [challenge brief](challenges) is preserved. This research concerns Coding Task Factory only.

## Reading order

| File | Purpose |
| --- | --- |
| [01 Track requirements](01-track-requirements.md) | Required outputs, interpretation, and unresolved organizer inputs |
| [02 Harbor documentation](02-harbor-documentation.md) | Current task interface, verifier isolation, artifacts, configuration, and commands |
| [03 Prior work](03-prior-work.md) | SWE-bench, SWE-smith, SWE-gen, recent benchmark audits, and differentiation |
| [04 Proposed factory](04-proposed-factory.md) | Recommended generation strategy, intermediate contracts, pipeline, and examples |
| [05 Validation and evaluation](05-validation-and-evaluation.md) | Acceptance gates, incomplete implementations, grading, metrics, and evidence |
| [06 Hackathon execution](06-hackathon-execution.md) | Build sequence, prototype scope, risks, and demo |
| [07 Source register](07-source-register.md) | Primary documentation and research sources consulted |
| [08 Session clarification](08-session-2026-11-19.md) | Announced rubric, deadlines, deliverables, broader task scope, and corrections to earlier assumptions |
| [09 Detailed implementation plan](09-implementation-plan.md) | Architecture, pre-release backlog, repository onboarding, acceptance gates, milestones, and submission checklist |
| [10 Implementation progress](10-implementation-progress.md) | Working foundation slice, completed verification, boundaries, and next implementation steps |
| [11 Sandbox and acceptance](11-sandbox-acceptance.md) | Docker execution, normalized reports, fixture-only acceptance policy, and end-to-end verification |
| [12 Local MVP](12-local-mvp.md) | Current construction, repository adapter, Harbor export, 115-test verification, saved evidence and remaining submission work |
| [13 Live open-source pilot](13-live-open-source-pilot.md) | Live appdirs generation, rejected attempts, bounded test repair, 133-test verification and Harbor evidence |
| [14 Second repository campaign](14-second-repository-campaign.md) | Three live addict tasks, root-level discovery, repaired failures, current verification and dataset evidence |
| [15 Automated campaigns](15-automated-campaigns.md) | Batch CLI, shared budgets, checkpoints, automatic stage repairs and live cross-repository proof |
| [16 Fresh cross-repository campaign](16-fresh-cross-repository-campaign.md) | All-fresh initial generation, preserved failures, reconnect handling, contract review and corrective generation |
| [17 Submission requirements and slides](17-submission-requirements-and-slides.md) | Supplied written constraints, all 11 template slides, session conflicts and remaining implementation gaps |
| [Full session transcript](sessions/2026-11-19-transcript.md) | User-supplied source preserved verbatim, including timestamps and transcription errors |

## Current organizer guidance

The supplied submission guide is now available and reviewed. It requires exactly
one of Click/Zod/JsonCpp, five distinct tasks on that repository, and Harbor 0.25.x.
It explicitly excludes bug fixes, conflicting with the earlier session. Use
[the submission readout](17-submission-requirements-and-slides.md) for current
planning constraints and the inspected presentation template. The session-derived
schedule and rubric below retain their original attribution.

The session announces prototype submissions closing on 6 December 2026 and the finale on 20 December. Its rubric is 25% working repeatability, 25% validity and evidence, 20% meaningful variation, 15% originality and engineering judgment, and 15% practical impact and communication. A public GitHub link, demo video, and the organizer's presentation template are expected. See [timestamped session notes](08-session-2026-11-19.md) for details and unresolved fields.

**Event correction:** this is the nationwide Hack2skill program. The NYC Innodata event linked during the initial research is a different event and does not establish this program's rules. The session updates team size to 1–4; indexed public program content still says 3–4, so retain that conflict until the portal or organizers resolve it.

## Decisions supported by this research

- Treat the supplied repository and its exact starting version as the foundation of every task; keep repository adapters replaceable.
- Begin with additive behavior grounded in existing interfaces. Bug fixes are also permitted by the session; assess realism and evidence rather than excluding them by category.
- Freeze an explicit contract before building the reference implementation and hidden tests.
- Make execution determine acceptance; use model reviews to find problems and propose repairs.
- Include requirement-level evidence that incomplete behavior is rejected and existing behavior remains intact.
- Keep generation, validation, and benchmark evaluation as separate recorded stages.

## Harbor compatibility finding

The separate `harbor-framework/docs` repository is archived. The active documentation is linked from the Harbor homepage and has source under `harbor-framework/harbor/docs-mintlify`. Use that documentation alongside the organizer's pinned installation. [Archived repository](https://github.com/harbor-framework/docs), [current documentation](https://docs.harborframework.com/)

The 29 November implementation pins and tests public Harbor `0.27.0` with task schema `1.4`. This does not establish the organizer's installed version. The earlier research observed `0.26.0` on 15 November. [Task configuration](https://docs.harborframework.com/tasks/configuration.md), [tested release](https://pypi.org/project/harbor/0.27.0/)

## Scope and verification status

The workspace contains the challenge brief, supplied transcript, implementation, lockfiles and executable development cases. Live experiments cover appdirs and three task families on addict, with rejected attempts retained. A local runner automates batches, diagnosis, bounded stage repairs, export, Harbor verification and audited resume. Version 0.5.1 passes 157 Docker-enabled tests. A fully fresh initial run and explicit corrections produced four reviewed tasks with 76 final observations and eight passing Harbor 0.27.0 trials. The supplied starter-repository list, written guide and slide template have now been reviewed. A compliant designated-repository dataset and Harbor 0.25.x adapter remain unimplemented. See the [fresh campaign record](16-fresh-cross-repository-campaign.md) for development evidence and [the submission readout](17-submission-requirements-and-slides.md) for remaining gaps.

Examples, acceptance targets, proposed schemas, and implementation time allocations are engineering recommendations. Organizer announcements in the session notes are attributed separately. Earlier notes retain their research dates; current Harbor compatibility was rechecked on 29 November and verified against the pinned release. Live documentation and main branches can change.

- [18 — Click submission, recovery and publication](18-click-submission-and-publication.md)
