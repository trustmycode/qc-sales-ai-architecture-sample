from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import JobQueue, Tenant, WebhookInbox
from app.domain.states import DealStatus, JobStatus
from app.security import verify_token


class TenantNotFoundError(RuntimeError):
    pass


class InvalidWebhookTokenError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class IngestionResult:
    job_id: int
    duplicate: bool
    tenant_id: int


async def ingest_webhook(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    tenant_public_id: UUID,
    supplied_token: str,
    event_id: str,
    deal_id: int,
    event_status: DealStatus,
    updated_at: datetime,
    trace_id: str,
) -> IngestionResult:
    async with session_factory() as session:
        tenant = await session.scalar(
            select(Tenant).where(
                Tenant.public_id == tenant_public_id,
                Tenant.is_active.is_(True),
            )
        )
        if tenant is None:
            raise TenantNotFoundError
        if not verify_token(supplied_token, tenant.webhook_token_hash):
            raise InvalidWebhookTokenError

        values = {
            "tenant_id": tenant.id,
            "idempotency_key": event_id,
            "event_id": event_id,
            "deal_id": deal_id,
            "event_status": event_status,
            "event_updated_at": updated_at,
            "trace_id": trace_id,
        }
        dialect = session.bind.dialect.name if session.bind is not None else ""
        insert_factory = postgresql_insert if dialect == "postgresql" else sqlite_insert
        inbox_statement = (
            insert_factory(WebhookInbox)
            .values(**values)
            .on_conflict_do_nothing(index_elements=["tenant_id", "idempotency_key"])
            .returning(WebhookInbox.id)
        )
        inbox_id = (await session.execute(inbox_statement)).scalar_one_or_none()
        duplicate = inbox_id is None
        if inbox_id is None:
            inbox_id = await session.scalar(
                select(WebhookInbox.id).where(
                    WebhookInbox.tenant_id == tenant.id,
                    WebhookInbox.idempotency_key == event_id,
                )
            )
        if inbox_id is None:
            raise RuntimeError("Idempotent inbox insert did not produce a row")

        job_statement = (
            insert_factory(JobQueue)
            .values(
                tenant_id=tenant.id,
                inbox_id=inbox_id,
                status=JobStatus.READY,
                attempts=0,
                next_run_at=datetime.now(UTC),
            )
            .on_conflict_do_nothing(index_elements=["inbox_id"])
            .returning(JobQueue.id)
        )
        job_id = (await session.execute(job_statement)).scalar_one_or_none()
        if job_id is None:
            job_id = await session.scalar(select(JobQueue.id).where(JobQueue.inbox_id == inbox_id))
        if job_id is None:
            raise RuntimeError("Idempotent job insert did not produce a row")
        await session.commit()
        return IngestionResult(job_id=job_id, duplicate=duplicate, tenant_id=tenant.id)
