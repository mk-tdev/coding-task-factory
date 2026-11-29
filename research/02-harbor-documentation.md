# Harbor task interface and execution

Checked against the active documentation on 15 November 2026. Commands below are documented or source-inspected examples, not commands executed in this workspace. Match them to the supplied Harbor version before use.

The [19 November session](08-session-2026-11-19.md) says the final package template and additional judging fields are still being finalized. It mentions instructions, repository version, a solution diff, and tests, but does not establish a particular Harbor release or schema. The interface details below remain an implementation reference, subject to the organizer's final example; Harbor itself has not been rechecked for changes on 19 November.

## Task package

A single task bundles instructions, configuration, an environment, a verifier, and optionally a reference solution. Our challenge makes the reference implementation mandatory even though Harbor itself permits omission. A trial is one agent attempt; a job groups trials. [Task overview](https://docs.harborframework.com/tasks/overview.md)

Recommended package layout:

```text
tasks/<task-id>/
  instruction.md
  task.toml
  environment/
    Dockerfile
    repo/                    # clean, pinned baseline snapshot
  solution/
    solve.sh
    reference.patch
  tests/
    Dockerfile               # if using a dedicated verifier image
    test.sh
    feature/                 # hidden tests for new behavior
    regression/              # trusted regression tests or runner
```

Repository provenance, generation history, and acceptance evidence should also be retained outside the agent image. Names such as `reference.patch` and `feature/` are our conventions, not Harbor requirements.

`instruction.md` is supplied to the agent as its task input; it need not exist as a file inside the sandbox. Describe outcomes, interface expectations, and paths explicitly. Keep agent-specific prompting outside the task contract. [Instruction documentation](https://github.com/harbor-framework/harbor/blob/main/docs-mintlify/tasks/instruction.mdx)

## Version and schema discipline

Before generating packages, record:

```bash
harbor --version
harbor task schema > harbor-task-schema.json
harbor task init --help
harbor run --help
harbor lint --help
```

`harbor task schema` emits the configuration JSON Schema. Current CLI source uses singular command groups and retains plural aliases for compatibility. [Task CLI source](https://github.com/harbor-framework/harbor/blob/main/src/harbor/cli/tasks.py), [command registration](https://github.com/harbor-framework/harbor/blob/main/src/harbor/cli/main.py)

The current configuration reference uses `schema_version`, `[task]`, `memory_mb`, `storage_mb`, and `network_mode`. Treat old examples using `version`, resource strings, or `allow_internet` as version-sensitive. Arbitrary factory metadata belongs under `[metadata]`. [Configuration reference](https://docs.harborframework.com/tasks/configuration.md)

Illustrative configuration for current documentation; validate against the installed schema:

```toml
schema_version = "1.4"
artifacts = ["/app/repo"]

[task]
name = "innodata/example-feature"
description = "Illustrative feature-development task"
keywords = ["feature-development", "regression-testing"]

[metadata]
base_commit = "REPLACE_WITH_SUPPLIED_COMMIT"
contract_version = "1"

[agent]
timeout_sec = 900.0

[verifier]
timeout_sec = 300.0
environment_mode = "separate"

[environment]
cpus = 2
memory_mb = 4096
storage_mb = 10240
```

The artifact directory and resource values are proposed choices. No network policy is included here because agent setup, model access, and provider capabilities must be resolved first.

## Shared versus separate verification

Current documentation says new scaffolds select separate verification. Tasks omitting both the verifier mode and verifier environment retain shared verification. In separate mode, the verifier starts fresh; the agent's filesystem edits are not automatically inherited. A dedicated verifier image must already contain its grading entrypoint. Without such an image, Harbor can reuse the agent environment definition and upload the tests. [Separate verifier documentation](https://github.com/harbor-framework/harbor/blob/main/docs-mintlify/tasks/separate-verifier.mdx)

For coding tasks, explicitly transfer the edited source or an agreed patch artifact. Artifacts are declared before section headers in TOML. Their original sandbox paths are restored in the verifier; a `destination` setting changes host storage only. Do not rely on automatic `/logs/artifacts/` collection, which the docs mark for removal. [Artifact documentation](https://github.com/harbor-framework/harbor/blob/main/docs-mintlify/tasks/artifacts.mdx)

Our proposed first implementation transfers `/app/repo`, then reconstructs a candidate from a trusted baseline in the verifier. Do not trust uploaded test files, dependency installations, `.git` metadata, or cached binaries. Restrict changes only where the task contract explicitly permits a restriction. See [validation design](05-validation-and-evaluation.md).

Separate verification limits persistence from the agent sandbox. It does not prove arbitrary submitted code cannot manipulate its own test process. Use trusted launchers and review suspicious passes; do not describe isolation as complete protection from reward hacking.

## Verifier and reward handling

The entrypoint is `tests/test.sh` on Linux. It must write a numeric reward under `/logs/verifier/`; current Harbor accepts a scalar text file or a JSON object of labeled numeric metrics and prefers JSON when both exist. Use absolute paths. [Verifier documentation](https://docs.harborframework.com/tasks/verifier.md)

For this project, emit only a single binary headline reward; keep diagnostic scores in separate evidence files. Distinguish a legitimate failed assertion from a broken grader, missing runtime, or undiscovered tests. A generic `if test-command` wrapper cannot make that distinction by itself. Inspect structured runner results and collect test counts before classifying an attempt.

Avoid the shell pattern `set -e; test-command; inspect-$?`: a failure may terminate the script before a reward is written. Use explicit conditionals or capture the exit status safely. Fail closed on verifier infrastructure errors and record the reason rather than presenting them as coding failures.

## Reference and no-op controls

The Oracle agent uploads `solution/` and runs its solve script. A successful oracle trial establishes that the packaged reference solution works through the actual harness. It does not establish grader completeness. [Solution documentation](https://docs.harborframework.com/tasks/solution.md), [Oracle implementation](https://github.com/harbor-framework/harbor/blob/main/src/harbor/agents/oracle.py)

The NOP agent performs no setup or task work. Use it to check that the baseline cannot receive success without implementing the feature. [NOP implementation](https://github.com/harbor-framework/harbor/blob/main/src/harbor/agents/nop.py)

```bash
harbor task init innodata/example-feature
harbor lint ./tasks/example-feature
harbor run -p ./tasks/example-feature -a nop
harbor run -p ./tasks/example-feature -a oracle
```

Check where `init` writes its output in the pinned version; the paths above show the later intended export location.

## Static checks and model reviews

`harbor lint` checks configuration and task files without running a sandbox. Its current rules cover unknown fields, missing files, shared verification, some dependency pinning issues, and explicit test or solution copies into agent images. Lint cannot prove task correctness or detect all indirect leakage. [Lint documentation](https://github.com/harbor-framework/harbor/blob/main/docs-mintlify/tasks/lint.mdx)

Current `harbor check` reviews task packages against a rubric using an agent. `harbor analyze` reviews recorded trial or job trajectories. These are additional model-backed reviews and can consume credentials and budget. A clean command exit is not the same as all review findings passing; inspect the structured report. [Check and analyze implementation](https://github.com/harbor-framework/harbor/blob/main/src/harbor/cli/analyze.py)

```bash
harbor check ./tasks/example-feature -a "<review-agent>" -m "<review-model>"
harbor analyze ./jobs/<job> -a "<review-agent>" -m "<review-model>"
```

## Dataset and evaluation workflow

An implicit dataset is a directory containing task directories. An explicit `dataset.toml` supports task references and subsets. Use a local directory initially; remote publication is unnecessary for demonstrating the factory. [Dataset creation](https://docs.harborframework.com/datasets/create-a-dataset.md)

```bash
harbor run -p ./tasks -a "<agent>" -m "<provider/model>" -n 2 -k 3
harbor view ./jobs
```

The current run documentation uses `-n` for concurrency, `-k` for attempts, and `-r` for retries. Save the resolved job configuration and keep retries distinct from independent attempts. [Job execution](https://github.com/harbor-framework/harbor/blob/main/docs-mintlify/jobs/run-a-job.mdx), [results viewer quick start](https://github.com/harbor-framework/harbor/blob/main/docs-mintlify/getting-started/quick-start.mdx)

## Dependencies and networking

Build the repository and grader dependencies ahead of evaluation. Pin images, source snapshots, runtime versions, and package locks. Current Harbor can use prebuilt images; external services should be controlled or sandboxed for reproducibility. [Environment documentation](https://github.com/harbor-framework/harbor/blob/main/docs-mintlify/tasks/environment.mdx)

Network policy has baseline and phase-specific settings. Agent setup uses the environment baseline; agent execution can have another policy. Provider support and local kernel features matter, including for Docker. Verify actual connectivity behavior before restricting access: the agent may need model-endpoint access even when repository-source hosts are blocked. [Network policy documentation](https://github.com/harbor-framework/harbor/blob/main/docs-mintlify/tasks/network-policies.mdx)

For this hackathon, aim for no external network access during grading. Preinstall solver tooling or allow its setup explicitly. Record any source-host access during solver evaluation because it can expose upstream implementations.
