from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.db.models import (
    AnalysisResult,
    JobQueue,
    NotificationDelivery,
    NotificationRecipient,
)
from app.domain.states import DealStatus, DeliveryStatus, JobStatus
from app.integrations.contracts import CRMHTTPError, DealSnapshot, NotificationHTTPError
from app.services.webhook_ingestion import ingest_webhook
from app.worker.delivery import process_one_delivery
from app.worker.processor import process_one_job
from app.worker.reaper import recover_stale_work


async def enqueue(session_factory, tenant, token, *, event_id="worker-event", deal_id=201):
    return await ingest_webhook(
        session_factory,
        tenant_public_id=tenant.public_id,
        supplied_token=token,
        event_id=event_id,
        deal_id=deal_id,
        event_status=DealStatus.REJECTED,
        updated_at=datetime.now(UTC),
        trace_id="worker-trace",
    )


@pytest.mark.asyncio
async def test_reopened_deal_is_not_sent_to_llm(container, tenant_factory):
    tenant, token = await tenant_factory()
    await enqueue(container.session_factory, tenant, token, deal_id=202)
    container.crm.deals[202] = DealSnapshot(deal_id=202, status=DealStatus.REOPENED)

    assert await process_one_job(container) is True

    assert container.llm.calls == 0
    async with container.session_factory() as session:
        job = await session.scalar(select(JobQueue))
        assert job.status == JobStatus.DONE
        assert job.result_code == "STALE_EVENT"


@pytest.mark.asyncio
@pytest.mark.parametrize("status_code", [429, 500, 503])
async def test_temporary_crm_error_schedules_retry(container, tenant_factory, status_code):
    tenant, token = await tenant_factory()
    await enqueue(container.session_factory, tenant, token, deal_id=203)
    container.crm.failures.append(CRMHTTPError(status_code))

    await process_one_job(container)

    async with container.session_factory() as session:
        job = await session.scalar(select(JobQueue))
        assert job.status == JobStatus.READY
        assert job.next_run_at is not None
        assert job.last_error_code == f"CRM_{status_code}"


@pytest.mark.asyncio
async def test_unauthorized_crm_response_refreshes_oauth_token(container, tenant_factory):
    tenant, token = await tenant_factory()
    await enqueue(container.session_factory, tenant, token, deal_id=204)
    container.crm.failures.append(CRMHTTPError(401))

    await process_one_job(container)

    assert container.oauth.refresh_calls == 1
    async with container.session_factory() as session:
        job = await session.scalar(select(JobQueue))
        assert job.status == JobStatus.DONE


@pytest.mark.asyncio
async def test_persistent_unauthorized_error_is_terminal(container, tenant_factory):
    tenant, token = await tenant_factory()
    await enqueue(container.session_factory, tenant, token, deal_id=205)
    container.crm.failures.extend([CRMHTTPError(401), CRMHTTPError(401)])

    await process_one_job(container)

    async with container.session_factory() as session:
        job = await session.scalar(select(JobQueue))
        assert job.status == JobStatus.AUTH_FAILED


@pytest.mark.asyncio
@pytest.mark.parametrize("status_code", [403, 422])
async def test_permanent_crm_error_moves_job_to_dead(container, tenant_factory, status_code):
    tenant, token = await tenant_factory()
    await enqueue(container.session_factory, tenant, token, deal_id=208)
    container.crm.failures.append(CRMHTTPError(status_code))

    await process_one_job(container)

    async with container.session_factory() as session:
        job = await session.scalar(select(JobQueue))
        assert job.status == JobStatus.DEAD
        assert job.last_error_code == f"CRM_{status_code}"


@pytest.mark.asyncio
async def test_invalid_model_responses_persist_manual_review(container, tenant_factory):
    tenant, token = await tenant_factory()
    await enqueue(container.session_factory, tenant, token, deal_id=209)
    container.llm.responses.extend(["invalid", "invalid", "invalid"])

    await process_one_job(container)

    async with container.session_factory() as session:
        result = await session.scalar(select(AnalysisResult))
        assert result is not None
        assert result.decision == "MANUAL_REVIEW"
        assert result.used_fallback is True


@pytest.mark.asyncio
async def test_notification_failure_for_one_recipient_does_not_block_others(
    container, tenant_factory
):
    tenant, token = await tenant_factory(recipient_count=2)
    await enqueue(container.session_factory, tenant, token, deal_id=206)
    await process_one_job(container)
    container.notifications.failures["synthetic-recipient-1"] = [NotificationHTTPError(500)]

    await process_one_delivery(container)
    await process_one_delivery(container)

    assert container.notifications.sent == ["synthetic-recipient-2"]
    async with container.session_factory() as session:
        deliveries = list((await session.scalars(select(NotificationDelivery))).all())
        assert {item.status for item in deliveries} == {
            DeliveryStatus.RETRY,
            DeliveryStatus.SENT,
        }


@pytest.mark.asyncio
async def test_stale_job_and_delivery_are_recovered(container, tenant_factory):
    tenant, token = await tenant_factory()
    await enqueue(container.session_factory, tenant, token, deal_id=207)
    async with container.session_factory() as session:
        job = await session.scalar(select(JobQueue))
        job.status = JobStatus.RUNNING
        job.attempts = 1
        job.locked_at = datetime.now(UTC) - timedelta(minutes=5)
        analysis = AnalysisResult.synthetic(tenant_id=tenant.id, deal_id=207)
        session.add(analysis)
        await session.flush()
        recipient_id = await session.scalar(select(NotificationRecipient.id))
        assert recipient_id is not None
        delivery = NotificationDelivery.synthetic(
            tenant_id=tenant.id,
            analysis_id=analysis.id,
            recipient_id=recipient_id,
        )
        delivery.status = DeliveryStatus.RUNNING
        delivery.attempts = 1
        delivery.locked_at = datetime.now(UTC) - timedelta(minutes=5)
        session.add(delivery)
        await session.commit()

    recovered_jobs, recovered_deliveries = await recover_stale_work(
        container, now=datetime.now(UTC)
    )

    assert (recovered_jobs, recovered_deliveries) == (1, 1)
    async with container.session_factory() as session:
        job = await session.scalar(select(JobQueue))
        delivery = await session.scalar(select(NotificationDelivery))
        assert job.status == JobStatus.READY
        assert delivery.status == DeliveryStatus.RETRY
        assert job.locked_at is None
        assert delivery.locked_at is None
