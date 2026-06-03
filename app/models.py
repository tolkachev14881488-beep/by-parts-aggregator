from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field, HttpUrl, field_validator


class Availability(str, Enum):
    IN_STOCK = "in_stock"
    ORDER = "order"
    UNKNOWN = "unknown"


class SearchRequest(BaseModel):
    """Нормализованный запрос после разбора (внутренний и в ответе API)."""

    brand: str = Field(..., min_length=1, examples=["Volkswagen"])
    model: str = Field(..., min_length=1, examples=["Polo"])
    year: int | None = Field(None, ge=1950, le=2030)
    part_name: str = Field(..., min_length=2, examples=["тормозные колодки передние"])
    city: str | None = Field(None, examples=["Гомель"])


class PartOffer(BaseModel):
    store: str
    title: str
    brand_article: str | None = None
    price_byn: float | None = None
    currency: str = "BYN"
    availability: Availability = Availability.UNKNOWN
    delivery_hint: str | None = None
    product_url: HttpUrl
    confidence: float = Field(ge=0.0, le=1.0, default=0.7)

    @field_validator("product_url", mode="before")
    @classmethod
    def ensure_absolute_url(cls, v: Any) -> Any:
        if isinstance(v, str) and v.startswith("/"):
            raise ValueError("product_url must be absolute")
        return v


class StoreError(BaseModel):
    store: str
    message: str
    error_type: str | None = None


class SearchResult(BaseModel):
    request: SearchRequest
    results: list[PartOffer] = Field(default_factory=list)
    errors: list[StoreError] = Field(default_factory=list)
    cached: bool = False
    completed_at: datetime | None = None


class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class SearchJob(BaseModel):
    job_id: str = Field(default_factory=lambda: str(uuid4()))
    status: JobStatus = JobStatus.PENDING
    request: SearchRequest
    result: SearchResult | None = None
    error: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class JobCreatedResponse(BaseModel):
    job_id: str
    status: JobStatus


class AgentAction(BaseModel):
    type: str  # click | fill | select | press | wait
    selector: str | None = None
    label: str | None = None
    value: str | None = None
    timeout_ms: int | None = None


class AgentStepResponse(BaseModel):
    kind: str  # actions | extract | failed
    actions: list[AgentAction] = Field(default_factory=list)
    offers: list[PartOffer] = Field(default_factory=list)
    reason: str | None = None
