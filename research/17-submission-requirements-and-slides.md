# Submission requirements, template review and implementation gaps

Reviewed 29 November 2026, Asia/Singapore. This is a readout of the supplied
submission resources and the current implementation. No source implementation,
Google document or Google presentation was changed. Nothing was published.

## Sources inspected

- [Local submission notes](../submission/submission-info.txt).
- [Local Markdown guide](<../submission/Innodata AI Hackathon - Participant Submission Process and Guidelines.md>).
- [Local four-page PDF](<../submission/Innodata AI Hackathon - Participant Submission Process and Guidelines.pdf>), including a visual review of every page.
- [Live participant guide](https://docs.google.com/document/d/1dk_C057AJFQsL5UzmNZ1YoQB7AWSml7go0NUrX-UrCM/edit), read through the Google Drive connector. Its substantive requirements agree with the supplied local guide.
- [Live presentation template](https://docs.google.com/presentation/d/1fXZJ86GvJ-UnR4C7CkeWoTnzNqC7-gznV7efty8Su50/edit), including full presentation data, text, speaker notes and visual previews of all 11 slides. The speaker notes contain no additional instructions.

Read-only template snapshots, a design catalog, slide previews and PDF page
renders are retained in `artifacts/submission-review`. The connector's PDF export
could not materialize a local file, so native slide previews supplied visual
inspection instead. No template copy or completed submission deck was created.

## Requirements for Coding Task Factory

| Area | Written submission requirement |
| --- | --- |
| Factory | Automated pipeline producing realistic feature-development tasks; reliability takes precedence over manual output correction |
| Repository | Choose exactly one of `pallets/click`, `colinhacks/zod`, or `open-source-parsers/jsoncpp` |
| Starting state | Real, recent, stable commit, preferably a release; existing build/tests pass; every task starts from the pristine repository |
| Task scope | New features or changes to existing behavior; bug fixes explicitly excluded |
| Variation | Five substantively different tasks from the same chosen repository; renamed or reworded tasks do not count |
| Novelty | Generated features must not already exist upstream |
| Identity | Full 40-character Git commit in `task.toml` under `base_commit` |
| Execution | Repository's native language, dependencies and test runner inside Docker |
| Harbor | Version 0.25.x, installed with `pip install "harbor==0.25.*"` |
| Packaging | `instruction.md`, `solution/`, `tests/`, `environment/`, `task.toml` |
| Test inventories | Include `tests/fail_to_pass.json` and `tests/pass_to_pass.json`, alongside feature/regression checks and runners |
| Environment | Dockerfile builds the repository starting at the recorded commit |
| Metadata | Repository details, base commit and licensing in task metadata |
| Baseline | `nop` reward 0.0: original regressions pass, new feature checks fail |
| Reference | `oracle` reward 1.0: original regressions and new feature checks pass |
| Reward | Any regression failure yields 0; otherwise use the fraction of passing feature checks, reaching 1 when all pass; an environmental crash has null reward |
| Models | Any coding agent/model allowed, with tools/models declared; keys in environment variables and usage within event limits |

Native repository commands stated in the guide:

| Repository | Language | Setup and tests |
| --- | --- | --- |
| [Click](https://github.com/pallets/click) | Python | `pip install -e .`, `pytest` |
| [Zod](https://github.com/colinhacks/zod) | JavaScript/TypeScript | Node.js, `pnpm install && pnpm build`, `vitest` |
| [JsonCpp](https://github.com/open-source-parsers/jsoncpp) | C++ | Compiler, CMake, `ctest` |

The guide gives these Harbor validation command shapes:

```bash
harbor run -p <task_dir> -a nop -k 1 -o <out_dir> --no-delete -y
harbor run -p <task_dir> -a oracle -k 1 -o <out_dir> --no-delete -y
```

These are organizer-provided commands, not commands reverified against a local
0.25.x installation in this review. Exact available patch versions, flags and task
schema still need testing when implementing the adapter. Do not assume our 0.27.0
schema 1.4 exports are compatible merely because their top-level folders match.

## Submission deliverables and administration

The written guide requires runnable source with setup/execution instructions,
inspectable task packages tied to commits, validation logs/metrics/failure cases
and documented manual fixes, technical documentation, and an end-to-end demo
video. Mutation testing is strongly recommended. Technical documentation must
explain assumptions, design decisions, reused components, models and task variation.

The guide allows teams of 1–4, including solo participants, and states a live
finalist presentation on 20 December. It does not provide the prototype deadline,
exact cutoff/timezone, upload fields, video duration, archive limits or numeric
judging weights. The earlier session announced 6 December 2026 for prototype
submission and gave percentage weights; those remain separately attributed
session information rather than newly confirmed portal rules.

The earlier session also requires a public GitHub link, demo link and the supplied
presentation template. Existing instructions to keep work local still apply;
reading these requirements does not authorize publishing.

## Conflicts with the earlier session and research

| Topic | Earlier working guidance | Supplied written submission guide | Planning consequence |
| --- | --- | --- | --- |
| Bug fixes | Session explicitly allowed them | Explicitly out of scope | Use feature/behavior-change tasks for submission and retain the conflict in the record |
| Repositories | Open-source pilots while organizer targets were unavailable | Three named repositories, exactly one selected | Appdirs/addict remain development evidence |
| Dataset size | Small pilots exercised implementation | Five distinct tasks from one chosen repository | Four tasks across two other repositories do not satisfy this requirement |
| Harbor | Public 0.27.0/schema 1.4 verified locally | 0.25.x specified | Implement and verify the organizer adapter separately |
| Presentation | Required template not yet inspected | Linked 11-slide template now inspected | Use its native structure and replace sample content |

For implementation planning, apply the explicit written submission constraints
until organizers clarify the session conflict. This is a conservative engineering
decision, not evidence that the guide was published after the session. Preserve
historical research and measured pilots rather than rewriting their scope.

## Current implementation gaps

Version 0.5.1 has 157 passing Docker-enabled tests and a reviewed four-task
development dataset with 76 acceptance observations and eight passing Harbor
0.27.0 trials. These results support the pipeline's development record. They do
not establish conformity with the supplied submission interface.

| Requirement | Verified current behavior | Work remaining |
| --- | --- | --- |
| Designated repository | Live tasks target appdirs/addict | Onboard one allowed repository and validate its pristine Git commit |
| Native setup/runner | `read_repository` rejects install/build commands and accepts dependency-free Python/unittest only | Add sandboxed installation and pytest support for Click, or a larger adapter for another allowed repository |
| Five feature tasks | Latest dataset has four tasks across two development repositories; includes bug-fix tasks | Generate five distinct permitted tasks on one designated repository, each independently starting from its base commit |
| Git provenance | Snapshot tree hashes, with upstream commits recorded externally in pilot research | Bind repository URL, full Git commit and license to ingestion, run evidence and task metadata |
| Harbor interface | Exporter and verifier pin 0.27.0/schema 1.4 | Build/test a 0.25.x adapter and run five nop plus five oracle trials |
| Inventory files | Exports use `tests/inventory.json` | Emit the two specified SWE-bench-style JSON inventory files with native pytest IDs |
| Environment provenance | Dockerfile copies a frozen source snapshot | Make the build reproduce or verify the recorded pristine Git commit and required dependency installation |
| Reward semantics | Export verifier gives only 0 or 1 | Implement fractional feature rewards and preserve environment-crash distinction |
| Metadata | Current exported TOML lacks `base_commit`, repository URL and license fields | Add and validate organizer-required metadata against the tested Harbor schema |
| Deliverables | Source, research and development logs exist | Produce the compliant dataset, finalize technical explanation, fill template and record demo; publish only when authorized |

Current code inspected: `repository.py` adapter restrictions; `exporter.py` Harbor
pin, TOML generation, copied-source Dockerfile, inventory writer and binary reward
logic; `harbor.py` trial verification. No migration was performed during this readout.

Click is the recommended next target because it uses Python and can reuse the
existing factory/storage/repair architecture. This is an inference from the guide
and current implementation. It still needs a real pytest adapter and dependency
setup; being Python alone does not make it supported today.

## Presentation template: all 11 slides

The native deck is titled **Innodata | IDEA SUBMISSION** and uses a 720×405-point
16:9 canvas. It has organizer-branded cover/closing imagery, black title banners,
white content areas, a colored footer and League Spartan typography. Ordinary
body text is generally 18 pt, with some 16 pt guidance text. Preserve the design
when filling a copy rather than replacing it with an unrelated deck.

| Slide | Existing topic | What our submission should contain |
| --- | --- | --- |
| 1 | Team name, team leader, problem statement | Confirmed team details and Coding Task Factory; do not invent participant names |
| 2 | Brief about the idea | Repository-to-task pipeline for Track 1 only, with executable acceptance evidence |
| 3 | Opportunity, differentiation and USP | Concrete problem and the evidence lifecycle: independent tests, behavioral variants, alternative implementations, bounded repair and provenance |
| 4 | Solution features | Implemented CLI/campaign/storage/validation features, with final native-runner support accurately stated |
| 5 | Process or use-case diagram | Actual flow from pinned base through contract, separate writers, validation/repair and accepted export |
| 6 | Wireframes/mock diagrams, explicitly optional | Actual CLI/report screenshots or a simple workflow illustration; do not claim a web dashboard exists |
| 7 | Architecture diagram | Provider, generation stages, run store, repository adapter, Docker execution, acceptance and Harbor export boundaries |
| 8 | Technologies | Actual Python/Pydantic/Typer/Docker stack, native pytest runner once implemented, exact Harbor version and declared model/provider choices |
| 9 | Estimated implementation cost, explicitly optional | Recorded call/token/time usage and known USD-accounting limits; do not label subscription usage free |
| 10 | Hackathon-specific requirements | Five-task results, validation matrix, failure/repair evidence and final source/demo/documentation links when available |
| 11 | Branded thank-you image | Preserve the closing artwork |

The template already contains example prose, including synthetic images,
multimodal APIs, Claude Code, a web dashboard and strong leakage-prevention claims.
Those are sample contents, not requirements to build both tracks or use Claude.
The written guide explicitly allows any declared model. Replace sample prose with
our actual implementation and measured evidence, and remove unsupported claims.

The template is mandatory according to the earlier session. Slides 6 and 9 label
their subjects optional; this review does not infer permission to discard the
template or invent an overall slide-count limit beyond the 11-slide source.

## Next implementation sequence

1. Choose Click as the working target, pin a real recent stable commit, record its
   Git/license identity and establish a passing native pytest baseline in Docker.
2. Add isolated dependency setup, pytest reports/IDs, protected original tests and
   separate feature inventories without introducing host execution of target code.
3. Implement the Harbor 0.25.x package/reward interface and test its specified
   metadata, inventory files, baseline/oracle behavior and environment failures.
4. Generate five feature/behavior-change tasks from that pristine commit, checking
   upstream novelty and substantive variation. Retain automated and manual repairs.
5. Prepare the technical explanation, template-based slides and recorded demo from
   that compliant evidence. Keep earlier pilots clearly labeled as development.
6. Confirm portal-specific fields and cutoff details before final upload. Publishing
   remains a separate, explicitly authorized action.
