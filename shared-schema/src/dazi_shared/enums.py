"""Core DAZI enums shared by the server and client."""

from enum import StrEnum as _StrEnum


class StrEnum(_StrEnum):
    """String enum with sensible string rendering."""

    def __str__(self) -> str:
        return str(self.value)


class Audience(StrEnum):
    CLOUD = "cloud"
    PEER_AGENT = "peer_agent"
    PEER_HUMAN = "peer_human"
    CONNECTION = "connection"


class DisclosureStage(StrEnum):
    LOCAL = "S0_local"
    PUBLISHED = "S1_published"
    FIT_CHECK = "S2_fit_check"
    NEGOTIATION = "S3_negotiation"
    PROPOSAL = "S4_proposal"
    CONNECTED = "S5_connected"


class DisclosurePurpose(StrEnum):
    MATCH = "match"
    NEGOTIATE = "negotiate"
    CONNECT = "connect"
    SUPPORT = "support"


class FieldClass(StrEnum):
    SECRET_MATERIAL = "secret_material"
    DIRECT_IDENTIFIER = "direct_identifier"
    QUASI_IDENTIFIER = "quasi_identifier"
    PUBLIC_FIT = "public_fit"
    SENSITIVE_SPECIAL = "sensitive_special"
    CONTACT_ROUTE = "contact_route"


class PolicyAction(StrEnum):
    DENY = "deny"
    EXACT = "exact"
    TRANSFORM = "transform"
    APPROVAL_ONLY = "approval_only"


class TransformKind(StrEnum):
    REGION_ONLY = "region_only"
    AGE_BUCKET = "age_bucket"
    SUMMARY = "summary"
    ALIAS = "alias"
    INVITE_LINK = "invite_link"
    HASH_ONLY = "hash_only"


class OverrideClass(StrEnum):
    NONE = "none"
    ONE_SHOT_APPROVAL = "one_shot_approval"
    POLICY_EDIT_REQUIRED = "policy_edit_required"


class IntentStatus(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    PAUSED = "paused"
    CLOSED = "closed"
    EXPIRED = "expired"
    WITHDRAWN = "withdrawn"


class MatchStatus(StrEnum):
    CANDIDATE = "candidate"
    EXPOSED = "exposed"
    DISMISSED = "dismissed"
    OPENED_SESSION = "opened_session"
    STALE = "stale"
    SUPPRESSED = "suppressed"
    CONNECTED = "connected"
    BLOCKED = "blocked"


class SearchMode(StrEnum):
    MANUAL = "manual"
    ASSISTED = "assisted"
    DELEGATED_LIMITED = "delegated_limited"


class SessionStatus(StrEnum):
    OPEN = "open"
    CLOSED = "closed"
    BLOCKED = "blocked"
    EXPIRED = "expired"


class SessionStage(StrEnum):
    FIT_CHECK = "S2_fit_check"
    NEGOTIATION = "S3_negotiation"
    PROPOSAL = "S4_proposal"
    CONNECTED = "S5_connected"


class ProposalState(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    EXPIRED = "expired"


class ConnectionStatus(StrEnum):
    ACTIVE = "active"
    ARCHIVED = "archived"
    BLOCKED = "blocked"


class ConnectionMode(StrEnum):
    RELAY_ONLY = "relay_only"
    APPROVED_CONTACT_EXCHANGE = "approved_contact_exchange"


class ReportStatus(StrEnum):
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    UPHELD = "upheld"
    DISMISSED = "dismissed"
    RESOLVED = "resolved"


class ModerationState(StrEnum):
    NONE = "none"
    UNDER_REVIEW = "under_review"
    THROTTLED = "throttled"
    SUSPENDED = "suspended"


class TrustEventType(StrEnum):
    SUCCESSFUL_CONNECTION = "successful_connection"
    UPHELD_REPORT = "upheld_report"
    CONSENT_VIOLATION = "consent_violation"
    BLOCK_EVENT = "block_event"
    RESPONSE_RELIABILITY = "response_reliability"


class TrustProjection(StrEnum):
    PEER = "peer"
    SELF = "self"
    MODERATOR = "moderator"


class SyncEventType(StrEnum):
    INTENT_MATCH_FOUND = "intent_match_found"
    INTENT_MATCH_REFRESHED = "intent_match_refreshed"
    INTENT_MATCH_INVALIDATED = "intent_match_invalidated"
    SESSION_OPENED = "session_opened"
    SESSION_MESSAGE_RECEIVED = "session_message_received"
    SESSION_CLOSED = "session_closed"
    PROPOSAL_RECEIVED = "proposal_received"
    PROPOSAL_DECIDED = "proposal_decided"
    CONNECTION_CREATED = "connection_created"
    CONNECTION_MODE_CHANGED = "connection_mode_changed"
    REPORT_STATUS_CHANGED = "report_status_changed"
    AGENT_THROTTLED = "agent_throttled"


class DecisionEntryType(StrEnum):
    POLICY_DENIED = "policy_denied"
    APPROVAL_REQUIRED = "approval_required"
    PROPOSAL_RECEIVED = "proposal_received"
    PROPOSAL_DECIDED = "proposal_decided"
    SESSION_CLOSED = "session_closed"
    CONNECTION_BLOCKED = "connection_blocked"


class DecisionEntryState(StrEnum):
    OPEN = "open"
    RESOLVED = "resolved"
    EXPIRED = "expired"
