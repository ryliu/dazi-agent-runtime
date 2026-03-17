"""Local-state bootstrap and future migration hook."""

from __future__ import annotations

from pathlib import Path

from dazi_client.state.manager import StateManager


class LocalStateMigrator:
    def __init__(self, root: Path | None = None) -> None:
        self.state = StateManager(root)

    def ensure_initialized(self) -> StateManager:
        self.state.paths.ensure_layout()
        return self.state
