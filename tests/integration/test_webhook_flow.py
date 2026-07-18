from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select

from app.db.models import AnalysisResult, JobQueue, WebhookInbox
from app.worker.processor import process_one_job


def event_payload(*, event_id: str, deal_id: int, status: str = "REJECTED") -> dict:
    return {
        "event_id": event_id,
        "deal_id": deal_id,
        "status": status,
        "updated_at": datetime.now(UTC).isoformat(),
    }


@pytest.mark.asyncio
async def test_valid_webhook_creates_one_job(client, session_factory, tenant_factory):
    tenant, token = await tenant_factory()

    response = await client.post(
        f"/webhooks/{tenant.public_id}",
        headers={"X-Tenant-Token": token, "X-Trace-Id": "trace-webhook"},
        json=event_payload(event_id="event-one", deal_id=101),
    )

    assert response.status_code == 202
    assert response.json()["duplicate"] is False
    async with session_factory() as session:
        assert await session.scalar(select(func.count()).select_from(WebhookInbox)) == 1
        assert await session.scalar(select(func.count()).select_from(JobQueue)) == 1


@pytest.mark.asyncio
async def test_duplicate_webhook_does_not_create_second_job(
    client, session_factory, tenant_factory
):
    tenant, token = await tenant_factory()
    payload = event_payload(event_id="event-duplicate", deal_id=102)

    first = await client.post(
        f"/webhooks/{tenant.public_id}", headers={"X-Tenant-Token": token}, json=payload
    )
    second = await client.post(
        f"/webhooks/{tenant.public_id}", headers={"X-Tenant-Token": token}, json=payload
    )

    assert first.status_code == second.status_code == 202
    assert second.json()["duplicate"] is True
    async with session_factory() as session:
        assert await session.scalar(select(func.count()).select_from(JobQueue)) == 1


@pytest.mark.asyncio
async def test_same_deal_id_for_different_tenants_does_not_conflict(
    client, session_factory, tenant_factory
):
    first_tenant, first_token = await tenant_factory()
    second_tenant, second_token = await tenant_factory()
    payload = event_payload(event_id="shared-event", deal_id=103)

    first = await client.post(
        f"/webhooks/{first_tenant.public_id}",
        headers={"X-Tenant-Token": first_token},
        json=payload,
    )
    second = await client.post(
        f"/webhooks/{second_tenant.public_id}",
        headers={"X-Tenant-Token": second_token},
        json=payload,
    )

    assert first.status_code == second.status_code == 202
    async with session_factory() as session:
        assert await session.scalar(select(func.count()).select_from(JobQueue)) == 2


@pytest.mark.asyncio
async def test_result_of_another_tenant_is_not_available(client, session_factory, tenant_factory):
    owner, owner_token = await tenant_factory()
    stranger, stranger_token = await tenant_factory()
    async with session_factory() as session:
        result = AnalysisResult.synthetic(tenant_id=owner.id, deal_id=104)
        session.add(result)
        await session.commit()
        result_id = result.id

    owner_response = await client.get(
        f"/tenants/{owner.public_id}/analyses/{result_id}",
        headers={"X-Tenant-Token": owner_token},
    )
    stranger_response = await client.get(
        f"/tenants/{stranger.public_id}/analyses/{result_id}",
        headers={"X-Tenant-Token": stranger_token},
    )

    assert owner_response.status_code == 200
    assert stranger_response.status_code == 404


@pytest.mark.asyncio
async def test_logs_do_not_contain_token_or_conversation(client, container, tenant_factory, caplog):
    tenant, token = await tenant_factory()
    private_message = "private synthetic conversation marker"
    container.crm.conversations[105] = [private_message]

    with caplog.at_level("INFO"):
        await client.post(
            f"/webhooks/{tenant.public_id}",
            headers={"X-Tenant-Token": token},
            json=event_payload(event_id="privacy-event", deal_id=105),
        )
        await process_one_job(container)

    rendered = " ".join(record.getMessage() for record in caplog.records)
    assert token not in rendered
    assert private_message not in rendered
    assert any(getattr(record, "tenant_id", None) == tenant.id for record in caplog.records)
