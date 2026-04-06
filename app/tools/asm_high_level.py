"""High-level ASM MCP tools."""

from __future__ import annotations

from typing import Annotated, Any

from fastmcp import Context, FastMCP
from pydantic import Field

from app.services.asm import AsmService
from app.session import bind_context_session

from .common import execute_tool_operation


def register(server: FastMCP) -> None:
    """Register high-level ASM tools."""

    @server.tool("search_customer", description="Search for customers by email or name.")
    async def search_customer(
        ctx: Context,
        email_or_name: Annotated[str, Field(description="Email address or name to search for.", min_length=1)],
        base_site_id: Annotated[
            str | None,
            Field(description="Base site identifier (optional, uses session default)."),
        ] = None,
        page: Annotated[int | None, Field(description="Page number (0-indexed).", ge=0)] = None,
        page_size: Annotated[int | None, Field(description="Page size.", ge=1, le=100)] = None,
    ) -> list[dict[str, Any]]:
        service = AsmService()
        return await execute_tool_operation(
            ctx,
            tool_name="search_customer",
            start_message=f"Searching for customer: {email_or_name}",
            success_message=lambda customers: f"Found {len(customers)} customers",
            operation=service.search_customer(
                email_or_name=email_or_name,
                base_site_id=base_site_id,
                page=page,
                page_size=page_size,
            ),
            bind_session=True,
            base_site_id=base_site_id,
            bind_session_fn=bind_context_session,
            normalize_value_error=True,
        )

    @server.tool("impersonate_customer", description="Impersonate a customer and bind the current cart to them.")
    async def impersonate_customer(
        ctx: Context,
        customer_id: Annotated[str, Field(description="Customer UID to impersonate.", min_length=1)],
        base_site_id: Annotated[
            str | None,
            Field(description="Base site identifier (optional, uses session default)."),
        ] = None,
        customer_email: Annotated[str | None, Field(description="Optional customer email for tracking.")] = None,
    ) -> dict[str, Any]:
        service = AsmService()
        return await execute_tool_operation(
            ctx,
            tool_name="impersonate_customer",
            start_message=f"Impersonating customer {customer_id}",
            success_message="Customer impersonation active",
            operation=service.impersonate_customer(
                customer_id=customer_id,
                base_site_id=base_site_id,
                customer_email=customer_email,
            ),
            bind_session=True,
            base_site_id=base_site_id,
            bind_session_fn=bind_context_session,
            normalize_value_error=True,
        )

    @server.tool("end_impersonation", description="End customer impersonation and return to anonymous mode.")
    async def end_impersonation(ctx: Context) -> dict[str, Any]:
        service = AsmService()
        return await execute_tool_operation(
            ctx,
            tool_name="end_impersonation",
            start_message="Ending customer impersonation",
            success_message="Impersonation ended",
            operation=service.end_impersonation(),
            bind_session=True,
            bind_session_fn=bind_context_session,
        )
