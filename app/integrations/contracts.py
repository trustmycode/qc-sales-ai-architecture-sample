from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from app.domain.states import DealStatus


class CRMHTTPError(RuntimeError):
    def __init__(self, status_code: int):
        self.status_code = status_code
        super().__init__(f"CRM request failed with status {status_code}")


class CRMNetworkError(RuntimeError):
    pass


class NotificationHTTPError(RuntimeError):
    def __init__(self, status_code: int):
        self.status_code = status_code
        super().__init__(f"Notification request failed with status {status_code}")


class NotificationNetworkError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class DealSnapshot:
    deal_id: int
    status: DealStatus


@dataclass(frozen=True, slots=True)
class ConversationMessage:
    message_id: str
    text: str


@dataclass(frozen=True, slots=True)
class LLMUsage:
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    cost_usd: Decimal | None = None


@dataclass(frozen=True, slots=True)
class LLMResponse:
    raw_text: str
    provider: str
    model: str
    latency_ms: int
    usage: LLMUsage


class CRMClient(Protocol):
    async def get_deal(self, deal_id: int, access_token: str) -> DealSnapshot: ...

    async def get_conversation(
        self, deal_id: int, access_token: str
    ) -> list[ConversationMessage]: ...


class OAuthTokenProvider(Protocol):
    async def get_token(self, tenant_id: int) -> str: ...

    async def refresh_token(self, tenant_id: int) -> str: ...


class LLMClient(Protocol):
    async def analyze(
        self,
        *,
        instructions: str,
        messages: list[dict[str, str]],
        response_schema: dict,
    ) -> LLMResponse: ...


class NotificationClient(Protocol):
    async def send(self, destination: str, message: str) -> None: ...
