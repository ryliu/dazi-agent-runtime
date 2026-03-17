"""Private-profile, public-card, and policy persistence."""

from __future__ import annotations

from dazi_shared.agents import PrivateProfile, PublicAgentCard
from dazi_shared.policy import DisclosurePolicy

from dazi_client.state.manager import StateManager


class ProfileManager:
    def __init__(self, state: StateManager) -> None:
        self.state = state

    def save_private_profile(self, profile: PrivateProfile) -> None:
        self.state.write_model(self.state.paths.profile / "private.json", profile)

    def load_private_profile(self) -> PrivateProfile | None:
        return self.state.read_model(self.state.paths.profile / "private.json", PrivateProfile)

    def save_public_card(self, card: PublicAgentCard) -> None:
        self.state.write_model(self.state.paths.profile / "public-card.json", card)

    def load_public_card(self) -> PublicAgentCard | None:
        return self.state.read_model(self.state.paths.profile / "public-card.json", PublicAgentCard)

    def save_policy(self, policy: DisclosurePolicy) -> None:
        self.state.write_model(self.state.paths.profile / "disclosure-policy.json", policy)

    def load_policy(self) -> DisclosurePolicy | None:
        return self.state.read_model(
            self.state.paths.profile / "disclosure-policy.json", DisclosurePolicy
        )
