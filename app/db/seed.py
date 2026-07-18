from __future__ import annotations

import asyncio
import os
from uuid import UUID

from sqlalchemy import select

from app.config import Settings
from app.db.models import NotificationRecipient, Tenant
from app.db.session import create_session_factory
from app.security import hash_token


async def seed() -> None:
    settings = Settings.from_environment()
    factory = create_session_factory(settings.database_url)
    public_id = UUID(os.getenv("SAMPLE_TENANT_PUBLIC_ID", "11111111-1111-4111-8111-111111111111"))
    local_token = os.getenv("SAMPLE_TENANT_TOKEN", "local-example-webhook-token")
    async with factory() as session:
        tenant = await session.scalar(select(Tenant).where(Tenant.public_id == public_id))
        if tenant is None:
            tenant = Tenant(
                public_id=public_id,
                name="Synthetic Example Organization",
                webhook_token_hash=hash_token(local_token),
                is_active=True,
            )
            session.add(tenant)
            await session.flush()
            session.add_all(
                [
                    NotificationRecipient(
                        tenant_id=tenant.id,
                        destination="local-review-channel-a",
                        is_active=True,
                    ),
                    NotificationRecipient(
                        tenant_id=tenant.id,
                        destination="local-review-channel-b",
                        is_active=True,
                    ),
                ]
            )
        await session.commit()
    print(f"Synthetic tenant ready: {public_id}")


if __name__ == "__main__":
    asyncio.run(seed())
