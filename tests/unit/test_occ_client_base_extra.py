from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, Mock, patch

import httpx
import pytest

from app.occ_client.base import OccClientBase
from app.settings import Settings
from app.utils import OccApiError


def _settings_mock() -> Mock:
    settings_mock = Mock(spec=Settings)
    settings_mock.occ_accept = "application/json"
    settings_mock.accepts_json = True
    settings_mock.occ_retry_attempts = 1
    settings_mock.occ_retry_backoff_max_seconds = 1
    settings_mock.occ_timeout_seconds = 30
    settings_mock.occ_ssl_verify = True
    settings_mock.occ_base_url = "https://example.com/occ/v2"
    settings_mock.oauth_token_url = "https://example.com/oauth/token"
    settings_mock.oauth_client_id = "client-id"
    settings_mock.oauth_client_secret = "client-secret"
    settings_mock.oauth_username = "user"
    settings_mock.oauth_password = "pass"
    settings_mock.oauth_scope = None
    settings_mock.default_base_site = "apparel-uk"
    settings_mock.use_oauth = False
    settings_mock.use_basic_auth = False
    settings_mock.occ_basic_auth_user = "user"
    settings_mock.occ_basic_auth_password = "password"
    return settings_mock


@pytest.mark.asyncio
async def test_http_helpers_delegate_to_request() -> None:
    client = OccClientBase()

    with patch.object(client, "_request", new_callable=AsyncMock) as request:
        request.side_effect = [
            {"ok": 1},
            {"status_code": 204},
            {"created": True},
            {"updated": True},
            {"patched": True},
            {"deleted": True},
        ]

        assert await client.get_json("/a", params={}) == {"ok": 1}
        assert await client.head_metadata("/a", params={}) == {"status_code": 204}
        assert await client.post_json("/a", params={}, json_data={}) == {"created": True}
        assert await client.put_json("/a", params={}, json_data={}) == {"updated": True}
        assert await client.patch_json("/a", params={}, json_data={}) == {"patched": True}
        assert await client.delete("/a", params={}) == {"deleted": True}

    assert request.await_count == 6


@pytest.mark.asyncio
async def test_private_helpers_delegate_to_public_helpers() -> None:
    client = OccClientBase()

    with (
        patch.object(client, "get_json", new_callable=AsyncMock, return_value={"x": 1}) as get_json,
        patch.object(client, "head_metadata", new_callable=AsyncMock, return_value={"status_code": 200}) as head,
    ):
        assert await client._get("/x", params={"a": 1}) == {"x": 1}
        assert await client._head("/x", params={"a": 1}) == {"status_code": 200}

    get_json.assert_awaited_once_with("/x", params={"a": 1})
    head.assert_awaited_once_with("/x", params={"a": 1})


@pytest.mark.asyncio
async def test_aclose_closes_underlying_client() -> None:
    client = OccClientBase()
    client._client.aclose = AsyncMock()

    await client.aclose()

    client._client.aclose.assert_awaited_once()


@pytest.mark.asyncio
async def test_request_returns_parsed_payload() -> None:
    settings_mock = _settings_mock()
    response = httpx.Response(200, json={"ok": True})

    with patch("app.occ_client.base.settings", settings_mock):
        client = OccClientBase()
        client._build_headers = AsyncMock(return_value={"Authorization": "Bearer token"})
        client._client.request = AsyncMock(return_value=response)

        payload = await client._request("GET", "/basesites", params={"fields": "DEFAULT"})

    assert payload == {"ok": True}
    client._client.request.assert_awaited_once()


@pytest.mark.asyncio
async def test_request_returns_metadata_when_parse_disabled() -> None:
    settings_mock = _settings_mock()
    response = httpx.Response(204, headers={"X-Test": "yes"})

    with patch("app.occ_client.base.settings", settings_mock):
        client = OccClientBase()
        client._build_headers = AsyncMock(return_value={})
        client._client.request = AsyncMock(return_value=response)

        payload = await client._request("HEAD", "/basesites", params={}, parse_response=False)

    assert payload["status_code"] == 204
    assert payload["headers"]["x-test"] == "yes"


@pytest.mark.asyncio
async def test_request_raises_occ_error_on_transport_failure() -> None:
    settings_mock = _settings_mock()

    with patch("app.occ_client.base.settings", settings_mock):
        client = OccClientBase()
        client._build_headers = AsyncMock(return_value={})
        client._client.request = AsyncMock(side_effect=httpx.ConnectError("boom"))

        with pytest.raises(OccApiError, match="Transport error"):
            await client._request("GET", "/basesites", params={})


