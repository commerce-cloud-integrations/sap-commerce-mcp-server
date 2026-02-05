"""Checkout flow tool for cart preparation and order placement."""

from __future__ import annotations

from typing import Annotated, Any

from fastmcp import Context, FastMCP
from pydantic import Field

from app.models import JsonObject
from app.occ_client.manager import occ_client_manager
from app.settings import settings
from app.utils import OccApiError

from .cart_session import (
    apply_impersonation,
    clear_cart_id,
    extract_cart_id,
    resolve_cart_id,
    store_cart_id,
)
from .common import audit_event, handle_occ_error, require_auth


def register(server: FastMCP) -> None:
    """Register checkout tools on the server."""

    @server.tool(
        "checkout.run",
        description=(
            "Prepare checkout (email, delivery address/mode, payment) and optionally place the order."
        ),
    )
    async def checkout_run(
        ctx: Context,
        base_site_id: Annotated[
            str,
            Field(description="Base site identifier."),
        ] = settings.default_base_site_id,
        cart_id: Annotated[
            str,
            Field(description="Cart identifier (defaults to current or impersonated cart)."),
        ] = "current",
        user_id: Annotated[
            str,
            Field(description="User identifier."),
        ] = settings.default_user_id,
        email: Annotated[
            str | None,
            Field(description="Email address to assign to the cart."),
        ] = None,
        delivery_address: Annotated[
            dict[str, Any] | None,
            Field(description="Delivery address payload to create for the cart."),
        ] = None,
        delivery_address_id: Annotated[
            str | None,
            Field(description="Existing address ID to assign to the cart."),
        ] = None,
        delivery_mode_id: Annotated[
            str | None,
            Field(description="Delivery mode ID to apply."),
        ] = None,
        payment_details: Annotated[
            dict[str, Any] | None,
            Field(description="Payment details payload to create for the cart."),
        ] = None,
        payment_details_id: Annotated[
            str | None,
            Field(description="Existing payment details ID to assign."),
        ] = None,
        payment_type: Annotated[
            str | None,
            Field(description="Payment type to apply to the cart."),
        ] = None,
        purchase_order_number: Annotated[
            str | None,
            Field(description="Purchase order number for payment type."),
        ] = None,
        validate: Annotated[
            bool,
            Field(description="Validate the cart before placing the order."),
        ] = True,
        place_order: Annotated[
            bool,
            Field(description="Place the order after preparing checkout."),
        ] = False,
        include_delivery_modes: Annotated[
            bool,
            Field(description="Return available delivery modes for the cart."),
        ] = False,
        fields: Annotated[
            str | None,
            Field(description="Override the fields query parameter (defaults to OCC_DEFAULT_FIELDS)."),
        ] = None,
    ) -> JsonObject:
        await require_auth(ctx, "checkout.run")
        client = occ_client_manager.get(ctx)

        effective_user_id, effective_cart_id = apply_impersonation(
            ctx, base_site_id, user_id, cart_id
        )
        try:
            resolved_cart_id = await resolve_cart_id(
                ctx, client, base_site_id, effective_user_id, effective_cart_id
            )
        except OccApiError as error:
            await handle_occ_error(ctx, "checkout.run", error)

        steps: list[str] = []
        try:
            if email:
                await client.set_cart_email(
                    base_site_id, effective_user_id, resolved_cart_id, email
                )
                steps.append("email")

            if delivery_address:
                await client.create_delivery_address(
                    base_site_id,
                    effective_user_id,
                    resolved_cart_id,
                    delivery_address,
                    fields=fields,
                )
                steps.append("delivery_address")
            elif delivery_address_id:
                await client.set_delivery_address(
                    base_site_id, effective_user_id, resolved_cart_id, delivery_address_id
                )
                steps.append("delivery_address_id")

            if delivery_mode_id:
                await client.set_delivery_mode(
                    base_site_id, effective_user_id, resolved_cart_id, delivery_mode_id
                )
                steps.append("delivery_mode")

            if payment_details:
                await client.create_payment_details(
                    base_site_id,
                    effective_user_id,
                    resolved_cart_id,
                    payment_details,
                    fields=fields,
                )
                steps.append("payment_details")
            elif payment_details_id:
                await client.set_payment_details(
                    base_site_id,
                    effective_user_id,
                    resolved_cart_id,
                    payment_details_id,
                )
                steps.append("payment_details_id")

            if payment_type:
                await client.set_payment_type(
                    base_site_id,
                    effective_user_id,
                    resolved_cart_id,
                    payment_type,
                    purchase_order_number=purchase_order_number,
                    fields=fields,
                )
                steps.append("payment_type")

            validation = None
            if validate:
                validation = await client.validate_cart(
                    base_site_id, effective_user_id, resolved_cart_id, fields=fields
                )
                steps.append("validate")

            delivery_modes = None
            if include_delivery_modes:
                delivery_modes = await client.get_delivery_modes(
                    base_site_id, effective_user_id, resolved_cart_id, fields=fields
                )

            order = None
            if place_order:
                order = await client.place_order(
                    base_site_id, effective_user_id, resolved_cart_id, fields=fields
                )
                clear_cart_id(ctx, base_site_id, effective_user_id)

            cart_payload = None
            if not place_order:
                cart_payload = await client.get_cart(
                    base_site_id, effective_user_id, resolved_cart_id, fields=fields
                )
                cart_id_from_payload = extract_cart_id(cart_payload) or resolved_cart_id
                if cart_id_from_payload != "current":
                    store_cart_id(ctx, base_site_id, effective_user_id, cart_id_from_payload)

        except OccApiError as error:
            await handle_occ_error(ctx, "checkout.run", error)

        result: dict[str, Any] = {
            "cart_id": resolved_cart_id,
            "user_id": effective_user_id,
            "steps": steps,
        }
        if not place_order:
            result["cart"] = cart_payload
        if include_delivery_modes:
            result["delivery_modes"] = delivery_modes
        if validate:
            result["validation"] = validation
        if place_order:
            result["order"] = order

        await audit_event(
            ctx,
            "checkout.run",
            {
                "base_site_id": base_site_id,
                "user_id": effective_user_id,
                "cart_id": resolved_cart_id,
                "place_order": place_order,
                "steps": steps,
            },
        )
        return result
