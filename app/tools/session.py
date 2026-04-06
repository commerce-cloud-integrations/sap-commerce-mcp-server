"""FastMCP tools for session inspection and management."""

from __future__ import annotations

from fastmcp import Context, FastMCP

from app.models import JsonObject
from app.session import bind_context_session, get_current_session


def _build_session_status() -> JsonObject:
    """Build a stable session-status payload for the current MCP context."""
    session = get_current_session()
    status: JsonObject = {
        "base_site_id": session.base_site_id,
        "current_cart_id": session.current_cart_id,
        "current_user_id": session.current_user_id,
        "is_impersonating": session.is_impersonating,
    }

    if session.impersonated_customer_email:
        status["impersonated_customer_email"] = session.impersonated_customer_email

    return status


def register(server: FastMCP) -> None:
    """Register session-related tools with the FastMCP server."""

    @server.tool("get_session_status", description="Get the current session status (Cart, User, Base Site).")
    async def get_session_status(ctx: Context) -> JsonObject:
        """Return the current session state to help the agent orient itself."""
        bind_context_session(ctx)
        status = _build_session_status()
        await ctx.info(f"Session status: {status}")
        return status
