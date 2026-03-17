"""Client-side DAZI configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ClientConfig:
    api_base_url: str = os.getenv("DAZI_API_BASE_URL", "http://localhost:8000")
    state_root: Path = Path(os.getenv("DAZI_STATE_ROOT", Path.cwd() / ".agent-memory" / "dazi"))


config = ClientConfig()
