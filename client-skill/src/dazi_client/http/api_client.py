"""Thin HTTP client around the DAZI API."""

from __future__ import annotations

from typing import Any

import httpx

from dazi_client.config import config


class ApiClient:
    def __init__(self, base_url: str | None = None, token: str | None = None) -> None:
        self.base_url = base_url or config.api_base_url
        self.token = token

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        response = httpx.get(
            f"{self.base_url}{path}", headers=self._headers(), params=params, timeout=30.0
        )
        response.raise_for_status()
        return response.json()

    def post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        response = httpx.post(
            f"{self.base_url}{path}", headers=self._headers(), json=payload, timeout=30.0
        )
        response.raise_for_status()
        return response.json()

    def put(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        response = httpx.put(
            f"{self.base_url}{path}", headers=self._headers(), json=payload, timeout=30.0
        )
        response.raise_for_status()
        return response.json()
