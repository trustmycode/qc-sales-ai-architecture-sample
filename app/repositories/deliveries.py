from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import NotificationDelivery, NotificationRecipient
from app.domain.retry_policy import decide_retry
from app.domain.states import DeliveryStatus


@dataclass(frozen=True, slots=True)
class DeliveryWorkItem:
    delivery_id: int
    tenant_id: int
    destination: str
    attempts: int


async def claim_next_delivery(session: AsyncSession, *, worker_id: str) -> DeliveryWorkItem | None:
    now = datetime.now(UTC)
    statement = (
        select(NotificationDelivery, NotificationRecipient)
        .join(NotificationRecipient, NotificationRecipient.id == NotificationDelivery.recipient_id)
        .where(
            NotificationDelivery.status.in_([DeliveryStatus.READY, DeliveryStatus.RETRY]),
            or_(
                NotificationDelivery.next_run_at.is_(None),
                NotificationDelivery.next_run_at <= now,
            ),
        )
        .order_by(NotificationDelivery.next_run_at, NotificationDelivery.id)
        .with_for_update(skip_locked=True, of=NotificationDelivery)
        .limit(1)
    )
    row = (await session.execute(statement)).first()
    if row is None:
        return None
    delivery, recipient = row
    delivery.status = DeliveryStatus.RUNNING
    delivery.attempts += 1
    delivery.locked_at = now
    delivery.lock_owner = worker_id
    await session.flush()
    return DeliveryWorkItem(
        delivery_id=delivery.id,
        tenant_id=delivery.tenant_id,
        destination=recipient.destination,
        attempts=delivery.attempts,
    )


async def complete_delivery(session: AsyncSession, *, delivery_id: int) -> None:
    delivery = await session.get(NotificationDelivery, delivery_id)
    if delivery is None:
        return
    delivery.status = DeliveryStatus.SENT
    delivery.sent_at = datetime.now(UTC)
    delivery.locked_at = None
    delivery.lock_owner = None
    delivery.last_error_code = None


async def fail_delivery(
    session: AsyncSession,
    *,
    delivery_id: int,
    status: DeliveryStatus,
    error_code: str,
) -> None:
    delivery = await session.get(NotificationDelivery, delivery_id)
    if delivery is None:
        return
    delivery.status = status
    delivery.last_error_code = error_code
    delivery.locked_at = None
    delivery.lock_owner = None


async def retry_delivery(
    session: AsyncSession,
    *,
    delivery_id: int,
    error_code: str,
    max_attempts: int,
    base_seconds: int,
) -> None:
    delivery = await session.get(NotificationDelivery, delivery_id)
    if delivery is None:
        return
    decision = decide_retry(
        attempts=delivery.attempts,
        max_attempts=max_attempts,
        base_seconds=base_seconds,
    )
    delivery.status = DeliveryStatus.RETRY if decision.should_retry else DeliveryStatus.DEAD
    delivery.next_run_at = datetime.now(UTC) + timedelta(seconds=decision.delay_seconds)
    delivery.last_error_code = error_code
    delivery.locked_at = None
    delivery.lock_owner = None
