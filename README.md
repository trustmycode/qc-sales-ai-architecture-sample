# CRM Quality Review — Architecture Sample

An anonymized architectural slice of a deployed personal project, prepared for technical evaluation. QC Sales AI is deployed to production and currently has no users.

This is not a complete commercial product. Data, integration names, and domain rules have been replaced with synthetic equivalents. The repository demonstrates architectural decisions around idempotent event ingestion, a PostgreSQL-backed job queue, concurrent background processing, tenant isolation, LLM response validation, and controlled notification delivery.

Part of the original project's implementation was created through an AI-assisted process. The author defined the requirements, constraints, scenarios, verification criteria, and architectural boundaries, and reviewed the resulting work.

## Development with coding agents

The development process evolved from documentation-driven Ralph-loop cycles with explicit scope, Definition of Done, tests, and verification to implementation plans, dependency-aware tasks, parallel Codex, Claude Code, or Antigravity sessions where appropriate, Git branches or worktrees for isolation, and verification before integration. An agent's completion message is not treated as evidence by itself. See [Development with coding agents](agent-workflow/README.md).

## What this project demonstrates

- a small FastAPI application with a validated inbound-event contract;
- active-tenant lookup and constant-time token-hash comparison;
- a webhook inbox and tenant-scoped idempotency;
- a PostgreSQL queue with `READY`, `RUNNING`, `DONE`, `DEAD`, and `AUTH_FAILED` states;
- concurrent claim through `SELECT FOR UPDATE SKIP LOCKED`;
- a separate worker with no long-running work inside the webhook request;
- re-checking the entity's current CRM state before analysis;
- handling of 401, 403, 429, network failures, and 5xx responses;
- the `CRMClient`, `OAuthTokenProvider`, `LLMClient`, and `NotificationClient` abstractions;
- a strict JSON schema, bounded retries, and the safe `MANUAL_REVIEW` result;
- persistence of model and prompt versions, hashes, token usage, cost, and latency;
- independent delivery records for each recipient;
- structured logs with `trace_id` and `tenant_id`;
- Alembic migrations, Docker Compose, automated checks, and PostgreSQL tests.

## What is intentionally excluded

- real customers, identifiers, conversations, and recipients;
- the original amoCRM, Kommo, and Telegram integrations;
- OAuth credentials, tokens, network addresses, and production configuration;
- the complete system prompt, customer policies, and commercially significant evaluation rules;
- pricing, internal analytics, the administration interface, and the embedded widget;
- production deployment procedures and the original Git history.

All values in `.env.example`, tests, and seed data are synthetic and intended only for local demonstration.

## Processing flow

```mermaid
flowchart LR
    CRM["Abstract CRM"] --> API["FastAPI"]
    API --> INBOX["Webhook Inbox"]
    INBOX --> QUEUE["PostgreSQL Job Queue"]
    QUEUE --> WORKER["Worker"]
    WORKER --> CRM
    WORKER --> LLM["LLM"]
    LLM --> RESULT["Analysis Result"]
    RESULT --> DELIVERY["Notification"]
```

## Modules

- `app/api` — HTTP contracts and routes without analysis or network integrations.
- `app/contracts` — Pydantic models and the published LLM result schema.
- `app/db` — database connection, models, and synthetic seed data.
- `app/domain` — states and a pure retry policy.
- `app/integrations` — external-system interfaces and working local implementations.
- `app/repositories` — atomic queue claims and state transitions.
- `app/services` — event ingestion, LLM validation, and result persistence.
- `app/worker` — job processing, delivery, and recovery of stuck records.
- `app/observability` — context and structured logging.

## Why analysis is not performed inside the webhook

The route validates the contract, tenant, and token, then creates the inbox record and job in one short transaction. The `202 Accepted` response does not depend on CRM or LLM latency. This reduces sender timeout risk and separates webhook retries from retries of the expensive work.

## Why PostgreSQL is used as the queue

The source system already uses PostgreSQL as its primary data store. At the relevant scale, this allows an idempotent event and its job to be created atomically without a separate broker. The cost is database polling, the need to recover stuck claims, and less sophisticated routing.

## How `FOR UPDATE SKIP LOCKED` works

A worker selects the first ready job, locks only that row, changes it to `RUNNING`, increments the attempt count, and commits the transaction. Another worker skips the locked row and may claim the next one. The external request starts only after the claim is committed, so neither the connection nor the row lock is held during network I/O.

## Idempotency

The webhook inbox has a unique constraint on `(tenant_id, idempotency_key)`. A job is additionally unique by `inbox_id`. Repeating the same event for one tenant returns the existing job, while identical deal identifiers from different tenants do not conflict.

## Transient and terminal failures

