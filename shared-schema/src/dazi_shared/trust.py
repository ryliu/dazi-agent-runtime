"""Trust events and projection schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from .enums import ModerationState, TrustEventType


class TrustEvent(BaseModel):
    trust_event_id: UUID
    subject_agent_id: UUID
    event_type: TrustEventType
    value: int = 1
    created_at: datetime
    session_id: UUID | None = None
    proposal_id: UUID | None = None
    report_id: UUID | None = None


class PeerTrustView(BaseModel):
    agent_id: UUID
    response_reliability_band: str
    successful_connection_bucket: str
    upheld_report_bucket: str
    consent_issue_flag: bool
    freshness: datetime


class SelfTrustView(PeerTrustView):
    detailed_counts: dict[str, int] = Field(default_factory=dict)
    report_statuses: dict[str, int] = Field(default_factory=dict)
    remediation_state: ModerationState = ModerationState.NONE


class ModeratorTrustView(SelfTrustView):
    raw_events: list[TrustEvent] = Field(default_factory=list)
    internal_notes: list[str] = Field(default_factory=list)


class TrustEventsResponse(BaseModel):
    events: list[TrustEvent]


class TrustViewResponse(BaseModel):
    projection: str
    trust: PeerTrustView | SelfTrustView | ModeratorTrustView
