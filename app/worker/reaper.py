from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.container import AppContainer
from app.db.models import JobQueue, NotificationDelivery
from app.domain.retry_policy import decide_retry
from app.domain.states import DeliveryStatus, JobStatus


async def recover_stale_work(
    container: AppContainer, *, now: datetime | None = None
) -> tuple[int, int]:
    reference = now or datetime.now(UTC)
    threshold = reference - timedelta(seconds=container.settings.stale_after_seconds)
    recovered_jobs = 0
    recovered_deliveries = 0

    async with container.session_factory() as session:
        jobs = list(
            (
                await session.scalars(
                    select(JobQueue)
                    .where(
                        JobQueue.status == JobStatus.RUNNING,
                        JobQueue.locked_at < threshold,
                    )
                    .with_for_update(skip_locked=True)
                )
            ).all()
        )
        for job in jobs:
            decision = decide_retry(
                attempts=job.attempts,
                max_attempts=container.settings.queue_max_attempts,
                base_seconds=container.settings.retry_base_seconds,
            )
            job.status = JobStatus.READY if decision.should_retry else JobStatus.DEAD
            job.next_run_at = reference + timedelta(seconds=decision.delay_seconds)
            job.last_error_code = "STALE_LOCK"
            job.locked_at = None
            job.lock_owner = None
            recovered_jobs += 1
        await session.commit()

    async with container.session_factory() as session:
        deliveries = list(
            (
                await session.scalars(
                    select(NotificationDelivery)
                    .where(
                        NotificationDelivery.status == DeliveryStatus.RUNNING,
                        NotificationDelivery.locked_at < threshold,
                    )
                    .with_for_update(skip_locked=True)
                )
            ).all()
        )
        for delivery in deliveries:
            decision = decide_retry(
                attempts=delivery.attempts,
                max_attempts=container.settings.queue_max_attempts,
                base_seconds=container.settings.retry_base_seconds,
            )
            delivery.status = DeliveryStatus.RETRY if decision.should_retry else DeliveryStatus.DEAD
            delivery.next_run_at = reference + timedelta(seconds=decision.delay_seconds)
            delivery.last_error_code = "STALE_LOCK"
            delivery.locked_at = None
            delivery.lock_owner = None
            recovered_deliveries += 1
        await session.commit()
    return recovered_jobs, recovered_deliveries
