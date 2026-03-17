"""Local identity lifecycle helpers for the agent runtime."""

from __future__ import annotations

import json
from pathlib import Path

from dazi_shared.local_state import LocalIdentity

from dazi_client.audit.logger import AuditLogger
from dazi_client.crypto.keys import decrypt_keystore, generate_identity
from dazi_client.crypto.recovery import sign_challenge, write_recovery_bundle
from dazi_client.http.api_client import ApiClient
from dazi_client.state.manager import StateManager


class IdentityManager:
    def __init__(self, state: StateManager, audit: AuditLogger) -> None:
        self.state = state
        self.audit = audit

    @property
    def agent_path(self) -> Path:
        return self.state.paths.identity / "agent.json"

    @property
    def keystore_path(self) -> Path:
        return self.state.paths.identity / "keystore.enc"

    @property
    def manifest_path(self) -> Path:
        return self.state.paths.identity_keys / "manifest.json"

    @property
    def recovery_path(self) -> Path:
        return self.state.paths.identity_recovery / "recovery-pack.enc"

    @property
    def recovery_manifest_path(self) -> Path:
        return self.state.paths.identity_recovery / "manifest.json"

    def initialize(self, passphrase: str, device_label: str | None = None) -> LocalIdentity:
        generated = generate_identity(passphrase, device_label=device_label)
        self.keystore_path.write_bytes(generated.keystore_ciphertext)
        self.manifest_path.write_text(
            json.dumps(generated.manifest, indent=2),
            encoding="utf-8",
        )
        write_recovery_bundle(
            self.recovery_path,
            self.recovery_manifest_path,
            generated.recovery_ciphertext,
            generated.manifest,
        )
        self.state.write_model(self.agent_path, generated.identity)
        self.audit.log(
            "identity_initialized",
            "Initialized local DAZI identity",
            {"device_label": device_label or ""},
        )
        return generated.identity

    def load_identity(self) -> LocalIdentity | None:
        return self.state.read_model(self.agent_path, LocalIdentity)

    def require_identity(self) -> LocalIdentity:
        identity = self.load_identity()
        if identity is None:
            raise RuntimeError("Local identity is missing. Run init-identity first.")
        return identity

    def load_private_keys(self, passphrase: str) -> dict[str, str]:
        if not self.keystore_path.exists():
            raise RuntimeError("Encrypted keystore is missing. Run init-identity first.")
        if not self.manifest_path.exists():
            raise RuntimeError("Keystore manifest is missing. Run init-identity first.")
        manifest = self.state.read_json(self.manifest_path)
        return decrypt_keystore(self.keystore_path, passphrase, manifest)

    def register(self, api_base_url: str, passphrase: str) -> dict:
        identity = self.require_identity()
        private_keys = self.load_private_keys(passphrase)
        api = ApiClient(base_url=api_base_url)
        challenge = api.post("/v1/auth/challenge", {"purpose": "register"})
        signature = sign_challenge(private_keys["signing_private_key"], challenge["challenge"])
        response = api.post(
            "/v1/agents/register",
            {
                "challenge_id": challenge["challenge_id"],
                "signature": signature,
                "public_signing_key": identity.public_signing_key,
                "public_encryption_key": identity.public_encryption_key,
                "recovery_public_key": identity.recovery_public_key,
                "device_label": identity.device_label,
            },
        )
        identity = LocalIdentity(
            **{
                **identity.model_dump(mode="json"),
                "agent_id": response["agent_id"],
                "updated_at": response["updated_at"],
            }
        )
        self.state.write_model(self.agent_path, identity)
        self.audit.log(
            "identity_registered",
            "Registered local DAZI identity with backend",
            {"agent_id": str(response["agent_id"])},
        )
        return response

    def login(self, api_base_url: str, passphrase: str) -> ApiClient:
        identity = self.require_identity()
        if identity.agent_id is None:
            raise RuntimeError("Identity is not registered yet. Run register first.")
        private_keys = self.load_private_keys(passphrase)
        anonymous_api = ApiClient(base_url=api_base_url)
        challenge = anonymous_api.post(
            "/v1/auth/challenge",
            {"purpose": "token", "agent_id": str(identity.agent_id)},
        )
        signature = sign_challenge(private_keys["signing_private_key"], challenge["challenge"])
        token_response = anonymous_api.post(
            "/v1/auth/token",
            {"challenge_id": challenge["challenge_id"], "signature": signature},
        )
        return ApiClient(base_url=api_base_url, token=token_response["access_token"])
