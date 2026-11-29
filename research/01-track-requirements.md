# Coding Task Factory requirements

Sources: the supplied [challenge brief](challenges) and [19 November session clarification](08-session-2026-11-19.md), with timestamps into the preserved transcript. The brief emphasizes feature development; the session explicitly includes changed behavior and bug fixes. The relevant program is the [nationwide Hack2skill hackathon](https://hack2skill.com/event/innodata/). The NYC event linked in the initial research is a different event.

## What the factory must produce

| Requirement from the brief | Concrete artifact to build | Evidence to retain |
| --- | --- | --- |
| One reusable generation strategy, reusable across repositories per the session | Generic orchestration with replaceable repository build/test configuration | Multiple accepted tasks plus evidence of portability |
| Realistic feature-development tasks | User-facing requests grounded in existing code and conventions | Relevant interfaces, use case, and explanation of genuinely new behavior |
| Clear and achievable requirements | Task instruction plus a behavioral contract | Requirement identifiers and examples resolving edge cases |
| Reference implementation | A patch and script that apply it to the declared base | Successful clean reference run |
| Tests for the new feature | Hidden behavioral tests | Expected failures on the untouched base and passes on the reference |
| Protection of existing functionality | Trusted regression checks | Baseline and reference regression results |
| Starting repository version | Immutable commit identifier or organizer-provided snapshot identity | Source provenance and snapshot checksum |
| Supplied task interface | Valid task package matching the supplied Harbor version | Format checks and end-to-end harness logs |
| Compatible runtime and dependencies | Reproducible agent and verifier environments | Dependency locks, platform, image identity, build logs |

## What counts as feature development

A suitable task extends behavior: adding a supported serialization format, a configurable ordering mode, another parser input form, or a new CLI capability. Which of these is appropriate depends on the actual repository.

The baseline should remain a working application. Its existing tests should pass before generation. New feature tests may fail because the requested behavior does not exist yet, including an intentional missing public interface. Unrelated import errors, missing dependencies, syntax errors, and broken test discovery do not establish a useful feature gap.

The session also permits realistic bug fixes and behavior changes (6:14–6:48). Their requirement-specific tests should reproduce the incorrect behavior, then pass after the fix. Deliberately injecting faults can generate repair tasks, but an arbitrary deletion or syntax error does not establish realism. Additive features remain our proposed first family, not an organizer restriction.

## The reusable strategy

Recommended strategy: **extend a supported behavior along one explicit dimension while preserving its current defaults**.

The factory first discovers extension points and existing conventions, then selects a task family, defines an executable contract, implements it, and subjects the resulting package to the same acceptance gates. Reuse within a repository is demonstrated by different interfaces or requirements. The session additionally expects switching repositories (6:54–7:28), so build/test recipes and source acquisition must be configuration rather than repository-specific orchestration code. Demonstrating the same factory on a second repository is our suggested evidence strategy; the speaker did not require generating on all three planned choices.

Examples of meaningful dimensions include input format, ordering policy, filtering semantics, validation rules, and output representation. Three differently named sort tasks are less persuasive than three well-verified extensions that exercise distinct integration points.

## Evaluation implications

The brief explicitly requires validation evidence. A reference implementation passing its own tests is necessary but insufficient: tests must also detect missing and incorrect behavior. Deliberately incomplete variants provide direct evidence of that requirement.

Running coding models is useful for assessing task clarity and difficulty. The local Coding brief does not explicitly prescribe a number of models, task count, pass-rate target, or repeated-trial budget. Set these as project choices and distinguish them from organizer requirements.

The session supplies the judging weights: working repeatability 25%, validity and evidence 25%, meaningful task variation 20%, originality and engineering judgment 15%, and practical impact and communication 15% (16:07–19:13). Multiple cosmetic variants do not establish strong diversity. Manual reference-code review is a method participants may choose, not a mandatory procedure stated by the speaker (40:08–41:10).

Do not optimize for the lowest solver pass rate. A hard task can be valuable; an ambiguous task or broken environment is invalid regardless of difficulty.

## Inputs to resolve when implementation starts

| Input | Why it matters | Useful work before it is available |
| --- | --- | --- |
| Supplied repository and starting version | Determines build, tests, feature opportunities, and package layout | Define the factory's input and evidence schemas |
| Example package and Harbor version | Determines exact configuration and verifier behavior | Read current docs and record compatibility risks |
| Final submission fields and task template | Rubric and main deliverables are announced; exact schema, counts, and upload limits remain pending | Prepare source, documentation, examples, evidence, public GitHub link, demo video, and the required deck template |
| Available agents, credentials, and budget | Determines feasible solver evaluation | Validate tasks with baseline, reference, and incomplete variants first |
| Execution platform and network constraints | Determines container builds and agent installation | Plan separate dependency-build and evaluation phases |

These inputs are implementation dependencies, not reasons to postpone the generation and validation design.

The session announces submission closing on 6 December 2026 and the finale on 20 December. The exact closing time and timezone were not stated. See the [session notes](08-session-2026-11-19.md) for participation changes and unresolved organizer details.
