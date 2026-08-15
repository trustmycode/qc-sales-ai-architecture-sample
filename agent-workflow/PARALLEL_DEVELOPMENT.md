# Parallel development with task dependencies

Parallel work starts from a task graph, not from assigning the same repository to several sessions without coordination.

The model used in practice is:

```text
implementation plan
        ↓
tasks + dependencies
        ↓
ready tasks selected
        ↓
separate sessions and worktrees/branches
        ↓
task-level checks
        ↓
review and merge
        ↓
integration verification
```

## Illustrative task graph

The following is an illustrative, sanitized example. It demonstrates the dependency principle used in development; it is not copied from a production task file.

```yaml
tasks:
  T1:
    title: Define the shared contract
    priority: P0
    depends_on: []
    status: done

  T2:
    title: Implement the backend behavior
    priority: P0
    depends_on: [T1]
    status: in_progress

  T3:
    title: Implement the user interface
    priority: P1
    depends_on: [T1]
    status: in_progress

  T4:
    title: Run integration verification
    priority: P0
    depends_on: [T2, T3]
    status: blocked
```

```mermaid
flowchart TD
    T1["T1 — shared contract"] --> T2["T2 — backend"]
    T1 --> T3["T3 — user interface"]
    T2 --> T4["T4 — integration verification"]
    T3 --> T4
```

After T1 is complete, T2 and T3 are ready and can be assigned to separate sessions. T4 remains blocked until both inputs are complete.

## Task selection rules

A session should select only a task that:

- is not already complete;
- is not already owned by another active session;
- has no incomplete dependencies;
- is small enough to verify independently;
- has a clear priority relative to other ready work.

Status files and deterministic task-selection helpers can reduce accidental overlap, but they do not replace review of the plan and repository state.

## Worktree isolation

When parallel tasks share a repository, each session receives a separate branch or Git worktree. A task should not edit another task's worktree or rewrite its branch.

This provides:

- an isolated filesystem state;
- a separate diff and commit boundary;
- easier comparison with the base branch;
- lower risk of one session overwriting another session's uncommitted work.

Isolation does not remove integration risk. Two valid changes may still conflict semantically when combined.

## Verification and integration

Each task runs its focused checks before review. After merge, the combined state runs the broader suite and any relevant behavior checks.

A practical merge condition is:

```text
task dependencies complete
+ task checks pass
+ diff reviewed
+ no unresolved overlap
+ integrated state verified
```

If these conditions are not met, the task remains active or blocked. An agent stating that the work is complete does not change that state by itself.
