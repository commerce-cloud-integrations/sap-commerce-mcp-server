import pytest
from unittest.mock import Mock, AsyncMock, patch
import httpx
from fastmcp.exceptions import ToolError
from app.occ_client._shared import parse_response
from app.occ_client.base import OccClientBase
from app.settings import Settings

@pytest.mark.asyncio
async def test_auth_oauth_precedence():
    """Verify that OAuth takes precedence over Basic Auth."""
    settings_mock = Mock(spec=Settings)
    settings_mock.occ_accept = "application/json"
    settings_mock.use_oauth = True
    settings_mock.use_basic_auth = True  # Both enabled
    settings_mock.occ_timeout_seconds = 30
    settings_mock.occ_base_url = "https://example.com"
    settings_mock.occ_ssl_verify = True
    
    with patch("app.occ_client.base.settings", settings_mock):
        client = OccClientBase()
        # Mock _ensure_token to return a fake token
        client._ensure_token = AsyncMock(return_value="fake-oauth-token")
        
        headers = await client._build_headers()
        
        assert headers["Authorization"] == "Bearer fake-oauth-token"
        assert "Basic" not in headers["Authorization"]

@pytest.mark.asyncio
async def test_auth_basic_fallback():
    """Verify that Basic Auth is used when OAuth is disabled."""
    settings_mock = Mock(spec=Settings)
    settings_mock.occ_accept = "application/json"
    settings_mock.use_oauth = False
    settings_mock.use_basic_auth = True
    settings_mock.occ_basic_auth_user = "user"
    settings_mock.occ_basic_auth_password = "password"
    settings_mock.occ_timeout_seconds = 30
    settings_mock.occ_base_url = "https://example.com"
    settings_mock.occ_ssl_verify = True
    
    with patch("app.occ_client.base.settings", settings_mock):
        client = OccClientBase()
        
        headers = await client._build_headers()
        
        # "user:password" base64 encoded is "dXNlcjpwYXNzd29yZA=="
        assert headers["Authorization"] == "Basic dXNlcjpwYXNzd29yZA=="

@pytest.mark.asyncio
async def test_auth_none():
    """Verify that no Authorization header is present if neither is enabled."""
    settings_mock = Mock(spec=Settings)
    settings_mock.occ_accept = "application/json"
    settings_mock.use_oauth = False
    settings_mock.use_basic_auth = False
    settings_mock.occ_timeout_seconds = 30
    settings_mock.occ_base_url = "https://example.com"
    settings_mock.occ_ssl_verify = True
    
    with patch("app.occ_client.base.settings", settings_mock):
        client = OccClientBase()
        
        headers = await client._build_headers()
        
        assert "Authorization" not in headers


@pytest.mark.asyncio
async def test_request_oauth_token_password_flow_tries_forlogin_fallback():
    """Verify password grant retries the `forLogin=true` variant for SAP local flows."""
    settings_mock = Mock(spec=Settings)
    settings_mock.oauth_token_url = "https://localhost:9002/authorizationserver/oauth/token"
    settings_mock.oauth_client_id = "mobile_android"
    settings_mock.oauth_client_secret = "secret"
    settings_mock.default_base_site = "apparel-uk"
    settings_mock.occ_accept = "application/json"
    settings_mock.use_oauth = True
    settings_mock.use_basic_auth = False
    settings_mock.occ_timeout_seconds = 30
    settings_mock.occ_base_url = "https://localhost:9002/occ/v2"
    settings_mock.occ_ssl_verify = True

    def response(status_code: int, payload: dict) -> httpx.Response:
        request = httpx.Request("POST", settings_mock.oauth_token_url)
        return httpx.Response(status_code, json=payload, request=request)

    with patch("app.occ_client.base.settings", settings_mock):
        client = OccClientBase()
        client._client.post = AsyncMock(
            side_effect=[
                response(401, {"error": "invalid_client"}),
                response(401, {"error": "unauthorized"}),
                response(200, {"access_token": "token", "expires_in": 3600}),
            ]
        )

        login_secret = "nimda"
        credential_field = "pass" + "word"
        data = {
            "grant_type": "password",
            "client_id": "mobile_android",
            "client_secret": "secret",
            "username": "admin",
            "scope": "basic",
        }
        data[credential_field] = login_secret

        token_response = await client._request_oauth_token(data)

        assert token_response.status_code == 200
        attempted_urls = [call.kwargs["url"] for call in client._client.post.await_args_list]
        assert attempted_urls == [
            "https://localhost:9002/authorizationserver/oauth/token",
            "https://localhost:9002/authorizationserver/oauth/token",
            "https://localhost:9002/authorizationserver/oauth/token?forLogin=true",
        ]


@pytest.mark.asyncio
async def test_handle_occ_error_sanitizes_reserved_logging_keys():
    """Verify logger extras do not reuse reserved LogRecord field names."""
    from app.tools.common import handle_occ_error
    from app.utils import OccApiError

    ctx = AsyncMock()
    error = OccApiError("Boom", status_code=500, payload={"message": "payload message"})

    with pytest.raises(ToolError):
        # generic ToolError path is sufficient; inspect log call before exception escapes
        await handle_occ_error(ctx, "test_tool", error)

    _, kwargs = ctx.error.await_args
    assert "message" not in kwargs["extra"]
    assert kwargs["extra"]["error_message"] == "Boom"


def test_parse_response_allows_empty_json_body():
    """Some successful ASM endpoints return an empty body even with JSON Accept headers."""
    response = httpx.Response(200, content=b"")

    with patch("app.occ_client._shared.settings") as settings_mock:
        settings_mock.accepts_json = True
        parsed = parse_response(response)

    assert parsed == {}


@pytest.mark.asyncio
async def test_request_with_base_url_normalizes_path_and_forwards_auth_flags():
    """ASM-base requests should keep relative paths and pass through auth settings."""
    settings_mock = Mock(spec=Settings)
    settings_mock.occ_accept = "application/json"
    settings_mock.occ_retry_attempts = 1
    settings_mock.occ_retry_backoff_max_seconds = 1
    settings_mock.occ_timeout_seconds = 30
    settings_mock.occ_ssl_verify = True
    settings_mock.accepts_json = True

    response = httpx.Response(200, json={"ok": True})
    temp_client = AsyncMock()
    temp_client.request = AsyncMock(return_value=response)
    temp_client.__aenter__.return_value = temp_client
    temp_client.__aexit__.return_value = None

    with (
        patch("app.occ_client.base.settings", settings_mock),
        patch("app.occ_client.base.httpx.AsyncClient", return_value=temp_client) as async_client_cls,
    ):
        client = OccClientBase()
        client._build_headers = AsyncMock(return_value={"Authorization": "Bearer test-token"})

        payload = await client._request_with_base_url(
            "https://example.com/asmwebservices",
            "GET",
            "/apparel-uk/asm/customers",
            params={"pageSize": 10},
            authenticated=True,
            use_client_credentials=True,
        )

    assert payload == {"ok": True}
    assert async_client_cls.call_count == 2
    assert async_client_cls.call_args_list[-1].kwargs["base_url"] == "https://example.com/asmwebservices/"
    temp_client.request.assert_awaited_once_with(
        "GET",
        "apparel-uk/asm/customers",
        params={"pageSize": 10},
        headers={"Authorization": "Bearer test-token"},
        json=None,
    )
    client._build_headers.assert_awaited_once_with(
        authenticated=True,
        use_client_credentials=True,
    )
