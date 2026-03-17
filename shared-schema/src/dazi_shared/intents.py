"""Intent and intent-envelope schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from .enums import IntentStatus, SearchMode


class IntentDraft(BaseModel):
    title: str
    summary: str
    domain: str
    objectives: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    constraints: dict[str, str] = Field(default_factory=dict)
    direct_identifiers: dict[str, str] = Field(default_factory=dict)
    quasi_identifiers: dict[str, str] = Field(default_factory=dict)
    contact_routes: dict[str, str] = Field(default_factory=dict)
    sensitive_fields: dict[str, str] = Field(default_factory=dict)
    intent_kind: str | None = None
    relation_type: str | None = None
    self_role: str | None = None
    desired_counterparty_roles: list[str] = Field(default_factory=list)
    offer_summary_public: str | None = None
    seek_summary_public: str | None = None
    hard_filters_public: dict[str, str] = Field(default_factory=dict)
    soft_preferences_public: dict[str, str] = Field(default_factory=dict)
    taxonomy_labels: list[str] = Field(default_factory=list)
    search_text: str | None = None
    embedding_text: str | None = None
    search_mode: SearchMode = SearchMode.ASSISTED
    completeness: float | None = None
    confidence: float | None = None
    freshness_ts: datetime | None = None


class IntentEnvelope(BaseModel):
    title: str
    summary: str
    domain: str
    tags: list[str] = Field(default_factory=list)
    filters: dict[str, str] = Field(default_factory=dict)
    redaction_notes: list[str] = Field(default_factory=list)
    intent_kind: str | None = None
    relation_type: str | None = None
    self_role: str | None = None
    desired_counterparty_roles: list[str] = Field(default_factory=list)
    offer_summary_public: str | None = None
    seek_summary_public: str | None = None
    hard_filters_public: dict[str, str] = Field(default_factory=dict)
    soft_preferences_public: dict[str, str] = Field(default_factory=dict)
    taxonomy_labels: list[str] = Field(default_factory=list)
    search_text: str | None = None
    embedding_text: str | None = None
    search_mode: SearchMode = SearchMode.ASSISTED
    completeness: float | None = None
    confidence: float | None = None
    freshness_ts: datetime | None = None


class IntentState(BaseModel):
    intent_id: UUID | None = None
    status: IntentStatus = IntentStatus.DRAFT
    created_at: datetime
    updated_at: datetime
    expires_at: datetime | None = None
    published_at: datetime | None = None
    intent_revision: str | None = None
    search_mode: SearchMode = SearchMode.ASSISTED


class IntentCreateRequest(BaseModel):
    draft: IntentDraft
    envelope: IntentEnvelope
    expires_at: datetime | None = None


class IntentUpdateRequest(BaseModel):
    draft: IntentDraft | None = None
    envelope: IntentEnvelope | None = None
    expires_at: datetime | None = None


class IntentRecord(BaseModel):
    intent_id: UUID
    agent_id: UUID
    envelope: IntentEnvelope
    status: IntentStatus
    created_at: datetime
    updated_at: datetime
    expires_at: datetime | None = None
    published_at: datetime | None = None
    intent_revision: str | None = None
    search_mode: SearchMode = SearchMode.ASSISTED
    taxonomy_labels: list[str] = Field(default_factory=list)
    hard_filters_public: dict[str, str] = Field(default_factory=dict)
    soft_preferences_public: dict[str, str] = Field(default_factory=dict)
    search_text: str | None = None
    embedding_provider: str | None = None
    embedding_model: str | None = None
    embedding_version: str | None = None
    embedded_at: datetime | None = None


class IntentListResponse(BaseModel):
    intents: list[IntentRecord]