@pytest.mark.asyncio
async def test_request_with_base_url_returns_payload_and_merges_cookies() -> None:
    settings_mock = _settings_mock()
    response = httpx.Response(200, json={"ok": True})
    temp_client = AsyncMock()
    temp_client.request = AsyncMock(return_value=response)
    temp_client.cookies = httpx.Cookies()
    temp_client.cookies.set("session", "abc")
    temp_client.__aenter__.return_value = temp_client
    temp_client.__aexit__.return_value = None

    with (
        patch("app.occ_client.base.settings", settings_mock),
        patch("app.occ_client.base.httpx.AsyncClient", return_value=temp_client),
    ):
        client = OccClientBase()
        client._build_headers = AsyncMock(return_value={})

        payload = await client._request_with_base_url(
            "https://example.com/asm",
            "POST",
            "/customers/search",
            params={},
            json_data={"query": "john"},
        )

    assert payload == {"ok": True}
    assert client._client.cookies.get("session") == "abc"


@pytest.mark.asyncio
async def test_request_with_base_url_returns_metadata_when_parse_disabled() -> None:
    settings_mock = _settings_mock()
    response = httpx.Response(204, headers={"X-Test": "ok"})
    temp_client = AsyncMock()
    temp_client.request = AsyncMock(return_value=response)
    temp_client.cookies = httpx.Cookies()
    temp_client.__aenter__.return_value = temp_client
    temp_client.__aexit__.return_value = None

    with (
        patch("app.occ_client.base.settings", settings_mock),
        patch("app.occ_client.base.httpx.AsyncClient", return_value=temp_client),
    ):
        client = OccClientBase()
        client._build_headers = AsyncMock(return_value={})

        payload = await client._request_with_base_url(
            "https://example.com/asm",
            "HEAD",
            "/customers/search",
            params={},
            parse_response=False,
        )

    assert payload["status_code"] == 204


@pytest.mark.asyncio
async def test_request_with_base_url_raises_occ_error_on_transport_failure() -> None:
    settings_mock = _settings_mock()
    temp_client = AsyncMock()
    temp_client.request = AsyncMock(side_effect=httpx.ConnectError("boom"))
    temp_client.cookies = httpx.Cookies()
    temp_client.__aenter__.return_value = temp_client
    temp_client.__aexit__.return_value = None

    with (
        patch("app.occ_client.base.settings", settings_mock),
        patch("app.occ_client.base.httpx.AsyncClient", return_value=temp_client),
    ):
        client = OccClientBase()
        client._build_headers = AsyncMock(return_value={})

        with pytest.raises(OccApiError, match="Transport error"):
            await client._request_with_base_url(
                "https://example.com/asm",
                "GET",
                "/customers/search",
                params={},
            )


def test_merge_cookies_ignores_non_cookie_input() -> None:
    client = OccClientBase()
    original = dict(client._client.cookies.items())

    client._merge_cookies({"not": "cookies"})

    assert dict(client._client.cookies.items()) == original


@pytest.mark.asyncio
async def test_build_headers_returns_accept_only_when_not_authenticated() -> None:
    settings_mock = _settings_mock()
    with patch("app.occ_client.base.settings", settings_mock):
        client = OccClientBase()

        headers = await client._build_headers(authenticated=False)

    assert headers == {"Accept": "application/json"}


@pytest.mark.asyncio
async def test_build_headers_uses_basic_auth_when_configured() -> None:
    settings_mock = _settings_mock()
    settings_mock.use_basic_auth = True

    with patch("app.occ_client.base.settings", settings_mock):
        client = OccClientBase()
        headers = await client._build_headers()

    assert headers["Authorization"].startswith("Basic ")


@pytest.mark.asyncio
async def test_ensure_token_uses_cached_token_for_password_grant() -> None:
    settings_mock = _settings_mock()
    settings_mock.use_oauth = True

    with patch("app.occ_client.base.settings", settings_mock):
        client = OccClientBase()
        client._cached_token = ("cached", datetime.now(UTC) + timedelta(minutes=10))
        client._request_oauth_token = AsyncMock()

        token = await client._ensure_token()

    assert token == "cached"
    client._request_oauth_token.assert_not_called()


