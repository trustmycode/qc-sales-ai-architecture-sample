# Sanitized skill examples

These examples show the shape of repository-specific Codex skills used in development. They are shortened and sanitized adaptations, not verbatim production files.

Private repository paths, deployment settings, remote names, product-specific rules, and environment details have been removed.

## UI migration skill

**Provenance:** sanitized adaptation based on the real `vite-reference-next-nest-ui` skill used in another project.

The original skill formalized a migration from a React/Vite reference implementation to a working Next.js application. It treated the reference as the source of truth for appearance while preserving the target application's real routing, API calls, authentication, validation, and error handling.

```text
reference implementation
        ↓
inspect layout, styles, assets, and states
        ↓
separate view from application behavior
        ↓
move the view into the target application
        ↓
connect existing contracts and behavior
        ↓
compare both versions in a browser
        ↓
fix measured differences
```

Sanitized operating rules:

1. Locate the source screen and the target screen.
2. Separate visual structure from routing, data access, and state transitions.
3. Preserve working target behavior; do not copy fake reference logic.
4. Transfer layout, spacing, typography, assets, responsive behavior, and interaction states.
5. Compare the rendered versions in a browser, including computed styles for important elements.
6. Do not close the task based only on visual impression.

## Task execution skill

**Provenance:** sanitized adaptation based on the real `sammasati-help-bot-development` skill and its tested task-selection helper.

The real skill read repository backlog and status files, selected unfinished work, moved a task through explicit states, required tests and repository checks, and kept completion dependent on verification. Repository-specific deployment and live-environment details are intentionally omitted here.

Sanitized execution loop:

```text
read plan and task state
        ↓
find the highest-priority ready task
        ↓
skip completed, blocked, or already-owned work
        ↓
mark the selected task in progress
        ↓
inspect the relevant code and tests
        ↓
implement and verify
        ↓
review actual behavior
        ↓
update task state and evidence
```

Selection outline:

```text
ready(task) =
  task.status is planned
  and every dependency is done
  and no active session owns the task
```

The deterministic selector is an aid. It does not replace checking whether the task is still valid, correctly scoped, and safe to execute against the current repository state.

## Planning skill

**Provenance:** **Sanitized example based on a workflow I used.** The original skill definition was not available during preparation of this public repository.

The example is based on the documented process of turning an existing project package into an executable implementation plan.

```text
requirements and architecture
        ↓
target outcome and constraints
        ↓
roadmap or implementation phases
        ↓
Definition of Done
        ↓
tasks, priorities, and dependencies
        ↓
verification plan
```

Sanitized planning rules:

1. Read the existing requirements, architecture, contracts, and current repository state.
2. State the target behavior and the behavior that must remain unchanged.
3. Split work by deliverable and architectural boundary.
4. Give each task a result, priority, dependencies, and verification evidence.
5. Mark tasks that can run concurrently only when they do not require the same unfinished input.
6. Include integration verification after parallel branches are combined.
7. Record unresolved assumptions instead of silently inventing product behavior.

This example demonstrates the planning pattern. It is not presented as an exact recovered copy of the original internal skill.
