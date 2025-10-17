"""Shared helpers for tool implementations."""

from __future__ import annotations

from typing import NoReturn

from fastmcp import Context
from fastmcp.exceptions import ToolError

from app.utils import OccApiError


async def handle_occ_error(ctx: Context, tool_name: str, error: OccApiError) -> NoReturn:
    """Log OCC API errors and re-raise as ToolError."""
    await ctx.error(f"{tool_name} failed: {error}", extra=error.to_dict())
    raise ToolError(str(error)) from error
