# Proposed repository-grounded feature factory

This is an implementation proposal. It is designed for the supplied Coding Task Factory brief, not a description of existing code in this workspace.

## Central strategy

Select an existing extension point and add one coherent behavior while preserving current defaults. Ground every proposal in actual repository interfaces, nearby tests, and conventions. Produce a compact contract before generating implementation and grading artifacts.

For the first prototype, bring one repository through the full pipeline and support a small set of feature families. The [19 November session](08-session-2026-11-19.md) explicitly expects reuse across repositories, so separate source acquisition, profiling, dependency setup, and test commands from generic orchestration. Demonstrate a second suitable repository when available without changing the core generation logic. This does not require universal language support or generating on all planned repository choices.

The session permits bug fixes and behavior changes as well as new features. Record the task kind so later families can share the contract and validation pipeline. Keep additive generation as the initial scope choice, rather than treating other task kinds as prohibited.

## Pipeline

```text
Pinned working repository
  -> repository inventory and certified build
  -> grounded feature candidates
  -> explicit behavioral contracts
  -> reference patch + contract-derived tests
  -> baseline/reference/regression validation
  -> incomplete-implementation checks
  -> review and optional solver trials
  -> accepted Harbor packages + evidence
```

Rejected candidates retain a reason and the evidence that caused rejection. Bound repair attempts; otherwise the factory may spend its entire budget trying to rescue one poor idea.

## Stage 1 Repository inventory

Inputs: source path, immutable starting identifier, runtime restrictions, and generation budget.

Discover the build system, test commands, runtime versions, dependencies, public interfaces, plugin or format registries, CLI options, and test fixtures. Read contribution guidance and current examples. The first implementation can combine manifest parsing, file search, selected source reads, and a bounded model summary; a repository-wide semantic index is unnecessary.

Produce a `repo_profile.json` containing build and test recipes, working directory, source roots, trusted regression inventory, candidate extension points, and environment identity. Every cited extension point should include a real file and symbol or interface name.

Run the original build and regression suite. Stop candidate generation for this repository if the base is unhealthy; report the environment issue instead. Known upstream failures need an explicit recorded policy rather than silent exclusion.

## Stage 2 Candidate selection

Generate more proposals than the intended accepted count. Each candidate should state:

- The user need and how existing behavior falls short.
- The existing interface to extend, with repository evidence.
- The new observable behavior and preserved default.
- Likely edge cases and integration points.
- A feasible verification approach and expected runtime.

Filter candidates that already exist, require external secrets or unavailable services, mostly involve refactoring, depend on subjective output, or expand into an unrelated product. Also remove proposals that add an isolated toy utility with no application integration.

Prioritize clear task boundaries and stable behavior. File count is a weak difficulty measure; one module can contain complex semantics, while ten files can reflect boilerplate.

## Stage 3 Behavioral contract

Create a structured contract with stable requirement identifiers. Suggested fields:

```json
{
  "task_id": "stable-identifier",
  "base_identity": "supplied-commit-or-snapshot-id",
  "task_kind": "new-feature",
  "feature_family": "ordering-extension",
  "repository_evidence": [
    {"path": "actual/source/path", "interface": "actual-public-interface"}
  ],
  "requirements": [
    {"id": "R1", "behavior": "precise observable behavior"}
  ],
  "compatibility_requirements": [
    {"id": "C1", "behavior": "current default behavior is preserved"}
  ],
  "examples": [],
  "edge_cases": [],
  "allowed_change_scope": [],
  "output_contract": "edits to the repository at /app/repo"
}
```

This is our intermediate representation, not Harbor's schema. Keep factory records outside the evaluated agent's inputs unless their contents are intentionally public.

Resolve return types, errors, precedence rules, ordering, default behavior, and boundary conditions here. Freeze the contract version before building the final reference and grading suite. If the contract changes later, invalidate dependent evidence and rerun validation.

Render `instruction.md` from the contract, with enough product context to read like a realistic request. It should not expose hidden fixtures or private expected values. Hidden test inputs are acceptable; hidden behavioral requirements are not.

## Stage 4 Separate construction contexts

Use separate generation calls for implementation and tests:

| Construction step | Inputs | Excluded inputs | Output |
| --- | --- | --- | --- |
| Reference implementation | Baseline, contract, repository conventions | Hidden tests initially | Source patch and application script |
| Feature tests | Baseline, contract, public interfaces, test conventions | Reference patch initially | Requirement-linked behavioral tests |
| Contract review | Instruction, contract, proposed assertions | Assumption that reference is correct | Specific mismatches and missing decisions |

