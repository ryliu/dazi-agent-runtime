import tempfile
import unittest
from pathlib import Path

from dazi_client.audit.logger import AuditLogger
from dazi_client.cli import build_parser
from dazi_client.connections.manager import ConnectionManager
from dazi_client.identity.manager import IdentityManager
from dazi_client.inbox.manager import InboxManager
from dazi_client.state.manager import StateManager
from dazi_shared.enums import DecisionEntryState, DecisionEntryType


class SkillRuntimeTests(unittest.TestCase):
    def test_identity_manager_initializes_local_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            state = StateManager(Path(tmpdir))
            audit = AuditLogger(state)
            manager = IdentityManager(state, audit)

            identity = manager.initialize("demo-passphrase", device_label="alice")

            self.assertIsNone(identity.agent_id)
            self.assertTrue((state.paths.identity / "agent.json").exists())
            self.assertTrue((state.paths.identity / "keystore.enc").exists())
            self.assertTrue((state.paths.identity_keys / "manifest.json").exists())
            self.assertTrue((state.paths.identity_recovery / "recovery-pack.enc").exists())
            self.assertTrue((state.paths.identity_recovery / "manifest.json").exists())

    def test_inbox_resolution_stays_append_only_but_lists_latest_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            state = StateManager(Path(tmpdir))
            inbox = InboxManager(state)

            entry = inbox.add_entry(
                entry_type=DecisionEntryType.APPROVAL_REQUIRED,
                summary="Need approval",
                related_entity_type="policy",
                actionable=True,
            )
            resolved = inbox.resolve_entry(
                entry.entry_id,
                DecisionEntryState.RESOLVED,
                summary="Approved by human",
            )

            lines = (state.paths.inbox / "decisions.jsonl").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 2)
            latest = inbox.get_entry(entry.entry_id)
            self.assertIsNotNone(latest)
            self.assertEqual(latest.state, DecisionEntryState.RESOLVED)
            self.assertEqual(resolved.summary, "Approved by human")

    def test_connection_manager_encrypts_approved_contacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            state = StateManager(Path(tmpdir))
            audit = AuditLogger(state)
            manager = ConnectionManager(state, audit)

            manager.store_approved_contact(
                passphrase="demo-passphrase",
                connection_id="connection-1",
                contact_payload="alice@example.com",
                mode="approved_contact_exchange",
                peer_agent_id="peer-1",
                label="primary_email",
            )

            encrypted_path = state.paths.connections / "approved-contacts.enc"
            self.assertTrue(encrypted_path.exists())
            encrypted_text = encrypted_path.read_text(encoding="utf-8", errors="ignore")
            self.assertNotIn("alice@example.com", encrypted_text)
            decrypted = manager.load_approved_contacts("demo-passphrase")
            self.assertEqual(decrypted["contacts"][0]["contact_payload"], "alice@example.com")

    def test_cli_parser_exposes_skill_commands(self) -> None:
        parser = build_parser()
        args = parser.parse_args(
            [
                "policy-check",
                "--state-root",
                "./runtime/alice/.agent-memory/dazi",
                "--field-name",
                "email",
                "--field-class",
                "direct_identifier",
                "--audience",
                "peer_agent",
                "--stage",
                "S3_negotiation",
                "--purpose",
                "negotiate",
                "--value",
                "alice@example.com",
            ]
        )
        self.assertEqual(args.command, "policy-check")
        self.assertEqual(args.field_class, "direct_identifier")

        list_args = parser.parse_args(
            [
                "list-intents",
                "--state-root",
                "./runtime/alice/.agent-memory/dazi",
                "--api-base-url",
                "http://127.0.0.1:8000",
                "--passphrase",
                "demo-passphrase",
            ]
        )
        self.assertEqual(list_args.command, "list-intents")

        pause_args = parser.parse_args(
            [
                "pause-intent",
                "--state-root",
                "./runtime/alice/.agent-memory/dazi",
                "--api-base-url",
                "http://127.0.0.1:8000",
                "--passphrase",
                "demo-passphrase",
                "--intent-id",
                "intent-123",
            ]
        )
        self.assertEqual(pause_args.command, "pause-intent")
        self.assertEqual(pause_args.intent_id, "intent-123")


if __name__ == "__main__":
    unittest.main()
