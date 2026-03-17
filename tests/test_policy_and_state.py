import tempfile
import unittest
from pathlib import Path

from dazi_client.policy.engine import PolicyEngine
from dazi_client.state.manager import StateManager
from dazi_shared.agents import PrivateProfile
from dazi_shared.enums import Audience, DisclosurePurpose, DisclosureStage, FieldClass, PolicyAction
from dazi_shared.policy import DisclosurePolicy, PolicyDecisionInput


class PolicyAndStateTests(unittest.TestCase):
    def test_state_manager_creates_canonical_layout(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = StateManager(Path(tmpdir))
            self.assertTrue((manager.paths.identity / "recovery").exists())
            self.assertTrue(manager.paths.audit.exists())
            self.assertTrue(manager.paths.matches.exists())
            profile = PrivateProfile(display_name="Test Agent")
            manager.write_model(manager.paths.profile / "private.json", profile)
            loaded = manager.read_model(manager.paths.profile / "private.json", PrivateProfile)
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded.display_name, "Test Agent")

    def test_policy_engine_denies_direct_identifier_to_cloud(self) -> None:
        engine = PolicyEngine()
        decision = engine.evaluate(
            DisclosurePolicy(),
            PolicyDecisionInput(
                field_name="email",
                field_class=FieldClass.DIRECT_IDENTIFIER,
                audience=Audience.CLOUD,
                stage=DisclosureStage.PUBLISHED,
                purpose=DisclosurePurpose.MATCH,
                value="user@example.com",
            ),
        )
        self.assertEqual(decision.action, PolicyAction.DENY)
        self.assertTrue(decision.decision_inbox_entry_required)


if __name__ == "__main__":
    unittest.main()
