# HISTORICAL — sanitized cycle example

This compact example preserves the structure of the initial Ralph-loop scaffold cycle. It is shortened and sanitized; it is not the complete production prompt or DoD.

## PROMPT example

### Required inputs

- product requirements;
- repository map;
- loop plan;
- logical role definitions;
- approved documentation sources;
- DoD template and active cycle DoD.

### Absolute rules

- Use verified sources for external integration details.
- Do not commit secrets or local environment files.
- Do not store or log raw customer conversations.
- Complete the cycle through tests; `make test` must pass.

### Active cycle

- **Name:** Cycle 1 — Scaffold
- **Logical owner:** A1 — Platform and scaffold
- **Iteration limit:** bounded for the active cycle

### Scope in

1. Python and FastAPI project baseline.
2. Local containers for the application and PostgreSQL.
3. Make targets for startup, shutdown, migration, and tests.
4. Alembic migration baseline.
5. Local quick-start documentation.
6. Safe example environment file without real credentials.
7. Minimal health endpoint.
8. Deterministic test harness.

### Scope out

- no production CRM behavior;
- no model-provider integration;
- no notification integration;
- no broad infrastructure hardening outside the scaffold goal.

### Implementation guidance

1. Start from the documented repository layout.
2. Use only safe local defaults.
3. Add only dependencies required by the cycle.
4. Keep the diff small and avoid speculative future work.

### Required commands

```bash
make test
```

If containers or migrations change, also run the documented startup and migration checks before repeating the tests.

### Required cycle summary

- logical owner;
- completed and incomplete scope;
- key changed files;
- commands and results;
- documentation sources used;
- risks and trade-offs;
- recommended next cycle.

## DoD example

### Functional checklist

- [ ] local containers start successfully;
- [ ] migrations apply to a fresh database;
- [ ] the health endpoint returns success;
- [ ] the test harness runs on a fresh checkout;
- [ ] the example environment file contains placeholders only.

### Automated verification

- [ ] `make test` passes;
- [ ] formatting and static checks pass when configured;
- [ ] container and migration checks pass when changed.

### Repository hygiene

- [ ] no credentials or local environment files are tracked;
- [ ] no raw user content is persisted or logged;
- [ ] changes remain inside the active cycle scope.

### Evidence

- [ ] relevant tests and fixtures are listed;
- [ ] migrations or schema changes are listed;
- [ ] non-trivial trade-offs are recorded.
