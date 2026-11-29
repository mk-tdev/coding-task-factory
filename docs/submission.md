# Submission working brief

Local prototype handoff: 29 November 2026. Publishing is deferred at the user's
request. This document supplies material for the organizer template; it does not
replace that mandatory template.

Submission resources are now supplied and reviewed. The written guide requires
five distinct feature/behavior-change tasks from exactly one of Click, Zod or
JsonCpp using Harbor 0.25.x. It explicitly excludes bug fixes, conflicting with
the earlier session. Current appdirs/addict and Harbor 0.27.0 results below are
development evidence. The inspected template has 11 slides. See the
[requirements, slide outline and gap analysis](../research/17-submission-requirements-and-slides.md)
before preparing final deliverables.

Live pilot update: version 0.3.0 now has 133 passing tests and a real appdirs task
that passes 20 factory observations plus Harbor nop/oracle checks. It required one
explicit model-written test repair after two rejected attempts. See the
[live pilot report](../research/13-live-open-source-pilot.md) for the full evidence.
The earlier replay measurements below remain a separate development record.

Second-repository update: version 0.4.0 has 135 passing tests. Three task families
on addict pass 56 factory observations and all six Harbor baseline/reference
trials; two required a one-call test repair. See the
[second-repository campaign](../research/14-second-repository-campaign.md) for
that run's result, failure record and limitations.

Automation update: version 0.5.0 passes 150 tests with Docker enabled and adds
local batch campaigns with shared budgets,
automatic diagnosis, bounded test/reference/control repair, and audited resume.
The live automation experiment accepted three tasks across appdirs and addict,
with 60 final Docker observations and six passing Harbor trials. It used two fresh
generations plus a retained failed task, then an explicit recovery batch. Both
initial failures and repair lineage remain recorded. See the
[automation report](../research/15-automated-campaigns.md) for that experiment.

Fresh-generation update: version 0.5.1 passes 157 Docker-enabled tests. An all-fresh
four-task batch exposed generated-test errors, a contradictory contract example,
and overly strict reconnect handling. Preserved failures, fresh replacement
generation and bounded repairs produced four reviewed tasks with 76 final Docker
observations, 14 detected variants and eight passing Harbor trials. Resume made
no new model calls. See the
[fresh campaign report](../research/16-fresh-cross-repository-campaign.md) for the
complete result and the distinction between fresh generation and final collection.

## Project name

**Coding Task Factory — executable evidence before export**

## Short description

A repository-grounded coding-task factory that freezes behavioral requirements,
constructs solutions and tests separately, probes incomplete implementations, and
exports only tasks supported by reproducible execution evidence.

## Problem and approach

Generating an instruction, reference patch and tests is insufficient to establish
that a task is useful. A reference may break existing behavior; tests may pass an
incomplete implementation, miss a required edge case, or reject a different valid
solution. Model confidence does not resolve those problems.

The factory turns those questions into executable controls. It hashes the base
repository, freezes a contract, constructs reference and tests through separate
requests, and runs clean container observations on the baseline, reference,
removed feature, behavioral variants and a valid alternative. It retains rejected
attempts and blocks export when evidence is stale. Portable Harbor packages then
undergo nop/oracle trials through the public interface.

## Implemented prototype

- CLI, strict JSON contracts, immutable run storage and stale-evidence propagation.
- Bounded ingestion/profiling for local Python/unittest repositories.
- Four-stage authored replay and optional Responses API construction, with explicit
  call/cost/time accounting and separate reference/test contexts.
- Fresh Docker observations, structured per-test reports, and executable fixture
  and local-repository acceptance policies.
- Pinned Harbor export with explicit candidate-artifact transfer into a separate
  verifier, package hash checks, lint and per-trial reward inspection.
- Reproducible demo, test suite, build artifacts and a prepared CI workflow.
- Local multi-repository campaigns with shared durable call/time/cost accounting,
  bounded stage repairs and checkpoints that avoid repeating unknown model calls.

## Measured local evidence

The original authored-replay release record is in `research/12-local-mvp.md`; its
raw outputs remain locally in
`artifacts/final-demo`, `artifacts/final-harbor`, and `.factory`.

- 115 passing tests with Docker enabled.
- Two authored development tasks on different repository layouts, each passing
  nine acceptance gates with 18 fresh-container observations.
- Three incorrect variants rejected per task, feature-removal controls detected,
  and different valid implementations accepted.
- Harbor lint with no findings; two nop rewards of 0 and two oracle rewards of 1,
  without trial exceptions and with separate verifier environments.

These figures describe the original authored development evidence. Later live
Codex pilots and the automated campaign are recorded separately in research
reports 13–15. Subscription USD cost remains unknown; the Responses API provider
has not had a live pilot. No organizer-supplied target repository has been validated
in this workspace.

## Technology

Python 3.12+, Pydantic, Typer, pytest, uv, Docker, standard-library HTTP transport,
optional OpenAI Responses API, Harbor 0.27.0 / task schema 1.4. Factory dependencies
are in `uv.lock`; the locally tested Harbor tool environment is pinned separately
in `tools/harbor-requirements.txt`.

## Engineering contribution

The distinguishing implementation is the evidence lifecycle: requirement-level
controls, a passing alternative, infrastructure-aware normalization, immutable
provenance and export refusal after input changes. Existing task-generation work
informs the design; the project does not claim invention of synthetic coding tasks.

## Presentation material to fit into the supplied template

1. Problem: convincing task artifacts can still contain invalid grading logic.
2. Workflow: base snapshot → contract → separate writers → controls → acceptance.
3. Working demo: two repository layouts and one consistent CLI.
4. Evidence: baseline/reference/removal/variants/alternative matrix and Harbor rewards.
5. Engineering: source hashes, immutable logs, fresh containers and stale-stage refusal.
6. Impact and scope: auditable task construction, explicit adapter limits and next
   organizer-repository validation.

## Before submitting

- Implement native setup/test support for a designated repository (Click is the
  proposed Python target), and verify the supplied Harbor 0.25.x interface.
- Pin a pristine stable Git commit, prove its original tests pass, generate five
  distinct permitted tasks and verify all five nop/oracle pairs. Include required
  commit/license metadata, test inventory files and fractional reward semantics.
- Inspect contract quality, upstream novelty and substantive variation, retaining
  every failure and repair. Existing pilots do not establish submission conformity
  or calibrated model difficulty.
- Fill the supplied deck template and record the demonstration using the runbook.
- Publish the source to the selected public GitHub repository when authorized,
  check hosted CI, and add the public repo and video URLs to the submission form.
- Confirm the exact deadline/cutoff in the submission portal. The supplied session
  announced 6 December 2026; its precise cutoff/timezone was not supplied here.

No deck/video/public URL or organizer acceptance is claimed as completed.
