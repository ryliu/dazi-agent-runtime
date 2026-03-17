"""Matching and match-assessment schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from .enums import MatchStatus


class MatchAssessment(BaseModel):
    match_id: UUID
    local_score: float
    rationale: str
    recommended_action: str
    reason_codes: list[str] = Field(default_factory=list)
    search_mode: str | None = None
    score_breakdown: dict[str, float] = Field(default_factory=dict)
    threshold_reason: str | None = None


class MatchFreshness(BaseModel):
    state: str = "fresh"
    checked_at: datetime
    source_intent_revision: str | None = None
    target_intent_revision: str | None = None


class MatchListRequest(BaseModel):
    cursor: str | None = None
    limit: int | None = None
    refresh: str = "default"
    include_stale: bool = False
    broaden: bool = False


class MatchRecord(BaseModel):
    match_id: UUID
    source_intent_id: UUID
    target_intent_id: UUID
    counterparty_agent_id: UUID
    score: float
    score_band: str
    state: MatchStatus
    status: MatchStatus
    summary: str
    matched_on: list[str] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)
    missing_slots: list[str] = Field(default_factory=list)
    freshness: MatchFreshness
    trust_band: str | None = None
    why_now: str | None = None
    exposed_at: datetime | None = None
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, object] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class MatchListResponse(BaseModel):
    matches: list[MatchRecord]
    next_cursor: str | None = None
    has_more: bool = False
    generated_at: datetime | None = None
    refresh_applied: bool = False


class MatchDismissRequest(BaseModel):
    reason: str | None = None


class OpenSessionRequest(BaseModel):
    initial_message: str | None = None
