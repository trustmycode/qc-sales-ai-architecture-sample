import pytest

from app.integrations.fakes import FakeLLMClient
from app.services.model_validation import analyze_with_validation


@pytest.mark.asyncio
async def test_invalid_json_is_retried_a_bounded_number_of_times():
    llm = FakeLLMClient(responses=["not-json", "still-not-json", "also-not-json"])

    result = await analyze_with_validation(
        llm,
        messages=[{"id": "message-1", "text": "synthetic text"}],
        max_invalid_responses=2,
    )

    assert llm.calls == 3
    assert result.used_fallback is True
    assert result.decision == "MANUAL_REVIEW"


@pytest.mark.asyncio
async def test_schema_violation_is_retried_then_uses_manual_review():
    invalid = '{"decision":"PASS","confidence":2,"reason_codes":[]}'
    llm = FakeLLMClient(responses=[invalid, invalid])

    result = await analyze_with_validation(
        llm,
        messages=[],
        max_invalid_responses=1,
    )

    assert llm.calls == 2
    assert result.decision == "MANUAL_REVIEW"
    assert result.used_fallback is True
