from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import JobQueue, WebhookInbox
from app.domain.retry_policy import decide_retry
from app.domain.states import JobStatus


@dataclass(frozen=True, slots=True)
class JobWorkItem:
    job_id: int
    tenant_id: int
    deal_id: int
    trace_id: str
    attempts: int


async def claim_next_job(session: AsyncSession, *, worker_id: str) -> JobWorkItem | None:
    now = datetime.now(UTC)
    statement = (
        select(JobQueue, WebhookInbox)
        .join(WebhookInbox, WebhookInbox.id == JobQueue.inbox_id)
        .where(
            JobQueue.status == JobStatus.READY,
            or_(JobQueue.next_run_at.is_(None), JobQueue.next_run_at <= now),
        )
        .order_by(JobQueue.next_run_at, JobQueue.id)
        .with_for_update(skip_locked=True, of=JobQueue)
        .limit(1)
    )
    row = (await session.execute(statement)).first()
    if row is None:
        return None
    job, inbox = row
    job.status = JobStatus.RUNNING
    job.attempts += 1
    job.locked_at = now
    job.lock_owner = worker_id
    await session.flush()
    return JobWorkItem(
        job_id=job.id,
        tenant_id=job.tenant_id,
        deal_id=inbox.deal_id,
        trace_id=inbox.trace_id,
        attempts=job.attempts,
    )


async def finish_job(session: AsyncSession, *, job_id: int, result_code: str = "ANALYZED") -> None:
    job = await session.get(JobQueue, job_id)
    if job is None:
        return
    job.status = JobStatus.DONE
    job.result_code = result_code
    job.locked_at = None
    job.lock_owner = None
    job.last_error_code = None


async def fail_job(
    session: AsyncSession,
    *,
    job_id: int,
    status: JobStatus,
    error_code: str,
) -> None:
    job = await session.get(JobQueue, job_id)
    if job is None:
        return
    job.status = status
    job.last_error_code = error_code
    job.locked_at = None
    job.lock_owner = None


async def retry_job(
    session: AsyncSession,
    *,
    job_id: int,
    error_code: str,
    max_attempts: int,
    base_seconds: int,
) -> None:
    job = await session.get(JobQueue, job_id)
    if job is None:
        return
    decision = decide_retry(
        attempts=job.attempts,
        max_attempts=max_attempts,
        base_seconds=base_seconds,
    )
    job.status = JobStatus.READY if decision.should_retry else JobStatus.DEAD
    job.next_run_at = datetime.now(UTC) + timedelta(seconds=decision.delay_seconds)
    job.last_error_code = error_code
    job.locked_at = None
    job.lock_owner = None
