from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.integrations.contracts import (
    CRMClient,
    LLMClient,
    NotificationClient,
    OAuthTokenProvider,
)


@dataclass(slots=True)
class AppContainer:
    session_factory: async_sessionmaker[AsyncSession]
    crm: CRMClient
    llm: LLMClient
    notifications: NotificationClient
    oauth: OAuthTokenProvider
    settings: Settings
