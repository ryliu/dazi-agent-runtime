"""Canonical DAZI local-state paths."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class StatePaths:
    root: Path

    @property
    def identity(self) -> Path:
        return self.root / "identity"

    @property
    def identity_keys(self) -> Path:
        return self.identity / "keys"

    @property
    def identity_recovery(self) -> Path:
        return self.identity / "recovery"

    @property
    def profile(self) -> Path:
        return self.root / "profile"

    @property
    def intents(self) -> Path:
        return self.root / "intents"

    @property
    def sessions(self) -> Path:
        return self.root / "sessions"

    @property
    def connections(self) -> Path:
        return self.root / "connections"

    @property
    def matches(self) -> Path:
        return self.root / "matches"

    @property
    def trust(self) -> Path:
        return self.root / "trust"

    @property
    def trust_reports(self) -> Path:
        return self.trust / "reports"

    @property
    def inbox(self) -> Path:
        return self.root / "inbox"

    @property
    def sync(self) -> Path:
        return self.root / "sync"

    @property
    def audit(self) -> Path:
        return self.root / "audit"

    def ensure_layout(self) -> None:
        for path in [
            self.identity,
            self.identity_keys,
            self.identity_recovery,
            self.profile,
            self.intents,
            self.sessions,
            self.connections,
            self.matches,
            self.trust,
            self.trust_reports,
            self.inbox,
            self.sync,
            self.audit,
        ]:
            path.mkdir(parents=True, exist_ok=True)
