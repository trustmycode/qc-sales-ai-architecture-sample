from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import (
    AnalysisResult,
    NotificationDelivery,
    NotificationRecipient,
)
from app.repositories.job_queue import finish_job
from app.services.model_validation import PROMPT_VERSION, SCHEMA_VERSION, ValidatedAnalysis


async def persist_analysis_and_deliveries(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    job_id: int,
    tenant_id: int,
    deal_id: int,
    result: ValidatedAnalysis,
) -> int:
    async with session_factory() as session:
        analysis = AnalysisResult(
            tenant_id=tenant_id,
            deal_id=deal_id,
            decision=result.decision,
            confidence=result.confidence,
            reason_codes=result.reason_codes,
            provider=result.provider,
            model=result.model,
            prompt_version=PROMPT_VERSION,
            prompt_hash=result.prompt_hash,
            schema_version=SCHEMA_VERSION,
            schema_hash=result.schema_hash,
            prompt_tokens=result.usage.prompt_tokens,
            completion_tokens=result.usage.completion_tokens,
            cost_usd=result.usage.cost_usd,
            latency_ms=result.latency_ms,
            used_fallback=result.used_fallback,
        )
        session.add(analysis)
        await session.flush()
        recipients = list(
            (
                await session.scalars(
                    select(NotificationRecipient).where(
                        NotificationRecipient.tenant_id == tenant_id,
                        NotificationRecipient.is_active.is_(True),
                    )
                )
            ).all()
        )
        for recipient in recipients:
            session.add(
                NotificationDelivery(
                    tenant_id=tenant_id,
                    analysis_id=analysis.id,
                    recipient_id=recipient.id,
                    dedupe_key=f"analysis:{analysis.id}:recipient:{recipient.id}",
                )
            )
        await finish_job(session, job_id=job_id)
        await session.commit()
        return analysis.id
