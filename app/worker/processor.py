from __future__ import annotations

import logging
from uuid import uuid4

from app.container import AppContainer
from app.domain.states import DealStatus, JobStatus
from app.integrations.contracts import (
    ConversationMessage,
    CRMHTTPError,
    CRMNetworkError,
    DealSnapshot,
)
from app.observability.context import tenant_id_var, trace_id_var
from app.repositories.job_queue import (
    claim_next_job,
    fail_job,
    finish_job,
    retry_job,
)
from app.services.analysis import persist_analysis_and_deliveries
from app.services.model_validation import analyze_with_validation

logger = logging.getLogger(__name__)


async def _record_crm_failure(
    container: AppContainer, *, job_id: int, error: CRMHTTPError | CRMNetworkError
) -> None:
    async with container.session_factory() as session:
        if isinstance(error, CRMNetworkError):
            await retry_job(
                session,
                job_id=job_id,
                error_code="CRM_NETWORK",
                max_attempts=container.settings.queue_max_attempts,
                base_seconds=container.settings.retry_base_seconds,
            )
        elif error.status_code == 401:
            await fail_job(
                session,
                job_id=job_id,
                status=JobStatus.AUTH_FAILED,
                error_code="CRM_401",
            )
        elif error.status_code == 429 or error.status_code >= 500:
            await retry_job(
                session,
                job_id=job_id,
                error_code=f"CRM_{error.status_code}",
                max_attempts=container.settings.queue_max_attempts,
                base_seconds=container.settings.retry_base_seconds,
            )
        else:
            await fail_job(
                session,
                job_id=job_id,
                status=JobStatus.DEAD,
                error_code=f"CRM_{error.status_code}",
            )
        await session.commit()


async def _get_deal_with_refresh(
    container: AppContainer, tenant_id: int, deal_id: int
) -> tuple[DealSnapshot, str]:
    token = await container.oauth.get_token(tenant_id)
    try:
        deal = await container.crm.get_deal(deal_id, token)
    except CRMHTTPError as error:
        if error.status_code != 401:
            raise
        token = await container.oauth.refresh_token(tenant_id)
        deal = await container.crm.get_deal(deal_id, token)
    return deal, token


async def _get_conversation_with_refresh(
    container: AppContainer, tenant_id: int, deal_id: int, token: str
) -> list[ConversationMessage]:
    try:
        return await container.crm.get_conversation(deal_id, token)
    except CRMHTTPError as error:
        if error.status_code != 401:
            raise
        refreshed = await container.oauth.refresh_token(tenant_id)
        return await container.crm.get_conversation(deal_id, refreshed)


async def process_one_job(container: AppContainer, *, worker_id: str | None = None) -> bool:
    effective_worker_id = worker_id or f"worker-{uuid4().hex[:8]}"
    async with container.session_factory() as session:
        work = await claim_next_job(session, worker_id=effective_worker_id)
        if work is None:
            await session.rollback()
            return False
        # The claim is committed before any external I/O. No row lock or transaction
        # is held while CRM or LLM is processing the work item.
        await session.commit()

    trace_token = trace_id_var.set(work.trace_id)
    tenant_token = tenant_id_var.set(work.tenant_id)
    try:
        try:
            deal, access_token = await _get_deal_with_refresh(
                container, work.tenant_id, work.deal_id
            )
            if deal.status != DealStatus.REJECTED:
                async with container.session_factory() as session:
                    await finish_job(
                        session,
                        job_id=work.job_id,
                        result_code="STALE_EVENT",
                    )
                    await session.commit()
                logger.info("job.skipped_stale_state", extra={"deal_id": work.deal_id})
                return True

            conversation = await _get_conversation_with_refresh(
                container, work.tenant_id, work.deal_id, access_token
            )
        except (CRMHTTPError, CRMNetworkError) as error:
            await _record_crm_failure(container, job_id=work.job_id, error=error)
            logger.warning(
                "job.crm_failure",
                extra={"job_id": work.job_id, "error_type": type(error).__name__},
            )
            return True

        messages = [{"id": item.message_id, "text": item.text} for item in conversation]
        result = await analyze_with_validation(container.llm, messages=messages)
        await persist_analysis_and_deliveries(
            container.session_factory,
            job_id=work.job_id,
            tenant_id=work.tenant_id,
            deal_id=work.deal_id,
            result=result,
        )
        logger.info(
            "job.completed",
            extra={"job_id": work.job_id, "used_fallback": result.used_fallback},
        )
        return True
    finally:
        trace_id_var.reset(trace_token)
        tenant_id_var.reset(tenant_token)
