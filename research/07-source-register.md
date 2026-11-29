# Source register

Harbor and prior-work sources were consulted on 15 November 2026. The supplied session transcript, event identity, and benchmark clarifications were added on 19 November. Links to live documentation and GitHub `main` are mutable. The examples have not been runtime-tested against Harbor. Read the installed schema before translating them into production task packages.

## Challenge and primary task documentation

| Source | What it establishes |
| --- | --- |
| [Local challenge brief](challenges) | Detailed requirements supplied for this hackathon |
| [Session transcript](sessions/2026-11-19-transcript.md) | User-supplied source for 19 November announcements, rubric, and Q&A |
| [Session notes](08-session-2026-11-19.md) | Timestamped interpretation, unresolved points, and changes to our plan |
| [Hack2skill program](https://hack2skill.com/event/innodata/) | Relevant nationwide program; indexed public schedule corroboration, with a team-size conflict |
| [NYC Innodata event](https://innodata.com/events/innodata-hackathon-2026/) | Different event linked in initial research; not authority for this program's rules |
| [Harbor documentation index](https://docs.harborframework.com/llms.txt) | Current documentation routes |
| [Task overview](https://docs.harborframework.com/tasks/overview.md) | Package components and trial concepts |
| [Task configuration](https://docs.harborframework.com/tasks/configuration.md) | Current fields and schema version |
| [Instruction source](https://github.com/harbor-framework/harbor/blob/main/docs-mintlify/tasks/instruction.mdx) | How instructions reach the agent and outcome clarity |
| [Environment source](https://github.com/harbor-framework/harbor/blob/main/docs-mintlify/tasks/environment.mdx) | Environment specifications, images, services, and reserved paths |
| [Solution](https://docs.harborframework.com/tasks/solution.md) | Oracle reference scripts and optionality in generic Harbor |
| [Verifier](https://docs.harborframework.com/tasks/verifier.md) | Entrypoint, reward files, and verification behavior |
| [Separate verifier source](https://github.com/harbor-framework/harbor/blob/main/docs-mintlify/tasks/separate-verifier.mdx) | Mode resolution, image selection, and fresh verification environments |
| [Artifacts source](https://github.com/harbor-framework/harbor/blob/main/docs-mintlify/tasks/artifacts.mdx) | Explicit transfer and original-path restoration |
| [Lint source](https://github.com/harbor-framework/harbor/blob/main/docs-mintlify/tasks/lint.mdx) | Static checks and their limits |
| [Network policies source](https://github.com/harbor-framework/harbor/blob/main/docs-mintlify/tasks/network-policies.mdx) | Baseline/phase controls and provider limitations |

Some hosted Markdown routes were intermittently inaccessible through the browsing tool. Their first-party `docs-mintlify` source files were read instead. This does not establish an outage for ordinary browser users.

## Execution and implementation sources

| Source | What it establishes |
| --- | --- |
| [Create a task tutorial](https://docs.harborframework.com/tutorials/create-a-task.md) | Basic scaffold, reference, and Oracle workflow; some examples use older fields |
| [Dataset creation](https://docs.harborframework.com/datasets/create-a-dataset.md) | Implicit directories and explicit manifests |
| [Run a job source](https://github.com/harbor-framework/harbor/blob/main/docs-mintlify/jobs/run-a-job.mdx) | CLI run options, attempts, concurrency, and configuration |
| [Quick start source](https://github.com/harbor-framework/harbor/blob/main/docs-mintlify/getting-started/quick-start.mdx) | Local viewer and default sandbox workflow |
| [Error classification source](https://github.com/harbor-framework/harbor/blob/main/docs-mintlify/jobs/error-classification.mdx) | Failure causes, valid rewards, and retries |
| [Main CLI](https://github.com/harbor-framework/harbor/blob/main/src/harbor/cli/main.py) | Singular commands, compatibility aliases, check/lint/analyze registration |
| [Task CLI](https://github.com/harbor-framework/harbor/blob/main/src/harbor/cli/tasks.py) | Schema export and task initialization options |
| [Check and analyze CLI](https://github.com/harbor-framework/harbor/blob/main/src/harbor/cli/analyze.py) | Model-backed reviews, input paths, and structured output reports |
| [Task configuration model](https://github.com/harbor-framework/harbor/blob/main/src/harbor/models/task/config.py) | Implementation cross-check for configuration concepts |
| [Oracle source](https://github.com/harbor-framework/harbor/blob/main/src/harbor/agents/oracle.py) | Reference staging and execution |
| [NOP source](https://github.com/harbor-framework/harbor/blob/main/src/harbor/agents/nop.py) | No-action baseline agent |
| [Package metadata](https://github.com/harbor-framework/harbor/blob/main/pyproject.toml) | Main-branch version and Python requirement |
| [Archived docs repository](https://github.com/harbor-framework/docs) | Explains why earlier documentation can differ from current sources |

The active configuration reference and CLI source take precedence over older tutorial snippets for this research. For implementation, the organizer's installed version and supplied task example take precedence over all live sources.

## Related research and systems

| Source | Relevance |
| --- | --- |
| [SWE-bench evaluation](https://www.swebench.com/SWE-bench/guides/evaluation/) | Repository patch evaluation and reproducible execution |
| [Original SWE-bench Verified announcement](https://openai.com/index/introducing-swe-bench-verified/) | Screened subset of existing tasks and acknowledged contamination limits; checked 19 November |
| [LiveCodeBench](https://livecodebench.github.io/) | Continuous contest-problem collection and temporal evaluation; checked 19 November |
| [SWE-smith project](https://swesmith.com/) | Automated generation of software engineering tasks |
| [SWE-smith paper](https://arxiv.org/abs/2504.21798) | Research description of test-breaking task synthesis |
| [SWE-smith authors' explanation](https://swesmith.com/blog.html) | Environment-first generation and reuse |
| [SWE-gen repository](https://github.com/abundant-ai/SWE-gen) | PR-derived Harbor task generation and validation workflow |
| [Coding evaluation audit](https://openai.com/index/separating-signal-from-noise-coding-evaluations/) | Prompt/test mismatch and insufficient coverage in an audited benchmark |
| [SWE-Bench Pro V2 paper](https://arxiv.org/abs/2610.24206v2) | Recent task repair, blind reimplementation, and clean regrading methodology |

## Evidence boundaries

No external benchmark score is treated as a measurement of our future factory. No published error rate is applied to the hackathon's supplied tasks. The proposed architecture, intermediate schemas, prototype counts, acceptance policies, and time allocation are project recommendations informed by these sources.

No target codebase or final task template has been supplied in the current workspace. The session does supply an announced rubric, now incorporated with timestamps. The next implementation update should replace hypothetical examples with actual interfaces and attach an immutable toolchain identity.

The Hack2skill page's direct fetch returned an iframe-only shell on 19 November. Indexed public content corroborated the schedule but still listed teams of 3–4, conflicting with the session's explicit update to 1–4. The session announcement is our working guidance; the contradiction remains recorded pending a portal update or written clarification. No unsupported exact deadline time, target repository list, or deck template has been inferred.
