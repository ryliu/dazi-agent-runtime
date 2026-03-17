"""Proposal API helpers with inbox and audit wiring."""

from __future__ import annotations

from dazi_shared.enums import DecisionEntryType

from dazi_client.audit.logger import AuditLogger
from dazi_client.http.api_client import ApiClient
from dazi_client.inbox.manager import InboxManager


class ProposalManager:
    def __init__(self, inbox: InboxManager, audit: AuditLogger) -> None:
        self.inbox = inbox
        self.audit = audit

    def list(self, api: ApiClient) -> dict:
        return api.get("/v1/proposals")

    def create(
        self,
        api: ApiClient,
        session_id: str,
        summary: str,
        requested_mode: str = "relay_only",
        contact_payload: str | None = None,
        metadata: dict[str, str] | None = None,
        proposal_type: str = "connection_request",
    ) -> dict:
        response = api.post(
            f"/v1/sessions/{session_id}/proposal",
            {
                "proposal_type": proposal_type,
                "summary": summary,
                "requested_mode": requested_mode,
                "contact_payload": contact_payload,
                "metadata": metadata or {},
            },
        )
        self.audit.log(
            "proposal_created",
            f"Created proposal for session {session_id}",
            {"session_id": session_id, "requested_mode": requested_mode},
        )
        return response

    def decide(
        self, api: ApiClient, proposal_id: str, decision: str, reason: str | None = None
    ) -> dict:
        response = api.post(
            f"/v1/proposals/{proposal_id}/decision", {"decision": decision, "reason": reason}
        )
        self.inbox.add_entry(
            entry_type=DecisionEntryType.PROPOSAL_DECIDED,
            summary=f"Proposal {proposal_id} decided as {decision}",
            related_entity_type="proposal",
            related_entity_id=proposal_id,
        )
        self.audit.log(
            "proposal_decided", f"Proposal {proposal_id} decided", {"decision": decision}
        )
        return response
