"""Local DAZI state objects and audit/inbox schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from .agents import AgentSettings, PrivateProfile, PublicAgentCard
from .enums import DecisionEntryState, DecisionEntryType, OverrideClass, SearchMode
from .intents import IntentDraft, IntentEnvelope, IntentState
from .matches import MatchAssessment, MatchRecord
from .policy import DisclosurePolicy
from .sessions import NegotiationSession
from .trust import PeerTrustView, SelfTrustView


class LocalIdentity(BaseModel):
    agent_id: UUID | None = None
    public_signing_key: str
    public_encryption_key: str
    recovery_public_key: str
    device_label: str | None = None
    created_at: datetime
    updated_at: datetime


class RecoveryMaterial(BaseModel):
    agent_id: UUID | None = None
    encrypted_recovery_pack: str
    manifest: dict[str, str] = Field(default_factory=dict)


class NegotiationSessionLocal(BaseModel):
    session: NegotiationSession
    summary: str | None = None
    disclosed_fields: list[str] = Field(default_factory=list)


class DecisionInboxEntry(BaseModel):
    entry_id: UUID
    entry_type: DecisionEntryType
    state: DecisionEntryState = DecisionEntryState.OPEN
    related_entity_type: str
    related_entity_id: UUID | None = None
    reason_code: str | None = None
    summary: str
    override_class: OverrideClass = OverrideClass.NONE
    actionable: bool = False
    created_at: datetime
    updated_at: datetime


class DecisionInbox(BaseModel):
    entries: list[DecisionInboxEntry] = Field(default_factory=list)


class SyncCursorState(BaseModel):
    last_cursor: int = 0
    pending_event_acks: list[str] = Field(default_factory=list)
    pending_message_acks: list[str] = Field(default_factory=list)


class IntentSearchPolicy(BaseModel):
    intent_id: UUID
    search_mode: SearchMode = SearchMode.ASSISTED
    allow_background_refresh: bool = True
    allow_session_queueing: bool = False
    max_parallel_open_sessions: int = 3


class MatchCandidatePool(BaseModel):
    intent_id: UUID
    intent_revision: str | None = None
    generated_at: datetime
    matches: list[MatchRecord] = Field(default_factory=list)
    next_cursor: str | None = None
    last_refresh_mode: str = "default"
    last_server_cursor: str | None = None


class MatchExposureState(BaseModel):
    intent_id: UUID
    search_mode: SearchMode = SearchMode.ASSISTED
    current_cursor: str | None = None
    last_exposed_match_ids: list[UUID] = Field(default_factory=list)
    last_broadened_at: datetime | None = None
    last_forced_refresh_at: datetime | None = None
    last_reconciliation_event_id: UUID | None = None
    has_more: bool = False


class MatchAssessmentEntry(BaseModel):
    timestamp: datetime
    intent_id: UUID
    match_id: UUID
    action: str
    summary: str
    reason_codes: list[str] = Field(default_factory=list)
    user_confirmed: bool = False
    assessment: MatchAssessment | None = None


class ProposalLocal(BaseModel):
    proposal_id: UUID
    session_id: UUID
    state: str
    summary: str
    updated_at: datetime


class ConnectionLocal(BaseModel):
    connection_id: UUID
    session_id: UUID
    mode: str
    status: str
    updated_at: datetime


class TrustCache(BaseModel):
    peers: dict[str, PeerTrustView] = Field(default_factory=dict)
    self_view: SelfTrustView | None = None


class AuditEvent(BaseModel):
    event_id: UUID
    event_type: str
    created_at: datetime
    summary: str
    metadata: dict[str, str] = Field(default_factory=dict)


class LocalStateSnapshot(BaseModel):
    identity: LocalIdentity | None = None
    private_profile: PrivateProfile | None = None
    public_card: PublicAgentCard | None = None
    settings: AgentSettings = Field(default_factory=AgentSettings)
    disclosure_policy: DisclosurePolicy = Field(default_factory=DisclosurePolicy)
    intents: dict[str, IntentDraft] = Field(default_factory=dict)
    intent_envelopes: dict[str, IntentEnvelope] = Field(default_factory=dict)
    intent_states: dict[str, IntentState] = Field(default_factory=dict)
    intent_search_policies: dict[str, IntentSearchPolicy] = Field(default_factory=dict)
