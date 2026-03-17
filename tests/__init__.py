"""Test helpers for path bootstrap."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for relative in ["shared-schema/src", "server-api/src", "client-skill/src"]:
    path = str(ROOT / relative)
    if path not in sys.path:
        sys.path.insert(0, path)
