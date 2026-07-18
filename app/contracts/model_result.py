from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ModelResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal["PASS", "MANUAL_REVIEW"]
    confidence: float = Field(ge=0, le=1)
    reason_codes: list[str] = Field(min_length=1, max_length=5)
    evidence_message_ids: list[str] = Field(default_factory=list, max_length=5)
