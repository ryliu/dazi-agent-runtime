"""Small encrypted local vault helpers for sensitive JSON artifacts."""

from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


def _derive_fernet(passphrase: str, salt: bytes) -> Fernet:
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=390000)
    key = base64.urlsafe_b64encode(kdf.derive(passphrase.encode("utf-8")))
    return Fernet(key)


class EncryptedJsonVault:
    def __init__(self, salt: bytes) -> None:
        self.salt = salt

    def write(self, path: Path, passphrase: str, payload: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        fernet = _derive_fernet(passphrase, self.salt)
        path.write_bytes(fernet.encrypt(json.dumps(payload, indent=2).encode("utf-8")))

    def read(self, path: Path, passphrase: str, default: Any = None) -> Any:
        if not path.exists():
            return default
        fernet = _derive_fernet(passphrase, self.salt)
        return json.loads(fernet.decrypt(path.read_bytes()).decode("utf-8"))


approved_contacts_vault = EncryptedJsonVault(b"dazi-approved-contacts-v1")
