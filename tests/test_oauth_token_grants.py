"""Unit tests for OAuth token grant request construction."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import pytest

from app.occ_client.base import OccClientBase
from app.settings import settings
from app.utils import OccApiError


class _FakeResponse:
    def __init__(self, *, status_code: int = 200, payload: dict[str, Any] | None = None) -> None:
        self.status_code = status_code
        self._payload = payload or {"access_token": "test-token", "expires_in": 3600}
        self.headers = {"content-type": "application/json"}
        self.text = json.dumps(self._payload)

    def json(self) -> dict[str, Any]:
        return self._payload


class _FakeTokenClient:
    def __init__(self, response: _FakeResponse | None = None) -> None:
        self.response = response or _FakeResponse()
        self.calls: list[dict[str, Any]] = []
        self.is_closed = False

    async def post(self, url: str, *, data: dict[str, str], auth: tuple[str, str]) -> _FakeResponse:
        self.calls.append({"url": url, "data": dict(data), "auth": auth})
        return self.response

    async def aclose(self) -> None:
        self.is_closed = True


def _set_common_oauth(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "oauth_token_url", "https://example.test/oauth/token")
    monkeypatch.setattr(settings, "oauth_client_id", "asm_client")
    monkeypatch.setattr(settings, "oauth_client_secret", "secret")
    monkeypatch.setattr(settings, "oauth_scope", None)


@pytest.mark.asyncio
async def test_oauth_auto_uses_password_grant_when_agent_credentials_present(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _set_common_oauth(monkeypatch)
    monkeypatch.setattr(settings, "oauth_grant_type", "auto")
    monkeypatch.setattr(settings, "oauth_username", "asagentmanager-all")
    monkeypatch.setattr(settings, "oauth_password", "123")

    client = OccClientBase()
    await client.aclose()
    fake = _FakeTokenClient()
    client._client = fake  # type: ignore[assignment]

    token = await client._ensure_token()

    assert token == "test-token"
    assert fake.calls
    assert fake.calls[0]["data"]["grant_type"] == "password"
    assert fake.calls[0]["data"]["username"] == "asagentmanager-all"
    assert fake.calls[0]["data"]["password"] == "123"


@pytest.mark.asyncio
async def test_oauth_auto_falls_back_to_client_credentials_without_agent_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _set_common_oauth(monkeypatch)
    monkeypatch.setattr(settings, "oauth_grant_type", "auto")
    monkeypatch.setattr(settings, "oauth_username", None)
    monkeypatch.setattr(settings, "oauth_password", None)

    client = OccClientBase()
    await client.aclose()
    fake = _FakeTokenClient()
    client._client = fake  # type: ignore[assignment]

    token = await client._ensure_token()

    assert token == "test-token"
    assert fake.calls
    assert fake.calls[0]["data"] == {"grant_type": "client_credentials"}


def test_oauth_password_grant_requires_username_and_password(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _set_common_oauth(monkeypatch)
    monkeypatch.setattr(settings, "oauth_grant_type", "password")
    monkeypatch.setattr(settings, "oauth_username", None)
    monkeypatch.setattr(settings, "oauth_password", None)

    client = OccClientBase()

    with pytest.raises(
        OccApiError, match="OAuth password grant requires OAUTH_USERNAME and OAUTH_PASSWORD."
    ):
        client._build_oauth_token_request_data()
    asyncio.run(client.aclose())
