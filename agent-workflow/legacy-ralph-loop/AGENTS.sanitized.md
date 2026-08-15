# HISTORICAL — sanitized logical roles and DoD ownership

This is a shortened, sanitized snapshot of the A1–A7 role structure used during the first QC Sales AI build. It does not describe seven concurrent Codex executions.

Only one logical role owned a cycle. Other roles described supporting responsibilities and interface boundaries.

## Non-negotiable rule

The cycle owner maintains the active Definition of Done. The cycle is not complete until the DoD is satisfied and verification is green.

## Logical roles

### A1 — Platform and scaffold

Development tooling, repository structure, containers, migration baseline, Make targets, health checks, and the test harness.

### A2 — Data and idempotency

Database schemas, migrations, uniqueness, inbox and queue patterns, indexes, and retention primitives.

### A3 — CRM OAuth and API client

Authorization-code exchange, token refresh, token storage, HTTP client boundaries, timeouts, retries, and deterministic tests.

### A4 — Webhook ingestion

Webhook authentication, payload parsing, event filtering, idempotent storage, enqueue behavior, and negative tests.

### A5 — Timeline acquisition and normalization

Pagination, normalization, stable hashing, bounded time windows, role mapping, and provider-shaped fixtures.

### A6 — LLM contract and validation

Strict JSON schema, response validation, bounded retries, ambiguity fallback, deterministic tests, and safe persistence.

### A7 — Notification delivery

Formatting, rate limits, bounded retries, digest behavior, delivery state, retention, and tests.

## Interface contracts

When one role depends on another, the owner defines a small interface and protects it with tests.

Examples from the historical structure:

- webhook ingestion depends on data-layer uniqueness and conflict behavior;
- timeline acquisition depends on an authenticated CRM client with bounded I/O;
- notification delivery consumes the validated analysis-result contract.

Interfaces should be expressed through small typed boundaries and contract tests rather than shared implicit state.

## DoD responsibilities

The cycle owner:

- creates the cycle-specific DoD from the template;
- defines functional acceptance items;
- adds tests, fixtures, and command gates;
- records evidence for each completed item.

Supporting roles identify risky cases and propose additional gates where requirements or provider behavior are ambiguous.

## Ambiguity handling

Unclear or inconsistent input is recorded as a risk. The implementation uses a conservative fallback, such as manual review, and adds a test for that behavior.

## Minimal definition of done

A cycle is complete only when:

- every required DoD item is checked;
- required verification commands pass;
- privacy and security rules remain satisfied;
- the completion statement is emitted only after those conditions hold.
