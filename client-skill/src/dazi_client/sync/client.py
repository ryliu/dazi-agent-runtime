"""Polling sync client."""

from __future__ import annotations

from dazi_client.http.api_client import ApiClient
from dazi_client.state.manager import StateManager
from dazi_client.sync.reducer import SyncReducer


class SyncClient:
    def __init__(self, state: StateManager, api: ApiClient, reducer: SyncReducer) -> None:
        self.state = state
        self.api = api
        self.reducer = reducer

    def poll(self) -> dict:
        cursor_path = self.state.paths.sync / "cursor.json"
        pending_acks_path = self.state.paths.sync / "pending-acks.json"
        cursor = self.state.read_json(cursor_path, default={"last_cursor": 0})
        pending = self.state.read_json(
            pending_acks_path,
            default={"event_ids": [], "message_ids": []},
        )
        response = self.api.post(
            "/v1/sync",
            {
                "after_cursor": cursor.get("last_cursor", 0),
                "ack_message_ids": pending.get("message_ids", []),
                "ack_event_ids": pending.get("event_ids", []),
                "outbound_actions": [],
            },
        )
        next_pending: dict[str, list[str]] = {"event_ids": [], "message_ids": []}
        for event in response.get("events", []):
            self.reducer.apply(event)
            if event["event_type"] == "session_message_received":
                next_pending["message_ids"].append(event["payload"]["message_id"])
            else:
                next_pending["event_ids"].append(event["event_id"])
        self.state.write_json(cursor_path, {"last_cursor": response["next_cursor"]})
        self.state.write_json(pending_acks_path, next_pending)
        return response
