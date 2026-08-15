# Development with coding agents

This directory documents how coding agents were used while developing QC Sales AI. It describes a practical development process, not a separate orchestration product.

The process changed as the project matured.

## Stage 1 — documentation-driven first build

The first version was built through Ralph-loop-style cycles. Before implementation, the repository contained requirements, architecture notes, contracts, a loop plan, role definitions, an active `PROMPT.md`, and a cycle-specific Definition of Done.

Each cycle followed the same basic path:

```text
project documentation
        ↓
active PROMPT.md
        ↓
cycle scope + Definition of Done
        ↓
implementation
        ↓
tests / audit / verification
        ↓
next cycle
```

The historical A1–A7 labels represented logical responsibilities and interfaces. A cycle had one owner. They were not seven simultaneously running Codex processes.

This approach was useful for building the first coherent version, but it is no longer the default workflow.

## Stage 2 — task-oriented development

Later changes moved to a lighter process based on implementation plans and dependency-aware tasks. Independent work could be assigned to separate Codex, Claude Code, or Antigravity sessions. When concurrent changes could interfere with each other, they were isolated in Git branches or worktrees.

```mermaid
flowchart TD
    R["Requirements and existing documentation"] --> P["Implementation plan"]
    P --> T["Tasks and dependencies"]
    T --> A["Determine ready and parallel work"]
    A --> W1["Session A / worktree A"]
    A --> W2["Session B / worktree B"]
    W1 --> V["Tests, review, and verification"]
    W2 --> V
    V --> M["Merge or integrate"]
    M --> I["Integration verification"]
```

An agent reporting that a task is complete is not accepted as evidence by itself. Completion is determined through tests, review of the actual diff, repository checks, and observed behavior.

See:

- [Current workflow](CURRENT_WORKFLOW.md)
- [Parallel development](PARALLEL_DEVELOPMENT.md)
- [Sanitized skill examples](SKILL_EXAMPLES.md)
- [Historical Ralph-loop snapshot](legacy-ralph-loop/README.md)

## Another public project

[Sammasati Help Bot](https://github.com/trustmycode/sammasati-help-bot) is a second public example on a different stack. It was also developed with repository-specific agent tooling. It is deployed to production and is currently not actively used by end users.
