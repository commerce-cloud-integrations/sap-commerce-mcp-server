"""Low-level cart and cart-entry MCP tools."""

from __future__ import annotations

from typing import Annotated, Any

from fastmcp import Context, FastMCP
from pydantic import Field

from app.models import JsonObject
from app.occ_client import occ_client

from .common import execute_tool_operation


def register(server: FastMCP) -> None:
    """Register low-level cart tools."""

    @server.tool("carts.list", description="List carts for a user (defaults to anonymous).")
    async def carts_list(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")],
        current_page: Annotated[int | None, Field(ge=0)] = None,
        page_size: Annotated[int | None, Field(ge=1)] = None,
        sort: Annotated[str | None, Field(description="Optional sort key.")] = None,
        saved_carts_only: Annotated[bool | None, Field(description="Return only saved carts.")] = None,
        fields: Annotated[str | None, Field(description="Fields selector.")] = None,
        user_id: Annotated[str, Field(description="User identifier.")] = "anonymous",
    ) -> JsonObject:
        return await execute_tool_operation(
            ctx,
            tool_name="carts.list",
            start_message="Fetching carts",
            success_message="Retrieved carts",
            operation=occ_client.get_carts(
                base_site_id,
                user_id,
                current_page=current_page,
                page_size=page_size,
                sort=sort,
                saved_carts_only=saved_carts_only,
                fields=fields,
            ),
        )

    @server.tool("carts.create", description="Create or restore a cart.")
    async def carts_create(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")],
        fields: Annotated[str | None, Field(description="Fields selector.")] = None,
        old_cart_id: Annotated[str | None, Field(description="Optional cart to restore.")] = None,
        to_merge_cart_guid: Annotated[str | None, Field(description="Cart GUID to merge.")] = None,
        to_merge_cart_id: Annotated[str | None, Field(description="Cart ID to merge.")] = None,
        cart: Annotated[dict[str, Any] | None, Field(description="Cart payload (CartWsDTO).")] = None,
        user_id: Annotated[str, Field(description="User identifier.")] = "anonymous",
    ) -> JsonObject:
        return await execute_tool_operation(
            ctx,
            tool_name="carts.create",
            start_message="Creating cart",
            success_message="Cart ready",
            operation=occ_client.create_cart(
                base_site_id,
                user_id,
                fields=fields,
                old_cart_id=old_cart_id,
                to_merge_cart_guid=to_merge_cart_guid,
                to_merge_cart_id=to_merge_cart_id,
                payload=cart,
            ),
        )

    @server.tool("carts.get", description="Fetch a cart by ID.")
    async def carts_get(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")],
        cart_id: Annotated[str, Field(description="Cart identifier.")],
        fields: Annotated[str | None, Field(description="Fields selector.")] = None,
        user_id: Annotated[str, Field(description="User identifier.")] = "anonymous",
    ) -> JsonObject:
        return await execute_tool_operation(
            ctx,
            tool_name="carts.get",
            start_message="Fetching cart",
            success_message="Cart retrieved",
            operation=occ_client.get_cart(base_site_id, user_id, cart_id, fields=fields),
        )

    @server.tool("carts.delete", description="Delete a cart.")
    async def carts_delete(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")],
        cart_id: Annotated[str, Field(description="Cart identifier.")],
        user_id: Annotated[str, Field(description="User identifier.")] = "anonymous",
    ) -> dict[str, Any]:
        return await execute_tool_operation(
            ctx,
            tool_name="carts.delete",
            start_message="Deleting cart",
            success_message="Cart deleted",
            operation=occ_client.delete_cart(base_site_id, user_id, cart_id),
        )

    @server.tool("cartEntries.list", description="List entries in a cart.")
    async def cart_entries_list(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")],
        cart_id: Annotated[str, Field(description="Cart identifier.")],
        fields: Annotated[str | None, Field(description="Fields selector.")] = None,
        user_id: Annotated[str, Field(description="User identifier.")] = "anonymous",
    ) -> JsonObject:
        return await execute_tool_operation(
            ctx,
            tool_name="cartEntries.list",
            start_message="Fetching cart entries",
            success_message="Entries retrieved",
            operation=occ_client.get_cart_entries(base_site_id, user_id, cart_id, fields=fields),
        )

    @server.tool("cartEntries.add", description="Add a product to a cart.")
    async def cart_entries_add(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")],
        cart_id: Annotated[str, Field(description="Cart identifier.")],
        entry: Annotated[dict[str, Any], Field(description="OrderEntry payload.")],
        fields: Annotated[str | None, Field(description="Fields selector.")] = None,
        user_id: Annotated[str, Field(description="User identifier.")] = "anonymous",
    ) -> JsonObject:
        return await execute_tool_operation(
            ctx,
            tool_name="cartEntries.add",
            start_message="Adding cart entry",
            success_message="Entry added",
            operation=occ_client.add_cart_entry(
                base_site_id,
                user_id,
                cart_id,
                fields=fields,
                payload=entry,
            ),
        )

    @server.tool("cartEntries.get", description="Get details of a cart entry.")
    async def cart_entries_get(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")],
        cart_id: Annotated[str, Field(description="Cart identifier.")],
        entry_number: Annotated[str, Field(description="Entry number.")],
        fields: Annotated[str | None, Field(description="Fields selector.")] = None,
        user_id: Annotated[str, Field(description="User identifier.")] = "anonymous",
    ) -> JsonObject:
        return await execute_tool_operation(
            ctx,
            tool_name="cartEntries.get",
            start_message="Fetching cart entry",
            success_message="Entry retrieved",
            operation=occ_client.get_cart_entry(
                base_site_id,
                user_id,
                cart_id,
                entry_number,
                fields=fields,
            ),
        )

    @server.tool("cartEntries.update", description="Update a cart entry via PUT.")
    async def cart_entries_update(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")],
        cart_id: Annotated[str, Field(description="Cart identifier.")],
        entry_number: Annotated[str, Field(description="Entry number.")],
        entry: Annotated[dict[str, Any], Field(description="OrderEntry payload.")],
        fields: Annotated[str | None, Field(description="Fields selector.")] = None,
        user_id: Annotated[str, Field(description="User identifier.")] = "anonymous",
    ) -> JsonObject:
        return await execute_tool_operation(
            ctx,
            tool_name="cartEntries.update",
            start_message="Updating cart entry",
            success_message="Entry updated",
            operation=occ_client.update_cart_entry(
                base_site_id,
                user_id,
                cart_id,
                entry_number,
                fields=fields,
                payload=entry,
            ),
        )

    @server.tool("cartEntries.patch", description="Patch a cart entry via PATCH.")
    async def cart_entries_patch(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")],
        cart_id: Annotated[str, Field(description="Cart identifier.")],
        entry_number: Annotated[str, Field(description="Entry number.")],
        entry: Annotated[dict[str, Any], Field(description="Partial OrderEntry payload.")],
        fields: Annotated[str | None, Field(description="Fields selector.")] = None,
        user_id: Annotated[str, Field(description="User identifier.")] = "anonymous",
    ) -> JsonObject:
        return await execute_tool_operation(
            ctx,
            tool_name="cartEntries.patch",
            start_message="Patching cart entry",
            success_message="Entry patched",
            operation=occ_client.patch_cart_entry(
                base_site_id,
                user_id,
                cart_id,
                entry_number,
                fields=fields,
                payload=entry,
            ),
        )

    @server.tool("cartEntries.delete", description="Delete a cart entry.")
    async def cart_entries_delete(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")],
        cart_id: Annotated[str, Field(description="Cart identifier.")],
        entry_number: Annotated[str, Field(description="Entry number.")],
        user_id: Annotated[str, Field(description="User identifier.")] = "anonymous",
    ) -> dict[str, Any]:
        return await execute_tool_operation(
            ctx,
            tool_name="cartEntries.delete",
            start_message="Deleting cart entry",
            success_message="Entry deleted",
            operation=occ_client.delete_cart_entry(base_site_id, user_id, cart_id, entry_number),
        )
