"""Shared helpers for tool implementations."""

from __future__ import annotations

from typing import NoReturn

from fastmcp import Context
from fastmcp.exceptions import ToolError

from app.utils import OccApiError
from app.settings import settings


async def handle_occ_error(ctx: Context, tool_name: str, error: OccApiError) -> NoReturn:
    """Log OCC API errors and re-raise as ToolError."""
    await ctx.error(f"{tool_name} failed: {error}", extra=error.to_dict())
    raise ToolError(str(error)) from error


def _get_header(ctx: Context, name: str) -> str | None:
    request = getattr(ctx, "request", None)
    if request is not None:
        headers = getattr(request, "headers", None)
        if headers:
            return headers.get(name) or headers.get(name.lower()) or headers.get(name.upper())
    headers = getattr(ctx, "headers", None)
    if headers:
        return headers.get(name) or headers.get(name.lower()) or headers.get(name.upper())
    return None


def _is_stdio(ctx: Context) -> bool:
    return getattr(ctx, "request", None) is None


def _extract_api_key(ctx: Context) -> str | None:
    header_name = settings.mcp_auth_header
    key = _get_header(ctx, header_name)
    if key:
        return key
    auth_header = _get_header(ctx, "authorization")
    if auth_header and auth_header.lower().startswith("bearer "):
        return auth_header.split(" ", 1)[1].strip()
    return None


async def require_auth(ctx: Context, action: str) -> None:
    """Enforce MCP API key when configured."""
    if not settings.mcp_api_key:
        return
    if _is_stdio(ctx) and settings.mcp_allow_stdio_unauth:
        return
    token = _extract_api_key(ctx)
    if not token or token != settings.mcp_api_key:
        await ctx.error(f"Unauthorized: {action}")
        raise ToolError("Unauthorized")


async def audit_event(ctx: Context, action: str, extra: dict[str, object] | None = None) -> None:
    """Emit an audit log event for sensitive operations."""
    if not settings.mcp_audit_enabled:
        return
    payload = {"action": action}
    if extra:
        payload.update(extra)
    await ctx.info("audit", extra=payload)
