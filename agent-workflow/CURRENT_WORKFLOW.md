# Current task-oriented workflow

This is the default workflow used after the first version of QC Sales AI had been built. It is deliberately lighter than the earlier Ralph-loop process.

The exact amount of planning depends on the size and risk of a change. A small defect may need only repository inspection, a focused implementation, and verification. A larger feature or refactor starts with an implementation plan and explicit task dependencies.

## 1. Define the change

The requested outcome and the behavior that must remain unchanged are stated first. Constraints include public interfaces, data boundaries, reliability properties, privacy rules, and the required checks.

## 2. Inspect the repository

Before editing, the agent reads the relevant implementation, contracts, tests, integrations, and documentation. The purpose is to work from the actual repository state rather than from a generic solution pattern.

## 3. Prepare an implementation plan

For substantial work, the plan records:

- the intended result;
- affected modules and architectural boundaries;
- invariants that must not change;
- risks and verification requirements;
- implementation tasks and their dependencies.

## 4. Split the plan into tasks

Tasks are kept small enough to have a clear result and a bounded review surface. Dependencies are explicit so that a task is not started before its inputs exist.

## 5. Determine parallel work

Only independent tasks are parallelized. Work that touches the same contract, migration, or heavily shared module is normally serialized or coordinated through a completed prerequisite.

Separate Codex, Claude Code, or Antigravity sessions may be used when tasks can be completed independently.

## 6. Isolate concurrent changes

Parallel work is placed in separate Git branches or worktrees. This prevents one session from modifying a working tree that another session is already using and makes each diff independently reviewable.

This is a lightweight task workflow with isolated working trees, not a separately developed coordination product.

## 7. Implement against the existing contracts

The implementation stays within the assigned task. When behavior changes, tests are added or updated to express the expected result. Integrations and side effects remain behind the repository's existing boundaries.

## 8. Verify the result

The agent's completion message is not a source of truth. Evidence comes from:

```text
targeted tests
    ↓
full relevant test suite
    ↓
lint / type / security checks
    ↓
diff review
    ↓
behavior or integration verification
```

The exact commands depend on the repository. For this public sample they are documented in the root README and automated in GitHub Actions.

## 9. Merge or integrate

A task is integrated only after its own checks pass and its diff has been reviewed. Dependent tasks are then unblocked. When several branches are combined, the merged state is verified again rather than assuming that individually passing branches will compose correctly.

## 10. Keep the process proportional

Not every change needs several sessions or a task graph. Parallel execution is used only when it reduces elapsed time without making shared state and integration risk harder to control.
