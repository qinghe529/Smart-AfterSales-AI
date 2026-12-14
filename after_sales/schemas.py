"""Typed data structures used across the after-sales services."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class SessionContext(BaseModel):
    session_id: str
    user_id: str | None = None
    active_order_no: str | None = None
    last_category: str | None = None
    last_intent: str | None = None
    last_citations: list[dict[str, Any]] = Field(default_factory=list)
    expires_at: datetime | None = None
    updated_at: datetime | None = None


class OrderFact(BaseModel):
    order_no: str
    user_id: str
    product_name: str
    order_status: str
    payment_status: str
    logistics_company: str | None = None
    tracking_no: str | None = None
    shipped_at: datetime | None = None
    delivered_at: datetime | None = None
    after_sales_deadline: datetime | None = None
    delivered_days_ago: int | None = None
    days_since_shipped: int | None = None


class OrderResolution(BaseModel):
    status: str
    reason: str | None = None
    order_no: str | None = None
    order_no_masked: str | None = None
    fact: OrderFact | None = None
    candidates: list[str] = Field(default_factory=list)


class FAQHit(BaseModel):
    question: str
    answer: str
    score: float
    category: str
    knowledge_version: str


class Citation(BaseModel):
    doc_id: str
    title: str
    section: str | None = None
    category: str
    version: str | None = None
    page_no: int | None = None
    score: float | None = None
    content: str | None = Field(default=None, exclude=True)


class EvidenceDecision(BaseModel):
    passed: bool
    confidence: float | None = None
    action: str
    reason: str | None = None
    details: list[str] = Field(default_factory=list)


class RouteDecision(BaseModel):
    route: str
    category: str
    intent: str
    strategy: str | None = None
    need_human: bool = False
    handoff_reason: str | None = None
    clarification: str | None = None


class AnswerResult(BaseModel):
    answer: str
    session_id: str
    route: str
    intent: str
    category: str
    citations: list[Citation] = Field(default_factory=list)
    confidence: float | None = None
    need_human: bool = False
    handoff_reason: str | None = None
    clarification: str | None = None
    processing_time: float = 0.0
