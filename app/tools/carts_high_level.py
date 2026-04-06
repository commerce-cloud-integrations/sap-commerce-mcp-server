"""High-level cart MCP tools."""

from __future__ import annotations

from typing import Annotated

from fastmcp import Context, FastMCP
from pydantic import Field

from app.models import JsonObject
from app.services.carts import CartService
from app.session import bind_context_session

from .common import execute_tool_operation


def register(server: FastMCP) -> None:
    """Register high-level cart tools."""

    @server.tool("add_to_cart", description="Add a product to the current cart.")
    async def add_to_cart(
        ctx: Context,
        product_code: Annotated[str, Field(description="Product code to add to cart.", min_length=1)],
        quantity: Annotated[int, Field(description="Quantity to add.", ge=1)] = 1,
        base_site_id: Annotated[
            str | None,
            Field(description="Base site identifier (optional, uses session default)."),
        ] = None,
    ) -> JsonObject:
        service = CartService()
        return await execute_tool_operation(
            ctx,
            tool_name="add_to_cart",
            start_message=f"Adding {quantity}x {product_code} to cart",
            success_message="Product added to cart",
            operation=service.add_to_cart(
                product_code=product_code,
                quantity=quantity,
                base_site_id=base_site_id,
            ),
            bind_session=True,
            base_site_id=base_site_id,
            bind_session_fn=bind_context_session,
            normalize_value_error=True,
        )

    @server.tool("get_cart", description="Get the current cart.")
    async def get_cart(
        ctx: Context,
        base_site_id: Annotated[
            str | None,
            Field(description="Base site identifier (optional, uses session default)."),
        ] = None,
    ) -> JsonObject:
        service = CartService()
        return await execute_tool_operation(
            ctx,
            tool_name="get_cart",
            start_message="Fetching current cart",
            success_message="Cart retrieved",
            operation=service.get_cart(base_site_id=base_site_id),
            bind_session=True,
            base_site_id=base_site_id,
            bind_session_fn=bind_context_session,
            normalize_value_error=True,
        )

    @server.tool("update_cart_entry", description="Update quantity of a cart item.")
    async def update_cart_entry(
        ctx: Context,
        entry_number: Annotated[int, Field(description="Entry number to update.", ge=0)],
        quantity: Annotated[int, Field(description="New quantity (0 to remove).", ge=0)],
        base_site_id: Annotated[
            str | None,
            Field(description="Base site identifier (optional, uses session default)."),
        ] = None,
    ) -> JsonObject:
        service = CartService()
        return await execute_tool_operation(
            ctx,
            tool_name="update_cart_entry",
            start_message=f"Updating cart entry {entry_number}",
            success_message="Cart entry updated",
            operation=service.update_cart_entry(
                entry_number=entry_number,
                quantity=quantity,
                base_site_id=base_site_id,
            ),
            bind_session=True,
            base_site_id=base_site_id,
            bind_session_fn=bind_context_session,
            normalize_value_error=True,
        )

    @server.tool("remove_from_cart", description="Remove an item from the cart.")
    async def remove_from_cart(
        ctx: Context,
        entry_number: Annotated[int, Field(description="Entry number to remove.", ge=0)],
        base_site_id: Annotated[
            str | None,
            Field(description="Base site identifier (optional, uses session default)."),
        ] = None,
    ) -> JsonObject:
        service = CartService()
        return await execute_tool_operation(
            ctx,
            tool_name="remove_from_cart",
            start_message=f"Removing entry {entry_number}",
            success_message="Item removed from cart",
            operation=service.remove_from_cart(
                entry_number=entry_number,
                base_site_id=base_site_id,
            ),
            bind_session=True,
            base_site_id=base_site_id,
            bind_session_fn=bind_context_session,
            normalize_value_error=True,
        )

    @server.tool("clear_cart", description="Clear the current cart.")
    async def clear_cart(
        ctx: Context,
        base_site_id: Annotated[
            str | None,
            Field(description="Base site identifier (optional, uses session default)."),
        ] = None,
    ) -> dict[str, str]:
        service = CartService()
        return await execute_tool_operation(
            ctx,
            tool_name="clear_cart",
            start_message="Clearing cart",
            success_message="Cart cleared",
            operation=service.clear_cart(base_site_id=base_site_id),
            bind_session=True,
            base_site_id=base_site_id,
            bind_session_fn=bind_context_session,
            normalize_value_error=True,
        )