These are workflow stages; they do not require a multi-agent runtime. Separate contexts reduce direct imitation but do not remove correlated model errors. Deterministic checks remain necessary for this proposed validation design, and human review is a recommended quality measure. The session leaves verification methods to participants rather than mandating manual review.

For a new public symbol, its name and signature must be in the public contract. Otherwise tests should prefer existing public entrypoints and externally visible behavior over private helper names.

## Stage 5 Reference and tests

The reference patch should modify the product implementation and necessary supported configuration, rather than deleting tests or weakening assertions. Keep new hidden tests separate from the patch. Include new files and binary changes if the feature legitimately needs them; make the chosen patch or snapshot format handle these explicitly.

The reference solve script applies the known patch to a fresh baseline. It should not fetch a latest branch, install uncontrolled dependencies, or infer which base happens to be present. Store the patch hash and the expected base identity in factory evidence.

Feature tests should cover happy paths, boundaries, invalid inputs, and interactions with existing behavior. Only test behavior stated or reasonably established by the public contract and repository conventions. Preserve and run trusted existing regression tests.

## Stage 6 Incomplete implementations

Generate deliberate variants of the reference that each omit or alter a requirement. Examples include ignoring an option, reversing a boundary comparison, applying behavior in only one entrypoint, or changing the default unintentionally.

Each variant must still compile or import and run the relevant code path. A syntax error does not demonstrate that a behavioral test checks the intended requirement. Inspect which assertion failed and record the requirement it protects.

Use the variants to discover weak tests. Do not publish a task just because its gold patch passes and its unchanged base fails.

## Example feature families

These examples are hypothetical until the supplied repository is inspected.

| Family | Existing behavior required | Possible addition | Useful failure variant |
| --- | --- | --- | --- |
| Configurable ordering | A list or query interface with deterministic default order | Explicit secondary ordering and tie behavior | Primary ordering works but ties ignore the secondary key |
| Input format extension | An existing parser or importer | Another precise input representation | Happy-path input works but quoting or empty values fail |
| CLI output mode | A CLI with structured internal data | A machine-readable representation | Core formatter works but the CLI option is ignored |
| Filter extension | A collection or search API | A documented predicate and composition rule | Each filter works alone but combined filters use the wrong logic |
| Validation policy | A configurable validation interface | An explicit strictness option with preserved defaults | Strict mode works but changes default behavior |

Prefer features whose behavior is easy to explain but whose implementation requires understanding real integration points. Avoid introducing network dependencies merely to make tasks harder.

## Meaningful variation

The session assigns 20% to task variation. Store a diversity record for each accepted task: kind, family, changed behavior, public entrypoint, integration points, and edge-case semantics. Compare candidate contracts for near-duplicates before spending on implementation. A model similarity assessment can flag candidates for review, but justify differences through observable behavior.

Report distinct task families and include concrete examples of semantic differences. Different names, themes, colors, or fixture values alone are weak evidence. Several feature tasks can provide meaningful variety without including bug fixes; supporting multiple task kinds is an optional route to diversity.

## Worked contract example

Assume the supplied application already has a CLI that lists records. A candidate adds an optional status filter. Before accepting it, the factory confirms that records have statuses and that the option does not already exist.

| Requirement | Observable behavior | Test intent | Deliberately incorrect variant |
| --- | --- | --- | --- |
| R1 | `--status active` includes only active records | Mixed-status fixture through the real CLI | Option parsed but not applied |
| R2 | Unknown status exits with the application's documented usage-error code | Invalid value through the CLI | Invalid value silently accepted |
| R3 | Status filtering composes with an existing filter using AND | Fixture containing records satisfying one or both filters | Composition uses OR |
| C1 | Omitting the option preserves existing output and order | Compare specified legacy cases | New default filters out inactive records |
| C2 | An empty result uses the existing empty-list representation | No matching records | Empty result produces a new incompatible representation |

The contract must state the allowed statuses, relevant output representation, ordering, and usage-error convention using the actual repository's behavior. This table alone is not a ready-to-run task.

## Acceptance and export

Keep authoring records separate from the portable Harbor package:

```text
factory-runs/<run-id>/<task-id>/
  contract.json
  requirement-test-map.json
  provenance.json
  reference.patch
  variants/
  validation/
  acceptance.json

tasks/<task-id>/
  instruction.md
  task.toml
  environment/
  solution/
  tests/
```

The final package must contain everything needed to reconstruct the starting state and run its reference and verifier. Evidence records should point to exact task and contract hashes. A human editing any artifact after acceptance creates a new revision that must be revalidated.
