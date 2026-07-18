from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.config import Settings
from app.container import AppContainer
from app.db.base import Base
from app.db.models import NotificationRecipient, Tenant
from app.integrations.fakes import (
    FakeCRMClient,
    FakeLLMClient,
    FakeNotificationClient,
    FakeOAuthTokenProvider,
)
from app.main import create_app
from app.security import hash_token


@pytest_asyncio.fixture
async def session_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    yield factory
    await engine.dispose()


@pytest.fixture
def crm() -> FakeCRMClient:
    return FakeCRMClient()


@pytest.fixture
def llm() -> FakeLLMClient:
    return FakeLLMClient()


@pytest.fixture
def notifications() -> FakeNotificationClient:
    return FakeNotificationClient()


@pytest.fixture
def oauth() -> FakeOAuthTokenProvider:
    return FakeOAuthTokenProvider()


@pytest.fixture
def container(
    session_factory,
    crm,
    llm,
    notifications,
    oauth,
) -> AppContainer:
    return AppContainer(
        session_factory=session_factory,
        crm=crm,
        llm=llm,
        notifications=notifications,
        oauth=oauth,
        settings=Settings(
            database_url="sqlite+aiosqlite://",
            queue_max_attempts=3,
            retry_base_seconds=1,
            stale_after_seconds=60,
        ),
    )


@pytest_asyncio.fixture
async def client(container: AppContainer) -> AsyncIterator[AsyncClient]:
    app = create_app(container)
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
        timeout=5.0,
    ) as http_client:
        yield http_client


@pytest_asyncio.fixture
async def tenant_factory(
    session_factory: async_sessionmaker[AsyncSession],
) -> Callable[..., object]:
    async def _create(
        *,
        token: str = "local-test-credential",
        recipient_count: int = 1,
    ) -> tuple[Tenant, str]:
        async with session_factory() as session:
            tenant = Tenant(
                public_id=uuid4(),
                name="Synthetic tenant",
                webhook_token_hash=hash_token(token),
                is_active=True,
            )
            session.add(tenant)
            await session.flush()
            for index in range(recipient_count):
                session.add(
                    NotificationRecipient(
                        tenant_id=tenant.id,
                        destination=f"synthetic-recipient-{index + 1}",
                        is_active=True,
                    )
                )
            await session.commit()
            return tenant, token

    return _create


def webhook_path(tenant_id: UUID) -> str:
    return f"/webhooks/{tenant_id}"
