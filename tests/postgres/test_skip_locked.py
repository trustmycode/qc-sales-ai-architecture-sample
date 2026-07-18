from __future__ import annotations

import asyncio
import os
from datetime import UTC, datetime

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.models import JobQueue, Tenant, WebhookInbox
from app.domain.states import DealStatus, JobStatus
from app.repositories.job_queue import claim_next_job
from app.security import hash_token

pytestmark = pytest.mark.postgres


@pytest.mark.asyncio
async def test_two_workers_do_not_claim_the_same_job():
    database_url = os.getenv("POSTGRES_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("POSTGRES_TEST_DATABASE_URL is not configured")

    engine = create_async_engine(database_url)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
        await connection.run_sync(Base.metadata.create_all)

    async with factory() as session:
        tenant = Tenant(
            name="Synthetic tenant",
            webhook_token_hash=hash_token("local-postgres-credential"),
        )
        session.add(tenant)
        await session.flush()
        for index in range(2):
            inbox = WebhookInbox(
                tenant_id=tenant.id,
                idempotency_key=f"pg-event-{index}",
                event_id=f"pg-event-{index}",
                deal_id=300 + index,
                event_status=DealStatus.REJECTED,
                event_updated_at=datetime.now(UTC),
                trace_id=f"pg-trace-{index}",
            )
            session.add(inbox)
            await session.flush()
            session.add(
                JobQueue(
                    tenant_id=tenant.id,
                    inbox_id=inbox.id,
                    status=JobStatus.READY,
                    next_run_at=datetime.now(UTC),
                )
            )
        await session.commit()

    first_session = factory()
    second_session = factory()
    try:
        first, second = await asyncio.gather(
            claim_next_job(first_session, worker_id="worker-a"),
            claim_next_job(second_session, worker_id="worker-b"),
        )
        assert first is not None and second is not None
        assert first.job_id != second.job_id
    finally:
        await first_session.rollback()
        await second_session.rollback()
        await first_session.close()
        await second_session.close()
        await engine.dispose()
