"""Local trust cache persistence."""

from __future__ import annotations

from dazi_client.audit.logger import AuditLogger
from dazi_client.http.api_client import ApiClient
from dazi_client.state.manager import StateManager


class TrustCacheManager:
    def __init__(self, state: StateManager, audit: AuditLogger) -> None:
        self.state = state
        self.audit = audit

    def refresh_self(self, api: ApiClient) -> dict:
        payload = api.get("/v1/agents/me/trust")
        self.state.write_json(self.state.paths.trust / "self-view.json", payload)
        self.audit.log("trust_self_refreshed", "Refreshed self trust view")
        return payload

    def refresh_peer(self, api: ApiClient, agent_id: str) -> dict:
        payload = api.get(f"/v1/agents/{agent_id}/trust")
        cache_path = self.state.paths.trust / "peer-cache.json"
        cache = self.state.read_json(cache_path, default={"peers": {}})
        cache.setdefault("peers", {})[agent_id] = payload
        self.state.write_json(cache_path, cache)
        self.audit.log(
            "trust_peer_refreshed",
            "Refreshed peer trust view",
            {"agent_id": agent_id},
        )
        return payload
