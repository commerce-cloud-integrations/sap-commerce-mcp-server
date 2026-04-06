"""Shared helpers for tool implementations."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import NoReturn

from fastmcp import Context
from fastmcp.exceptions import ToolError

from app.session import bind_context_session
from app.utils import (
    CartValidationError,
    InvalidCredentialsError,
    OccApiError,
    ResourceNotFoundError,
    StockLevelError,
)

async def execute_tool_operation[ToolResult](
    ctx: Context,
    *,
    tool_name: str,
    start_message: str,
    success_message: str | Callable[[ToolResult], str],
    operation: Awaitable[ToolResult],
    bind_session: bool = False,
    base_site_id: str | None = None,
    bind_session_fn: Callable[..., object] = bind_context_session,
    normalize_value_error: bool = False,
) -> ToolResult:
    """Run a tool operation with consistent progress reporting and OCC error handling."""
    await ctx.report_progress(0, total=1, message=start_message)

    if bind_session:
        if base_site_id is None:
            bind_session_fn(ctx)
        else:
            bind_session_fn(ctx, base_site_id)

    try:
        result = await operation
    except OccApiError as error:
        await handle_occ_error(ctx, tool_name, error)
    except ValueError as error:
        if normalize_value_error:
            raise ValueError(str(error))
        raise

    message = success_message(result) if callable(success_message) else success_message
    await ctx.report_progress(1, total=1, message=message)
    return result


async def handle_occ_error(ctx: Context, tool_name: str, error: OccApiError) -> NoReturn:
    """Log OCC API errors and re-raise as ToolError with agent-friendly messages."""
    extra = {
        key if key not in {"message", "asctime"} else f"occ_{key}": value
        for key, value in error.to_dict().items()
    }
    await ctx.error(f"{tool_name} failed: {error}", extra=extra)

    if isinstance(error, ResourceNotFoundError):
        raise ToolError(f"The requested resource was not found. Please check the ID and try again. Details: {error}") from error

    if isinstance(error, InvalidCredentialsError):
        raise ToolError(f"Access denied. Please check your credentials or permissions. Details: {error}") from error

    if isinstance(error, CartValidationError):
        raise ToolError(f"Cart operation failed validation. Details: {error}") from error

    if isinstance(error, StockLevelError):
        raise ToolError(f"Insufficient stock for this request. Details: {error}") from error

    raise ToolError(f"An error occurred while communicating with SAP Commerce: {error}") from error
