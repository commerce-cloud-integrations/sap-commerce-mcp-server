"""FastMCP tools for checkout operations."""

from __future__ import annotations

from typing import Annotated, Any

from fastmcp import Context, FastMCP
from pydantic import Field

from app.models import JsonObject
from app.services.checkout import CheckoutService
from app.session import bind_context_session

from .common import execute_tool_operation


def _delivery_mode_label(mode: dict[str, Any]) -> str:
    """Format a delivery mode for user-facing error messages."""
    return f"{mode['code']} ({mode.get('name')})"


def _resolve_delivery_mode_code(
    mode_code: str,
    delivery_modes: list[dict[str, Any]],
) -> tuple[str, dict[str, Any] | None]:
    """Resolve an exact or fuzzy delivery mode match without changing tool behavior."""
    exact_match = next((mode for mode in delivery_modes if mode["code"] == mode_code), None)
    if exact_match:
        return mode_code, None

    search = mode_code.lower()
    matches = [
        mode
        for mode in delivery_modes
        if search in mode.get("code", "").lower() or search in mode.get("name", "").lower()
    ]

    if len(matches) == 1:
        match = matches[0]
        return match["code"], match

    options = ", ".join(_delivery_mode_label(mode) for mode in matches or delivery_modes)
    if matches:
        raise ValueError(f"Ambiguous delivery mode '{mode_code}'. Did you mean one of: {options}?")
    raise ValueError(f"Delivery mode '{mode_code}' not found. Available modes: {options}")


def register(server: FastMCP) -> None:
    """Register checkout-related tools with the FastMCP server."""

    @server.tool("set_delivery_address", description="Set the delivery address for the current cart.")
    async def set_delivery_address(
        ctx: Context,
        address: Annotated[
            dict[str, Any],
            Field(
                description=(
                    "Address details. Required fields: firstName, lastName, line1, "
                    "town (city), postalCode, country (isocode). Optional: line2, region, phone."
                )
            ),
        ],
        base_site_id: Annotated[
            str | None,
            Field(description="Base site identifier (optional, uses session default)."),
        ] = None,
    ) -> JsonObject:
        service = CheckoutService()
        return await execute_tool_operation(
            ctx,
            tool_name="set_delivery_address",
            start_message="Setting delivery address",
            success_message="Delivery address set",
            operation=service.set_delivery_address(
                address=address,
                base_site_id=base_site_id,
            ),
            bind_session=True,
            base_site_id=base_site_id,
            bind_session_fn=bind_context_session,
            normalize_value_error=True,
        )

    @server.tool("set_delivery_mode", description="Set the delivery/shipping method for the current cart.")
    async def set_delivery_mode(
        ctx: Context,
        mode_code: Annotated[
            str,
            Field(description="Delivery mode code (e.g., 'standard', 'express', 'premium-net').", min_length=1),
        ],
        base_site_id: Annotated[
            str | None,
            Field(description="Base site identifier (optional, uses session default)."),
        ] = None,
    ) -> JsonObject:
        service = CheckoutService()

        async def apply_delivery_mode() -> JsonObject:
            available_modes = await service.get_delivery_modes(base_site_id=base_site_id)
            delivery_modes = available_modes.get("deliveryModes", [])
            target_code, fuzzy_match = _resolve_delivery_mode_code(mode_code, delivery_modes)

            if fuzzy_match is not None:
                await ctx.info(
                    f"Fuzzy matched '{mode_code}' to '{target_code}' ({fuzzy_match.get('name')})"
                )

            return await service.set_delivery_mode(
                mode_code=target_code,
                base_site_id=base_site_id,
            )

        return await execute_tool_operation(
            ctx,
            tool_name="set_delivery_mode",
            start_message=f"Setting delivery mode: {mode_code}",
            success_message="Delivery mode set",
            operation=apply_delivery_mode(),
            bind_session=True,
            base_site_id=base_site_id,
            bind_session_fn=bind_context_session,
            normalize_value_error=True,
        )

    @server.tool("get_delivery_modes", description="Get available delivery modes for the current cart.")
    async def get_delivery_modes(
        ctx: Context,
        base_site_id: Annotated[
            str | None,
            Field(description="Base site identifier (optional, uses session default)."),
        ] = None,
    ) -> JsonObject:
        service = CheckoutService()
        return await execute_tool_operation(
            ctx,
            tool_name="get_delivery_modes",
            start_message="Fetching available delivery modes",
            success_message="Delivery modes retrieved",
            operation=service.get_delivery_modes(base_site_id=base_site_id),
            bind_session=True,
            base_site_id=base_site_id,
            bind_session_fn=bind_context_session,
            normalize_value_error=True,
        )

    @server.tool("set_guest_email", description="Set email for guest (anonymous) checkout.")
    async def set_guest_email(
        ctx: Context,
        email: Annotated[
            str,
            Field(description="Customer email address for order confirmation.", min_length=1),
        ],
        base_site_id: Annotated[
            str | None,
            Field(description="Base site identifier (optional, uses session default)."),
        ] = None,
    ) -> JsonObject:
        service = CheckoutService()
        return await execute_tool_operation(
            ctx,
            tool_name="set_guest_email",
            start_message="Setting guest email",
            success_message="Guest email set",
            operation=service.set_guest_email(
                email=email,
                base_site_id=base_site_id,
            ),
            bind_session=True,
            base_site_id=base_site_id,
            bind_session_fn=bind_context_session,
            normalize_value_error=True,
        )

    @server.tool("place_order", description="Place an order from the current cart (finalize checkout).")
    async def place_order(
        ctx: Context,
        base_site_id: Annotated[
            str | None,
            Field(description="Base site identifier (optional, uses session default)."),
        ] = None,
        payment_token: Annotated[
            str | None,
            Field(description="Payment token (reserved for future Stripe integration)."),
        ] = None,
    ) -> JsonObject:
        service = CheckoutService()
        return await execute_tool_operation(
            ctx,
            tool_name="place_order",
            start_message="Placing order",
            success_message="Order placed successfully",
            operation=service.place_order(
                base_site_id=base_site_id,
                payment_token=payment_token,
            ),
            bind_session=True,
            base_site_id=base_site_id,
            bind_session_fn=bind_context_session,
            normalize_value_error=True,
        )
