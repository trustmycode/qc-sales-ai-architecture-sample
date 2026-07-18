from __future__ import annotations

import logging
from uuid import uuid4

from app.container import AppContainer
from app.domain.states import DeliveryStatus
from app.integrations.contracts import NotificationHTTPError, NotificationNetworkError
from app.observability.context import tenant_id_var
from app.repositories.deliveries import (
    claim_next_delivery,
    complete_delivery,
    fail_delivery,
    retry_delivery,
)

logger = logging.getLogger(__name__)


async def process_one_delivery(container: AppContainer, *, worker_id: str | None = None) -> bool:
    effective_worker_id = worker_id or f"delivery-{uuid4().hex[:8]}"
    async with container.session_factory() as session:
        work = await claim_next_delivery(session, worker_id=effective_worker_id)
        if work is None:
            await session.rollback()
            return False
        # Commit before the side effect. A crash after send and before the next
        # commit can still produce a duplicate; this limitation is documented.
        await session.commit()

    tenant_token = tenant_id_var.set(work.tenant_id)
    try:
        try:
            await container.notifications.send(
                work.destination,
                "A synthetic analysis result is ready for review.",
            )
        except NotificationHTTPError as error:
            async with container.session_factory() as session:
                if error.status_code in {401, 403}:
                    await fail_delivery(
                        session,
                        delivery_id=work.delivery_id,
                        status=DeliveryStatus.AUTH_FAILED,
                        error_code=f"NOTIFICATION_{error.status_code}",
                    )
                elif error.status_code == 429 or error.status_code >= 500:
                    await retry_delivery(
                        session,
                        delivery_id=work.delivery_id,
                        error_code=f"NOTIFICATION_{error.status_code}",
                        max_attempts=container.settings.queue_max_attempts,
                        base_seconds=container.settings.retry_base_seconds,
                    )
                else:
                    await fail_delivery(
                        session,
                        delivery_id=work.delivery_id,
                        status=DeliveryStatus.DEAD,
                        error_code=f"NOTIFICATION_{error.status_code}",
                    )
                await session.commit()
            return True
        except NotificationNetworkError:
            async with container.session_factory() as session:
                await retry_delivery(
                    session,
                    delivery_id=work.delivery_id,
                    error_code="NOTIFICATION_NETWORK",
                    max_attempts=container.settings.queue_max_attempts,
                    base_seconds=container.settings.retry_base_seconds,
                )
                await session.commit()
            return True

        async with container.session_factory() as session:
            await complete_delivery(session, delivery_id=work.delivery_id)
            await session.commit()
        logger.info("notification.sent", extra={"delivery_id": work.delivery_id})
        return True
    finally:
        tenant_id_var.reset(tenant_token)
