"""Pydantic schemas for request/response validation."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator


# ---- API Keys ----
class ApiKeyBase(BaseModel):
    name: str
    rate_limit: int = 100


class ApiKeyCreate(ApiKeyBase):
    pass


class ApiKeyRead(ApiKeyBase):
    id: int
    key: str
    active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ---- Events ----
class EventBase(BaseModel):
    event_type: str
    payload: dict[str, Any]


class EventCreate(EventBase):
    pass


class EventRead(EventBase):
    id: int
    api_key_id: int
    received_at: datetime

    model_config = {"from_attributes": True}

    @field_validator("payload", mode="before")
    @classmethod
    def _parse_payload(cls, v: Any) -> dict[str, Any]:
        if isinstance(v, str):
            import json

            return json.loads(v) if v else {}
        return v  # type: ignore[no-any-return]


# ---- Aggregations ----
class AggregationRequest(BaseModel):
    event_type: str | None = None
    period: str = Field(default="hour", pattern="^(hour|day)$")
    start: datetime | None = None
    end: datetime | None = None


class AggregationPoint(BaseModel):
    period: str
    count: int


class AggregationResponse(BaseModel):
    event_type: str | None
    period: str
    data: list[AggregationPoint]


# ---- Rate limit ----
class RateLimitInfo(BaseModel):
    api_key: str
    requests_remaining: int
    reset_at: datetime


# ---- Generic ----
class Message(BaseModel):
    detail: str