@pytest.mark.asyncio
async def test_ensure_token_fetches_and_caches_new_token() -> None:
    settings_mock = _settings_mock()
    settings_mock.use_oauth = True
    response = httpx.Response(200, json={"access_token": "fresh", "expires_in": 3600})

    with patch("app.occ_client.base.settings", settings_mock):
        client = OccClientBase()
        client._request_oauth_token = AsyncMock(return_value=response)

        token = await client._ensure_token()

    assert token == "fresh"
    assert client._cached_token is not None


@pytest.mark.asyncio
async def test_ensure_token_raises_when_access_token_missing() -> None:
    settings_mock = _settings_mock()
    settings_mock.use_oauth = True
    response = httpx.Response(200, json={"expires_in": 10})

    with patch("app.occ_client.base.settings", settings_mock):
        client = OccClientBase()
        client._request_oauth_token = AsyncMock(return_value=response)

        with pytest.raises(OccApiError, match="missing access_token"):
            await client._ensure_token()


def test_build_token_request_data_prefers_password_grant() -> None:
    settings_mock = _settings_mock()

    with patch("app.occ_client.base.settings", settings_mock):
        client = OccClientBase()
        data = client._build_token_request_data(use_client_credentials=False)

    assert data["grant_type"] == "password"
    assert data["scope"] == "basic"


def test_build_token_request_data_uses_client_credentials_when_requested() -> None:
    settings_mock = _settings_mock()

    with patch("app.occ_client.base.settings", settings_mock):
        client = OccClientBase()
        data = client._build_token_request_data(use_client_credentials=True)

    assert data["grant_type"] == "client_credentials"
    assert data["scope"] == "extended"


def test_resolve_oauth_scope_prefers_explicit_setting() -> None:
    settings_mock = _settings_mock()
    settings_mock.oauth_scope = "custom"

    with patch("app.occ_client.base.settings", settings_mock):
        client = OccClientBase()
        assert client._resolve_oauth_scope("password") == "custom"


@pytest.mark.asyncio
async def test_request_oauth_token_returns_first_successful_response() -> None:
    settings_mock = _settings_mock()
    success = httpx.Response(200, json={"access_token": "ok"})

    with patch("app.occ_client.base.settings", settings_mock):
        client = OccClientBase()
        client._client.post = AsyncMock(
            side_effect=[
                httpx.Response(401, json={"error": "bad"}, request=httpx.Request("POST", settings_mock.oauth_token_url)),
                success,
            ]
        )

        response = await client._request_oauth_token({"grant_type": "client_credentials"})

    assert response is success


@pytest.mark.asyncio
async def test_request_oauth_token_raises_when_all_variants_fail() -> None:
    settings_mock = _settings_mock()
    failure = httpx.Response(401, json={"error": "bad"}, request=httpx.Request("POST", settings_mock.oauth_token_url))

    with patch("app.occ_client.base.settings", settings_mock):
        client = OccClientBase()
        client._client.post = AsyncMock(return_value=failure)

        with pytest.raises(OccApiError, match="Failed to obtain OAuth token"):
            await client._request_oauth_token({"grant_type": "client_credentials"})


def test_build_oauth_request_variants_adds_login_variants_for_password_grant() -> None:
    settings_mock = _settings_mock()

    with patch("app.occ_client.base.settings", settings_mock):
        client = OccClientBase()
        variants = client._build_oauth_request_variants({"grant_type": "password", "client_id": "x", "client_secret": "y"})

    assert len(variants) == 4
    assert any("forLogin=true" in variant["url"] for variant in variants)


def test_token_request_variant_adds_basic_auth_when_requested() -> None:
    settings_mock = _settings_mock()

    with patch("app.occ_client.base.settings", settings_mock):
        client = OccClientBase()
        variant = client._token_request_variant("https://example.com", {"grant_type": "x"}, use_basic_client_auth=True)

    assert variant["auth"] == ("client-id", "client-secret")


def test_strip_client_credentials_removes_sensitive_keys() -> None:
    client = OccClientBase()
    stripped = client._strip_client_credentials({"client_id": "x", "client_secret": "y", "grant_type": "password"})
    assert stripped == {"grant_type": "password"}


def test_token_expired_uses_grace_window() -> None:
    client = OccClientBase()
    assert client._token_expired(("x", datetime.now(UTC) + timedelta(seconds=30))) is True
    assert client._token_expired(("x", datetime.now(UTC) + timedelta(hours=1))) is False


def test_ensure_client_recreates_closed_client() -> None:
    client = OccClientBase()
    original = Mock(is_closed=True)
    client._client = original

    replacement = Mock()
    with patch.object(client, "_create_async_client", return_value=replacement):
        client._ensure_client()

    assert client._client is replacement
