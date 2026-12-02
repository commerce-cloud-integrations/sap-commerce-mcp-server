from __future__ import annotations

import json
from unittest.mock import Mock, patch

import pytest
from pydantic import ValidationError
from starlette.testclient import TestClient

from app.server import create_http_app, main, ping_route, run_http
from app.settings import DEFAULT_SAP_BASE_URL, Settings


@pytest.mark.asyncio
async def test_ping_route_returns_pong() -> None:
    response = await ping_route(Mock())
    assert response.status_code == 200
    assert response.body == b"pong"


def test_create_http_app_exposes_health_ping_sse_and_streamable_http() -> None:
    app = create_http_app()
    paths = {getattr(route, "path", None) for route in app.routes}
    assert {"/mcp", "/sse", "/messages", "/health", "/ping"}.issubset(paths)

    with TestClient(app) as client:
        ping = client.get("/ping")
        assert ping.status_code == 200
        assert ping.text == "pong"

        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        init = client.post(
            "/mcp",
            headers={
                "Accept": "application/json, text/event-stream",
                "Content-Type": "application/json",
            },
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {},
                    "clientInfo": {"name": "glama-test", "version": "1.0.0"},
                },
            },
        )
        assert init.status_code == 200
        session_id = init.headers.get("mcp-session-id")
        assert session_id

        notif = client.post(
            "/mcp",
            headers={
                "Accept": "application/json, text/event-stream",
                "Content-Type": "application/json",
                "mcp-session-id": session_id,
            },
            json={"jsonrpc": "2.0", "method": "notifications/initialized"},
        )
        assert notif.status_code == 202

        tools_resp = client.post(
            "/mcp",
            headers={
                "Accept": "application/json, text/event-stream",
                "Content-Type": "application/json",
                "mcp-session-id": session_id,
            },
            json={"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        )
        assert tools_resp.status_code == 200
        data_lines = [
            line.removeprefix("data: ")
            for line in tools_resp.text.splitlines()
            if line.startswith("data: ")
        ]
        assert data_lines
        payload = json.loads(data_lines[0])
        tool_names = {tool["name"] for tool in payload["result"]["tools"]}
        assert "search_products" in tool_names
        assert "basesites.list" in tool_names


def test_run_http_invokes_uvicorn_with_combined_app() -> None:
    fake_app = Mock()
    with (
        patch("app.server.create_http_app", return_value=fake_app) as factory,
        patch("app.server.uvicorn.run") as uvicorn_run,
    ):
        run_http(host="localhost", port=9000)

    factory.assert_called_once_with()
    uvicorn_run.assert_called_once_with(fake_app, host="localhost", port=9000)


def test_main_dispatches_transports(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MCP_TRANSPORT", raising=False)
    monkeypatch.delenv("MCP_HOST", raising=False)
    monkeypatch.delenv("PORT", raising=False)

    with patch("app.server.run_stdio") as run_stdio_mock:
        main([])
    run_stdio_mock.assert_called_once_with()

    with patch("app.server.run_http") as run_http_mock:
        main(["--transport", "http", "--host", "localhost", "--port", "9090"])
    run_http_mock.assert_called_once_with(host="localhost", port=9090)

    with patch("app.server.mcp.run") as mcp_run_mock:
        main(["--transport", "sse", "--host", "localhost", "--port", "8081"])
    mcp_run_mock.assert_called_once_with(transport="sse", host="localhost", port=8081)

    monkeypatch.setenv("MCP_TRANSPORT", "streamable-http")
    monkeypatch.setenv("MCP_HOST", "localhost")
    monkeypatch.setenv("PORT", "8082")
    with patch("app.server.mcp.run") as mcp_run_mock:
        main([])
    mcp_run_mock.assert_called_once_with(transport="streamable-http", host="localhost", port=8082)


def test_settings_ignores_blank_env_values_and_rejects_invalid_urls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for var in (
        "SAP_BASE_URL",
        "OCC_TIMEOUT_SECONDS",
        "OCC_RETRY_ATTEMPTS",
        "OCC_RETRY_BACKOFF_MAX_SECONDS",
        "OCC_SSL_VERIFY",
        "OAUTH_CLIENT_ID",
        "OAUTH_CLIENT_SECRET",
    ):
        monkeypatch.setenv(var, "   ")

    loaded = Settings(_env_file=None)  # type: ignore[call-arg]
    assert str(loaded.sap_base_url).rstrip("/") == str(DEFAULT_SAP_BASE_URL).rstrip("/")
    assert loaded.occ_timeout_seconds == 30
    assert loaded.occ_retry_attempts == 3
    assert loaded.occ_retry_backoff_max_seconds == 10.0
    assert loaded.occ_ssl_verify is True
    assert loaded.oauth_client_id is None
    assert loaded.use_oauth is False

    assert Settings._drop_blank_values("non-dict") == "non-dict"

    monkeypatch.setenv("SAP_BASE_URL", "not-a-valid-url")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)  # type: ignore[call-arg]
