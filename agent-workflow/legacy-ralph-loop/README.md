# Historical Ralph-loop workflow

This directory contains a shortened and sanitized snapshot of the workflow used while building the first version of QC Sales AI.

It is historical material. Ralph-loop is not the current default development workflow for this project.

## Important clarification about A1–A7

The A1–A7 labels in the historical Codex instructions represented logical roles and responsibilities inside the development workflow. A cycle had one owner, while other roles described interfaces and supporting concerns.

They must not be interpreted as seven Codex processes running in parallel.

Some later work with Claude Code could use subagents, but that does not change the meaning of the historical A1–A7 role model.

## How the first version was built

The repository contained a substantial documentation base before and during implementation: requirements, architecture notes, contracts, a loop plan, role definitions, an active prompt, and a cycle-specific Definition of Done.

```text
project documentation
        ↓
PROMPT.md for the active cycle
        ↓
scope and verifiable DoD
        ↓
minimal implementation for that cycle
        ↓
make test / make verify / audit gates
        ↓
evidence and next cycle
```

The process emphasized small cycle scope, deterministic tests, privacy rules, explicit fallbacks for ambiguous behavior, and no completion statement before the gates passed.

## Why the workflow changed

After the first version existed, full Ralph-loop cycles became heavier than necessary for incremental product work. Development moved to implementation plans, dependency-aware tasks, isolated branches or worktrees, parallel sessions where appropriate, and verification before integration.

See [the current workflow](../CURRENT_WORKFLOW.md).

## Sanitization

The files in this directory preserve the structure of the historical approach but remove or generalize:

- vendor-specific integration details;
- commercial evaluation rules and model prompts;
- exact production limits and configuration;
- private documentation links;
- environment paths, network addresses, identifiers, and secrets;
- cycle-specific implementation details that are not needed to explain the process.

The original private Git history was not copied.
