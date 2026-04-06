"""Low-level ASM MCP tools."""

from __future__ import annotations

from typing import Annotated, Any

from fastmcp import Context, FastMCP
from pydantic import Field

from app.models import JsonObject
from app.occ_client import occ_client

from .common import execute_tool_operation


def register(server: FastMCP) -> None:
    """Register low-level ASM tools."""

    @server.tool("asm.customer360", description="Retrieve Customer 360 data for a specific user.")
    async def asm_customer360(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="OCC base site identifier.", min_length=1, examples=["powertools-spa"])],
        user_id: Annotated[str, Field(description="User identifier for which to fetch Customer 360 data.")],
        query: Annotated[dict[str, Any], Field(description="Customer 360 request payload (see ASM schema).")],
    ) -> JsonObject:
        return await execute_tool_operation(
            ctx,
            tool_name="asm.customer360",
            start_message="Requesting Customer 360 data",
            success_message="Retrieved Customer 360 data",
            operation=occ_client.get_customer360(base_site_id, user_id, query),
        )

    @server.tool("asm.customers.create", description="Create a customer account via ASM.")
    async def asm_customers_create(
        ctx: Context,
        base_site: Annotated[str, Field(description="Base site identifier used for the new customer.")],
        customer: Annotated[dict[str, Any], Field(description="Customer registration payload.")],
    ) -> JsonObject:
        return await execute_tool_operation(
            ctx,
            tool_name="asm.customers.create",
            start_message="Creating ASM customer",
            success_message="Customer created",
            operation=occ_client.create_customer(base_site, customer),
        )

    @server.tool("asm.customers.search", description="Search for customers with pagination support.")
    async def asm_customers_search(
        ctx: Context,
        base_site: Annotated[str, Field(description="Base site identifier used for the search.")],
        page: Annotated[int | None, Field(description="Optional page number (0-indexed).", ge=0)] = None,
        page_size: Annotated[int | None, Field(description="Optional page size.")] = None,
        sort: Annotated[str | None, Field(description="Optional sort code supported by ASM.")] = None,
        filters: Annotated[dict[str, Any] | None, Field(description="Optional search payload (CustomerSearchInput).")]=None,
    ) -> JsonObject:
        return await execute_tool_operation(
            ctx,
            tool_name="asm.customers.search",
            start_message="Searching ASM customers",
            success_message="Retrieved ASM customers",
            operation=occ_client.search_customers(
                base_site,
                page=page,
                page_size=page_size,
                sort=sort,
                payload=filters,
            ),
        )

    @server.tool("asm.customers.suggest", description="Retrieve autocomplete customer suggestions.")
    async def asm_customers_suggest(
        ctx: Context,
        base_site: Annotated[str, Field(description="Base site identifier used for suggestions.")],
        query: Annotated[dict[str, Any], Field(description="Suggestion request payload (CustomerSuggestionsInput).")],
    ) -> JsonObject:
        return await execute_tool_operation(
            ctx,
            tool_name="asm.customers.suggest",
            start_message="Fetching ASM customer suggestions",
            success_message="Retrieved ASM suggestions",
            operation=occ_client.suggest_customers(base_site, query),
        )
