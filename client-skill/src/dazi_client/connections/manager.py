"""Connection persistence and API helpers."""

from __future__ import annotations

from datetime import UTC, datetime

from dazi_client.audit.logger import AuditLogger
from dazi_client.crypto.vault import approved_contacts_vault
from dazi_client.http.api_client import ApiClient
from dazi_client.state.manager import StateManager


class ConnectionManager:
    def __init__(self, state: StateManager, audit: AuditLogger) -> None:
        self.state = state
        self.audit = audit

    def refresh(self, api: ApiClient) -> dict:
        payload = api.get("/v1/connections")
        self.state.write_json(self.state.paths.connections / "connections.json", payload)
        return payload

    def create(
        self,
        api: ApiClient,
        proposal_id: str,
        mode: str = "relay_only",
        sealed_contact_payload: str | None = None,
        local_contact_payload: str | None = None,
        passphrase: str | None = None,
        peer_agent_id: str | None = None,
        label: str | None = None,
    ) -> dict:
        payload = {
            "proposal_id": proposal_id,
            "mode": mode,
            "sealed_contact_payload": sealed_contact_payload,
        }
        response = api.post("/v1/connections", payload)
        self.refresh(api)
        if local_contact_payload and passphrase:
            self.store_approved_contact(
                passphrase=passphrase,
                connection_id=response["connection_id"],
                peer_agent_id=peer_agent_id,
                label=label,
                contact_payload=local_contact_payload,
                mode=mode,
            )
        self.audit.log(
            "connection_created",
            f"Created connection from proposal {proposal_id}",
            {"proposal_id": proposal_id},
        )
        return response

    def store_approved_contact(
        self,
        passphrase: str,
        connection_id: str,
        contact_payload: str,
        mode: str,
        peer_agent_id: str | None = None,
        label: str | None = None,
    ) -> dict:
        path = self.state.paths.connections / "approved-contacts.enc"
        existing = approved_contacts_vault.read(path, passphrase, default={"contacts": []})
        record = {
            "connection_id": connection_id,
            "peer_agent_id": peer_agent_id,
            "label": label or "",
            "contact_payload": contact_payload,
            "mode": mode,
            "approved_at": datetime.now(UTC).isoformat(),
        }
        existing.setdefault("contacts", []).append(record)
        approved_contacts_vault.write(path, passphrase, existing)
        self.audit.log(
            "approved_contact_stored",
            f"Stored approved contact material for connection {connection_id}",
            {"connection_id": connection_id},
        )
        return record

    def load_approved_contacts(self, passphrase: str) -> dict:
        path = self.state.paths.connections / "approved-contacts.enc"
        return approved_contacts_vault.read(path, passphrase, default={"contacts": []})
