"""Proposal lifecycle schemas."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from .enums import ProposalState


class ProposalCreate(BaseModel):
    proposal_type: str
    summary: str
    requested_mode: str = "relay_only"
    contact_payload: str | None = None
    metadata: dict[str, str] = Field(default_factory=dict)


class ProposalDecision(BaseModel):
    decision: Literal["accept", "reject"]
    reason: str | None = None


class ProposalRecord(BaseModel):
    proposal_id: UUID
    session_id: UUID
    created_by_agent_id: UUID
    target_agent_id: UUID
    state: ProposalState
    summary: str
    requested_mode: str
    created_at: datetime
    updated_at: datetime
    expires_at: datetime
    metadata: dict[str, str] = Field(default_factory=dict)


class ProposalListResponse(BaseModel):
    proposals: list[ProposalRecord]
