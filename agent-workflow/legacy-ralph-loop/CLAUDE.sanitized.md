# HISTORICAL — sanitized repository and execution rules

This is a shortened, sanitized snapshot of the `CLAUDE.md` structure used during the Ralph-loop build of the first QC Sales AI version. It is not the current repository instruction file.

## 0. Single-source execution model

- `PROMPT.md` is the source of the active cycle goals and constraints.
- `docs/DoD.md` is the acceptance gate for the cycle output.
- the DoD template is the starting point and is not rewritten during a cycle.

### Mandatory procedure for each cycle

1. Read the inputs listed in `PROMPT.md`.
2. Create or update the cycle DoD first.
3. Fill the scope, functional checklist, quality gates, and verification commands.
4. Implement the minimum change required to satisfy that DoD.
5. Run `make test` and, when available, `make verify` and the audit checks.
6. Record concrete evidence: tests, fixtures, migrations, and changed files.
7. Print the cycle completion statement only after every required gate passes.

If a required DoD item is incomplete, the cycle is not complete.

## 1. Security and privacy

- Do not commit secrets or local environment files.
- Do not persist raw customer conversations unless an explicit approved contract requires it.
- Do not log raw webhook bodies, OAuth tokens, model prompts, or provider responses containing user content.
- Keep any diagnostic excerpts bounded and subject to the documented retention policy.
- When facts are ambiguous, use a conservative manual-review outcome rather than inventing missing information.

## 2. Documentation policy

- Use the repository's approved sources for external integration behavior.
- Record which sources were used for a cycle.
- If an integration detail cannot be verified, document the risk and implement a conservative fallback.

## 3. Change control

- Keep the diff limited to the active cycle.
- Avoid broad refactors and dependency churn unless the DoD requires them.
- Prefer additive changes over rewriting working code.
- Express a new invariant as a DoD item and a test or command gate before relying on it.

## 4. Quality gates

Critical behavior should be protected by one or more of:

- contract-shaped fixtures;
- database constraints;
- deterministic schemas and validation;
- negative tests;
- log-capture tests for privacy requirements.

External provider payloads should be parsed behind an adapter and covered by deterministic fixtures.

## 5. Testing and verification

- `make test` must pass before completion.
- Prefer the aggregate `make verify` target when it exists.
- Tests must be deterministic and must not call external networks.

## 6. Runtime constraints

- Add dependencies only when necessary.
- Set timeouts and bounded retries for external I/O.
- Keep the documented container and local-development paths working when they are in cycle scope.

## 7. Logging

Log identifiers, counts, hashes, and redacted summaries. Do not log credentials, raw messages, request bodies, or model content containing customer data.

## 8. Repository hygiene

Keep documentation, contracts, and optional prompt assets in their defined locations. The active `PROMPT.md` remains the entry point for the current cycle.

## 9. Cycle summary

The final summary records:

- cycle owner;
- completed and incomplete scope;
- key changed files;
- verification commands and results;
- sources referenced;
- risks and trade-offs;
- the recommended next cycle.
