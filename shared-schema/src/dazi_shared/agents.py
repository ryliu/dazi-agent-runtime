"""Agent card, settings, and profile schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class PrivateProfile(BaseModel):
    display_name: str
    summary: str | None = None
    domains: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    direct_identifiers: dict[str, str] = Field(default_factory=dict)
    quasi_identifiers: dict[str, str] = Field(default_factory=dict)
    preferences: dict[str, str] = Field(default_factory=dict)
    sensitive_notes: dict[str, str] = Field(default_factory=dict)


class PublicAgentCard(BaseModel):
    headline: str
    summary: str
    domains: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    region: str | None = None
    visibility: str = "network"


class AgentCardResponse(BaseModel):
    agent_id: UUID
    card: PublicAgentCard
    updated_at: datetime


class AgentSettings(BaseModel):
    max_active_sessions: int = 5
    max_new_sessions_per_day: int = 10
    max_rounds_per_session: int = 8
    max_parallel_open_sessions_per_intent: int = 3
    session_idle_timeout_days: int = 7
    allow_new_sessions: bool = True
    allow_background_match_refresh: bool = True
    allow_direct_identifier_release: str = "mutual_human_approval_only"
    cloud_default_visibility: str = "network"


class AgentSettingsResponse(BaseModel):
    agent_id: UUID
    settings: AgentSettings
    updated_at: datetime
