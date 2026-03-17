"""Local Ed25519/X25519 identity generation and encrypted keystore support."""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from dazi_shared.local_state import LocalIdentity


def _derive_fernet(passphrase: str, salt: bytes) -> Fernet:
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=390000)
    return Fernet(base64.urlsafe_b64encode(kdf.derive(passphrase.encode("utf-8"))))


def _raw_public_key_b64(public_key: Ed25519PublicKey | X25519PublicKey) -> str:
    return base64.b64encode(
        public_key.public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
    ).decode("utf-8")


def _raw_private_key_b64(private_key: Ed25519PrivateKey | X25519PrivateKey) -> str:
    return base64.b64encode(
        private_key.private_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PrivateFormat.Raw,
            encryption_algorithm=serialization.NoEncryption(),
        )
    ).decode("utf-8")


@dataclass
class GeneratedIdentity:
    identity: LocalIdentity
    keystore_ciphertext: bytes
    recovery_ciphertext: bytes
    manifest: dict[str, str]


def generate_identity(passphrase: str, device_label: str | None = None) -> GeneratedIdentity:
    signing_key = Ed25519PrivateKey.generate()
    encryption_key = X25519PrivateKey.generate()
    recovery_key = Ed25519PrivateKey.generate()
    salt = b"dazi-salt-identity"
    fernet = _derive_fernet(passphrase, salt)
    keystore_payload = {
        "signing_private_key": _raw_private_key_b64(signing_key),
        "encryption_private_key": _raw_private_key_b64(encryption_key),
        "recovery_private_key": _raw_private_key_b64(recovery_key),
    }
    ciphertext = fernet.encrypt(json.dumps(keystore_payload).encode("utf-8"))
    recovery_ciphertext = fernet.encrypt(
        json.dumps(
            {
                "signing_private_key": keystore_payload["signing_private_key"],
                "encryption_private_key": keystore_payload["encryption_private_key"],
                "recovery_private_key": keystore_payload["recovery_private_key"],
            }
        ).encode("utf-8")
    )
    now = datetime.now(UTC)
    identity = LocalIdentity(
        public_signing_key=_raw_public_key_b64(signing_key.public_key()),
        public_encryption_key=_raw_public_key_b64(encryption_key.public_key()),
        recovery_public_key=_raw_public_key_b64(recovery_key.public_key()),
        device_label=device_label,
        created_at=now,
        updated_at=now,
    )
    return GeneratedIdentity(
        identity=identity,
        keystore_ciphertext=ciphertext,
        recovery_ciphertext=recovery_ciphertext,
        manifest={"kdf": "pbkdf2-sha256", "salt": base64.b64encode(salt).decode("utf-8")},
    )


def decrypt_keystore(path: Path, passphrase: str, manifest: dict[str, str]) -> dict[str, str]:
    fernet = _derive_fernet(passphrase, base64.b64decode(manifest["salt"]))
    return json.loads(fernet.decrypt(path.read_bytes()).decode("utf-8"))
