"""Recovery-pack import/export and challenge signing."""

from __future__ import annotations

import base64
import json
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from dazi_client.crypto.keys import decrypt_keystore


def write_recovery_bundle(
    recovery_path: Path, manifest_path: Path, ciphertext: bytes, manifest: dict
) -> None:
    recovery_path.parent.mkdir(parents=True, exist_ok=True)
    recovery_path.write_bytes(ciphertext)
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def load_recovery_bundle(recovery_path: Path, manifest_path: Path, passphrase: str) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return decrypt_keystore(recovery_path, passphrase, manifest)


def sign_challenge(private_key_b64: str, challenge: str) -> str:
    private_key = Ed25519PrivateKey.from_private_bytes(base64.b64decode(private_key_b64))
    return base64.b64encode(private_key.sign(challenge.encode("utf-8"))).decode("utf-8")
