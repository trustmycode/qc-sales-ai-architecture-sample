from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.domain.states import DealStatus


class WebhookEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    deal_id: int = Field(gt=0)
    status: DealStatus
    updated_at: datetime


class WebhookAccepted(BaseModel):
    accepted: bool = True
    duplicate: bool
    job_id: int


class AnalysisPublic(BaseModel):
    id: int
    deal_id: int
    decision: str
    confidence: float
    used_fallback: bool
