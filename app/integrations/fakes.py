from __future__ import annotations

import json
from collections import defaultdict
from decimal import Decimal

from app.domain.states import DealStatus
from app.integrations.contracts import (
    ConversationMessage,
    DealSnapshot,
    LLMResponse,
    LLMUsage,
)


class FakeCRMClient:
    def __init__(self) -> None:
        self.deals: dict[int, DealSnapshot] = {}
        self.conversations: dict[int, list[str]] = {}
        self.failures: list[Exception] = []
        self.deal_calls = 0
        self.conversation_calls = 0

    async def get_deal(self, deal_id: int, access_token: str) -> DealSnapshot:
        del access_token
        self.deal_calls += 1
        if self.failures:
            raise self.failures.pop(0)
        return self.deals.get(
            deal_id,
            DealSnapshot(deal_id=deal_id, status=DealStatus.REJECTED),
        )

    async def get_conversation(self, deal_id: int, access_token: str) -> list[ConversationMessage]:
        del access_token
        self.conversation_calls += 1
        return [
            ConversationMessage(message_id=f"message-{index + 1}", text=text)
            for index, text in enumerate(
                self.conversations.get(
                    deal_id,
                    ["Synthetic customer question", "Synthetic manager response"],
                )
            )
        ]


class FakeOAuthTokenProvider:
    def __init__(self) -> None:
        self.get_calls = 0
        self.refresh_calls = 0

    async def get_token(self, tenant_id: int) -> str:
        self.get_calls += 1
        return f"local-example-access-{tenant_id}"

    async def refresh_token(self, tenant_id: int) -> str:
        self.refresh_calls += 1
        return f"local-example-refreshed-{tenant_id}"


class FakeLLMClient:
    def __init__(self, responses: list[str] | None = None) -> None:
        self.responses = list(responses or [])
        self.calls = 0
        self.last_instructions = ""
        self.last_messages: list[dict[str, str]] = []

    async def analyze(
        self,
        *,
        instructions: str,
        messages: list[dict[str, str]],
        response_schema: dict,
    ) -> LLMResponse:
        del response_schema
        self.calls += 1
        self.last_instructions = instructions
        self.last_messages = messages
        raw_text = (
            self.responses.pop(0)
            if self.responses
            else json.dumps(
                {
                    "decision": "PASS",
                    "confidence": 0.91,
                    "reason_codes": ["SYNTHETIC_CHECK_PASSED"],
                    "evidence_message_ids": ["message-1"],
                }
            )
        )
        return LLMResponse(
            raw_text=raw_text,
            provider="fake",
            model="synthetic-model",
            latency_ms=7,
            usage=LLMUsage(
                prompt_tokens=20,
                completion_tokens=10,
                cost_usd=Decimal("0.000001"),
            ),
        )


class FakeNotificationClient:
    def __init__(self) -> None:
        self.failures: dict[str, list[Exception]] = defaultdict(list)
        self.sent: list[str] = []

    async def send(self, destination: str, message: str) -> None:
        del message
        failures = self.failures[destination]
        if failures:
            raise failures.pop(0)
        self.sent.append(destination)
