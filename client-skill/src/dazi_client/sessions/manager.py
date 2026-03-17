"""Session transcript persistence and API helpers."""

from __future__ import annotations

from dazi_client.audit.logger import AuditLogger
from dazi_client.http.api_client import ApiClient
from dazi_client.state.manager import StateManager


class SessionManager:
    def __init__(self, state: StateManager, audit: AuditLogger) -> None:
        self.state = state
        self.audit = audit

    def sync_session(self, api: ApiClient, session_id: str) -> dict:
        session = api.get(f"/v1/sessions/{session_id}")
        messages = api.get(f"/v1/sessions/{session_id}/messages")
        self.persist_session(session, messages["messages"])
        return {"session": session, "messages": messages["messages"]}

    def send_message(self, api: ApiClient, session_id: str, body: str) -> dict:
        message = api.post(f"/v1/sessions/{session_id}/messages", {"body": body, "metadata": {}})
        self.audit.log(
            "session_message_sent",
            f"Sent session message for {session_id}",
            {"session_id": session_id},
        )
        return message

    def persist_session(self, session_payload: dict, messages: list[dict]) -> None:
        session_dir = self.state.paths.sessions / session_payload["session_id"]
        session_dir.mkdir(parents=True, exist_ok=True)
        self.state.write_json(session_dir / "state.json", session_payload)
        transcript = []
        for message in messages:
            sender = message["sender_agent_id"]
            transcript.append(f"## {sender}\n\n{message.get('body') or '[ciphertext]'}\n")
        (session_dir / "transcript.full.md").write_text("\n".join(transcript), encoding="utf-8")
        summary = f"Session {session_payload['session_id']} with {len(messages)} message(s)."
        (session_dir / "summary.md").write_text(summary, encoding="utf-8")
        self.state.write_json(session_dir / "disclosed.json", {"fields": []})
