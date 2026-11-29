# Prior work and implications for Coding Task Factory

The closest precedents show that task generation is already a developed area. Our proposed first implementation focuses on feature additions, with stronger evidence of specification and grader quality. The [19 November session](08-session-2026-11-19.md) also permits bug fixes and behavior changes, making repair-task generators more directly relevant than the initial brief suggested. Scale claims alone would be difficult to distinguish from existing systems.

## SWE-bench evaluation

SWE-bench evaluates repository patches in containerized environments. Its harness records test results and distinguishes completed grading from errors that prevent evaluation. Borrow its emphasis on a reproducible base and executable outcomes. [Evaluation guide](https://www.swebench.com/SWE-bench/guides/evaluation/)

The useful transition is twofold: feature checks fail before implementation and pass afterward; regression checks pass in both states. Do not infer that a patch is correct merely because a harness process completed.

For our factory, attach the exact requirement, test identifiers, and before/after outcomes to each transition. This makes it possible to explain why an example is a feature-development task and why the grading result is meaningful.

## SWE-smith

SWE-smith synthesizes software engineering tasks by modifying working code to break existing tests. Its research release covers tens of thousands of instances across many Python repositories. It is principally a source of repair tasks and training data. [Project](https://swesmith.com/), [paper](https://arxiv.org/abs/2504.21798)

Its key architectural lesson is to establish the execution environment before creating task instances. Reusing one working repository environment avoids repeatedly reconstructing historical installations. Methods include code perturbation and undoing changes. [Authors' technical explanation](https://swesmith.com/blog.html)

Apply that lesson here: certify the supplied repository once, then generate additive extensions at its pinned base. Reuse the dependency layers and build recipe. Each task still needs its own immutable inputs and validation evidence.

Synthetic bug injection is an available repair-task strategy under the broader session scope. Our recommendation remains to start with additive features; consider repair generation later if it produces realistic problems and demonstrably correct graders. This is a project prioritization choice, not an eligibility rule.

## SWE-gen

SWE-gen converts merged GitHub PRs into Harbor tasks. Its README describes language detection, container creation, reversed changes, and NOP/Oracle validation. It also has analysis stages distinguishing valid successes, suspicious successes, task problems, agent problems, and harness errors. These are useful implementation precedents, not evidence that every generated task is sound. [Project README](https://github.com/abundant-ai/SWE-gen)

Its advertised workflow is centered on reconstructing bug fixes from public PRs. Its own documentation also contains older Harbor command spellings, reinforcing the need to validate integrations against a pinned toolchain.

Using SWE-gen wholesale remains conditional: the organizer supplies repository choices, and public PR history may be unavailable. Its repair emphasis is compatible with the session's broader scope. Borrow the package construction and execution-gate ideas; evaluate direct reuse after the actual repositories and final interface arrive, and disclose reused components.

## Benchmarks named in the session

The speaker additionally names SWE-bench Verified and LiveCodeBench. Verified was created by screening existing SWE-bench examples; it was not a set of 500 newly authored, guaranteed unseen tasks. Its original announcement acknowledges public-source contamination risk. [Original Verified announcement](https://openai.com/index/introducing-swe-bench-verified/)

LiveCodeBench collects contest problems over time and uses release dates to support temporal evaluation slices. Borrow the provenance and freshness discipline, while recognizing that contest problems are different from repository-change tasks. Avoid using an approximate count from the session as its current size. [LiveCodeBench](https://livecodebench.github.io/)

## Why passing the gold patch is insufficient

A July 2026 OpenAI audit of SWE-Bench Pro identifies overly strict tests, underspecified prompts, low-coverage tests, and misleading instructions. The authors estimate roughly 30% of tasks in that audited benchmark are broken and retract an earlier recommendation to adopt it. This is evidence about the audited benchmark, not a universal defect rate for coding tasks. [Audit and methodology](https://openai.com/index/separating-signal-from-noise-coding-evaluations/)

Implication for our design: test both directions of grader reliability. Reject incomplete behavior, and accept valid alternative implementations. A reference implementation and tests written together can share an incorrect interpretation of a vague requirement.

The response should be a requirement-to-test map, independent contract review, deliberate incomplete implementations, and inspection of solver successes as well as failures. A second model agreeing is useful evidence of review, but is not independent proof of behavioral correctness.

## Recent benchmark maintenance

SWE-Bench Pro V2's November 2026 revision describes agent-assisted audits, expert adjudication, blind reimplementation, network restrictions, and clean-container patch regrading. Its lesson is methodological: evaluate the submitted code against a clean base and verify that instructions can be followed without privileged knowledge. Do not transfer its published performance numbers to our future tasks. [Version 2 paper](https://arxiv.org/abs/2610.24206v2)

This also argues against relying on old leaderboard scores as a difficulty target. Model capability, agent scaffolds, task revisions, and execution policies all change the result.

## Strategy comparison

The following is a project assessment, not a measured ranking.

| Strategy | Fit to the supplied brief | Strength | Limitation | Decision |
| --- | --- | --- | --- | --- |
| Unconstrained generation of requests, patches, and tests | Partial | Fast first example | Artifacts can agree with each other while missing the intended behavior | Use only to propose candidates |
| Inject bugs into a working repository | Permitted repair direction under the session scope | Cheap executable repair tasks | Artificial faults may lack realism or meaningful behavioral diversity | Optional later family; additive features first |
| Mine historical PRs | Conditional | Real development history and possible test pairs | History availability, environment reconstruction, contamination, bug-heavy distribution | Optional inspiration |
| Remove an existing feature | Conditional repair/completion direction | Known implementation and tests | May leave an artificial or broken starting point | Evaluate realism and disclose how the task was constructed |
| Generate additive extensions from existing interfaces | Strong | Fits a working base and real development needs | Requires careful behavioral specification | Recommended |

## Defensible differentiation

Proposed claim: a factory that generates additive tasks from a supplied working repository and admits them only with requirement-level correctness evidence.

The differentiators to demonstrate are:

1. Repository evidence explaining why the feature belongs in the application.
2. A frozen contract linking visible requirements to grading behavior.
3. Execution results for baseline, reference, incomplete variants, and regressions.
4. An alternative valid implementation on at least one example.
5. Rejection reports showing the factory can discard weak candidates.

Describe these as the focus of this prototype. A broad claim of being the first automated coding-task generator would be contradicted by the prior work above.