- 429, 5xx, and network failures return the record to the queue with exponential delay;
- the total number of attempts is bounded by a shared policy;
- a permanent 401 after one OAuth refresh moves the job to `AUTH_FAILED`;
- other permanent 4xx responses move it to `DEAD`;
- a stale event finishes as `DONE` with `STALE_EVENT` without invoking the LLM;
- stuck `RUNNING` jobs are recovered or terminated after the attempt limit is exhausted.

## Model JSON validation

System instructions are passed separately from the untrusted conversation. The response is validated against both the published Draft 2020-12 schema and a Pydantic model that forbids additional fields. An invalid response is retried a bounded number of times without including the original invalid text in the corrective instruction. After retries are exhausted, the system creates a `MANUAL_REVIEW` result.

Raw messages and the provider's full response are not stored. The database retains the normalized result, prompt hash, schema hash, version, model metadata, token usage, cost, latency, and the fallback indicator.

## Tenant isolation

- a public tenant is identified by an unguessable identifier;
- the token is compared by hash through `hmac.compare_digest`;
- idempotency and queries are scoped by `tenant_id`;
- job, result, recipient, and delivery relations are protected by composite foreign keys;
- the result-read route always filters by both result identifier and tenant;
- tests cover identical `deal_id` values across tenants and prevent cross-tenant reads.

In the public version, the webhook token is sent in the `X-Tenant-Token` header rather than in the URL. This is a deliberate security adaptation of the standalone sample and is not presented as the unchanged source design.

## Local run

Docker and Docker Compose are required.

```bash
cp .env.example .env
docker compose up --build
```

PostgreSQL, migrations, synthetic seeding, the API, and the worker start in sequence. Health check:

```bash
curl http://127.0.0.1:8000/health
```

Synthetic event:

```bash
set -a
. ./.env
set +a

curl -X POST \
  "http://127.0.0.1:8000/webhooks/${SAMPLE_TENANT_PUBLIC_ID}" \
  -H "Content-Type: application/json" \
  -H "X-Tenant-Token: ${SAMPLE_TENANT_TOKEN}" \
  -H "X-Trace-Id: local-example-trace" \
  -d '{
    "event_id": "local-event-1",
    "deal_id": 1001,
    "status": "REJECTED",
    "updated_at": "2030-01-01T12:00:00Z"
  }'
```

Local integrations are deterministic: the CRM returns a synthetic conversation, the LLM returns valid synthetic JSON, and the notification implementation records only the delivery fact without content.

Stop the environment:

```bash
docker compose down
```

The local database volume can be removed with the deliberate command `docker compose down --volumes`; this is never executed automatically.

## Tests and checks

Environment setup:

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

The checks can be reproduced separately:

```bash
pytest tests -v
pytest tests --cov=app --cov-branch --cov-report=term-missing --cov-fail-under=80
ruff check .
ruff format --check .
mypy app
semgrep --metrics off --disable-version-check --config semgrep/rules.yml --error app tests
radon cc app --show-complexity --average
gitleaks dir --redact .
gitleaks git --redact --log-opts=--all .
```

The combined set, except for Gitleaks:

```bash
make verify
```

The concurrency test requires PostgreSQL and `POSTGRES_TEST_DATABASE_URL`. GitHub Actions provisions the database automatically. Radon produces a visible complexity report; its command does not provide a reliable threshold exit code, so the result is exposed for evaluation rather than silently ignored.

## Trade-offs

- PostgreSQL reduces the number of infrastructure components but offers less routing and queue-management capability than a dedicated broker.
- Integration interfaces are retained while real transports are excluded; the sample demonstrates errors and boundaries, not compatibility with a specific provider.
- The production migration history is reduced to one initial migration for the selected slice.
- The webhook inbox stores normalized event fields rather than the raw body: this reduces the risk of exposing conversations but limits later re-parsing of the original event.
- Moving the token from the URL to a header is an explicitly documented security adaptation of the public sample.
- Development tools share one dependency file for evaluation reproducibility; a production image should separate them.

## Known limitations

- notification delivery is not implemented as a complete transactional outbox;
- a failure after external delivery but before persisting `SENT` can cause a repeated side effect;
- retry limits for some transient error classes need further formalization;
- programmatic schema and scenario tests do not replace a labeled LLM quality-evaluation set;
- local implementations do not make real network requests and do not test a specific CRM protocol;
- the queue uses database polling and does not implement priorities, delayed groups, or fairness between tenants;
- the sample does not include user-managed OAuth encryption keys: the storage mechanism is intentionally excluded, while token refresh is demonstrated through a synthetic implementation.

Further development of these limitations requires separate work and is not part of this architecture sample.
