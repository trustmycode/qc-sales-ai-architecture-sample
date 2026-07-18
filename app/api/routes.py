from __future__ import annotations

import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Request, status
from sqlalchemy import select

from app.contracts.webhook import AnalysisPublic, WebhookAccepted, WebhookEvent
from app.db.models import AnalysisResult, Tenant
from app.observability.context import tenant_id_var, trace_id_var
from app.security import verify_token
from app.services.webhook_ingestion import (
    InvalidWebhookTokenError,
    TenantNotFoundError,
    ingest_webhook,
)

router = APIRouter()
logger = logging.getLogger(__name__)
TenantToken = Annotated[str, Header(alias="X-Tenant-Token", min_length=1, max_length=256)]


@router.get("/health", response_model=dict[str, str])
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post(
    "/webhooks/{tenant_public_id}",
    response_model=WebhookAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
async def receive_webhook(
    tenant_public_id: UUID,
    event: WebhookEvent,
    tenant_token: TenantToken,
    request: Request,
) -> WebhookAccepted:
    container = request.app.state.container
    try:
        result = await ingest_webhook(
            container.session_factory,
            tenant_public_id=tenant_public_id,
            supplied_token=tenant_token,
            event_id=event.event_id,
            deal_id=event.deal_id,
            event_status=event.status,
            updated_at=event.updated_at,
            trace_id=trace_id_var.get(),
        )
    except TenantNotFoundError as error:
        raise HTTPException(status_code=404, detail="Tenant not found") from error
    except InvalidWebhookTokenError as error:
        raise HTTPException(status_code=403, detail="Invalid webhook credential") from error
    context_token = tenant_id_var.set(result.tenant_id)
    try:
        logger.info(
            "webhook.accepted",
            extra={"job_id": result.job_id, "duplicate": result.duplicate},
        )
    finally:
        tenant_id_var.reset(context_token)
    return WebhookAccepted(duplicate=result.duplicate, job_id=result.job_id)


@router.get(
    "/tenants/{tenant_public_id}/analyses/{analysis_id}",
    response_model=AnalysisPublic,
)
async def get_analysis(
    tenant_public_id: UUID,
    analysis_id: int,
    tenant_token: TenantToken,
    request: Request,
) -> AnalysisPublic:
    container = request.app.state.container
    async with container.session_factory() as session:
        tenant = await session.scalar(
            select(Tenant).where(
                Tenant.public_id == tenant_public_id,
                Tenant.is_active.is_(True),
            )
        )
        if tenant is None or not verify_token(tenant_token, tenant.webhook_token_hash):
            raise HTTPException(status_code=404, detail="Analysis not found")
        result = await session.scalar(
            select(AnalysisResult).where(
                AnalysisResult.id == analysis_id,
                AnalysisResult.tenant_id == tenant.id,
            )
        )
        if result is None:
            raise HTTPException(status_code=404, detail="Analysis not found")
        return AnalysisPublic(
            id=result.id,
            deal_id=result.deal_id,
            decision=result.decision,
            confidence=float(result.confidence),
            used_fallback=result.used_fallback,
        )
