"""File-backed state manager for canonical DAZI local state."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel

from dazi_client.config import config
from dazi_client.state.paths import StatePaths

T = TypeVar("T", bound=BaseModel)


class StateManager:
    def __init__(self, root: Path | None = None) -> None:
        self.paths = StatePaths(root or config.state_root)
        self.paths.ensure_layout()

    def write_model(self, path: Path, model: BaseModel) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(model.model_dump(mode="json"), indent=2), encoding="utf-8")

    def write_json(self, path: Path, payload: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")

    def read_model(self, path: Path, model_cls: type[T]) -> T | None:
        if not path.exists():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        return model_cls(**data)

    def read_json(self, path: Path, default: Any = None) -> Any:
        if not path.exists():
            return default
        return json.loads(path.read_text(encoding="utf-8"))

    def append_jsonl(self, path: Path, payload: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, default=str) + "\n")
