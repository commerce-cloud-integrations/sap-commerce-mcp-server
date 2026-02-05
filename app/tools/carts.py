"""FastMCP tools for cart and cart entry operations."""

from __future__ import annotations

from typing import Annotated, Any

from fastmcp import Context, FastMCP
from fastmcp.exceptions import ToolError
from pydantic import Field

from app.models import JsonObject
from app.occ_client.manager import occ_client_manager
from app.settings import settings
from app.utils import OccApiError

from .common import audit_event, handle_occ_error, require_auth


def register(server: FastMCP) -> None:
    """Register cart-related tools with the FastMCP server."""

    def _get_state_value(ctx: Context, key: str) -> Any | None:
        state = getattr(ctx, "state", None)
        if state is None:
            return None
        if isinstance(state, dict):
            return state.get(key)
        return getattr(state, key, None)

    def _set_state_value(ctx: Context, key: str, value: Any) -> None:
        state = getattr(ctx, "state", None)
        if state is None:
            return
        try:
            if isinstance(state, dict):
                state[key] = value
            else:
                setattr(state, key, value)
        except Exception:
            return

    def _cart_key(base_site_id: str, user_id: str) -> str:
        return f"{base_site_id}:{user_id}"

    def _get_cart_ids(ctx: Context) -> dict[str, str]:
        cart_ids = _get_state_value(ctx, "cart_ids")
        if isinstance(cart_ids, dict):
            return cart_ids
        return {}

    def _get_impersonation(ctx: Context) -> tuple[str | None, str | None]:
        customer_id = _get_state_value(ctx, "impersonated_customer_id")
        cart_id = _get_state_value(ctx, "impersonated_cart_id")
        return (
            str(customer_id) if customer_id is not None else None,
            str(cart_id) if cart_id is not None else None,
        )

    def _apply_impersonation(
        ctx: Context,
        base_site_id: str,
        user_id: str,
        cart_id: str,
    ) -> tuple[str, str]:
        customer_id, impersonated_cart_id = _get_impersonation(ctx)
        impersonated_base_site_id = _get_state_value(ctx, "impersonated_base_site_id")
        if impersonated_base_site_id and impersonated_base_site_id != base_site_id:
            return user_id, cart_id
        effective_user_id = user_id
        effective_cart_id = cart_id
        if customer_id and user_id == settings.default_user_id:
            effective_user_id = customer_id
        if customer_id and cart_id == "current" and impersonated_cart_id:
            effective_cart_id = impersonated_cart_id
        return effective_user_id, effective_cart_id

    def _maybe_update_impersonation_cart(ctx: Context, user_id: str, cart_id: str) -> None:
        if cart_id == "current":
            return
        customer_id, _ = _get_impersonation(ctx)
        if customer_id and customer_id == user_id:
            _set_state_value(ctx, "impersonated_cart_id", cart_id)

    def _store_cart_id(ctx: Context, base_site_id: str, user_id: str, cart_id: str) -> None:
        cart_ids = _get_cart_ids(ctx)
        cart_ids[_cart_key(base_site_id, user_id)] = cart_id
        _set_state_value(ctx, "cart_ids", cart_ids)
        _maybe_update_impersonation_cart(ctx, user_id, cart_id)

    def _clear_cart_id(ctx: Context, base_site_id: str, user_id: str) -> None:
        cart_ids = _get_cart_ids(ctx)
        cart_ids.pop(_cart_key(base_site_id, user_id), None)
        _set_state_value(ctx, "cart_ids", cart_ids)

    def _lookup_cart_id(ctx: Context, base_site_id: str, user_id: str) -> str | None:
        cart_ids = _get_cart_ids(ctx)
        return cart_ids.get(_cart_key(base_site_id, user_id))

    def _extract_cart_id(payload: JsonObject | None) -> str | None:
        if not payload:
            return None
        return payload.get("guid") or payload.get("code")

    async def _resolve_cart_id(
        ctx: Context,
        client,
        base_site_id: str,
        user_id: str,
        cart_id: str,
        *,
        create_if_missing: bool = True,
    ) -> str:
        if cart_id != "current":
            return cart_id
        cached = _lookup_cart_id(ctx, base_site_id, user_id)
        if cached:
            return cached
        if user_id != "anonymous":
            return cart_id
        if not create_if_missing:
            raise ToolError("Anonymous carts require an explicit cart id; create a cart first.")
        new_cart = await client.create_cart(base_site_id, user_id)
        new_cart_id = new_cart.get("guid") or new_cart.get("code")
        if not new_cart_id:
            raise ToolError("Created anonymous cart without a guid/code.")
        _store_cart_id(ctx, base_site_id, user_id, new_cart_id)
        return new_cart_id

    @server.tool("cart.get", description="Get the current cart with entries and totals.")
    async def cart_get(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        cart_id: Annotated[str, Field(description="Cart identifier.")] = "current",
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
    ) -> JsonObject:
        await require_auth(ctx, "cart.get")
        await ctx.report_progress(0, total=1, message="Fetching cart")
        client = occ_client_manager.get(ctx)
        try:
            effective_user_id, effective_cart_id = _apply_impersonation(
                ctx, base_site_id, user_id, cart_id
            )
            resolved_cart_id = await _resolve_cart_id(
                ctx, client, base_site_id, effective_user_id, effective_cart_id
            )
            payload = await client.get_cart(
                base_site_id,
                effective_user_id,
                resolved_cart_id,
            )
        except OccApiError as error:
            await handle_occ_error(ctx, "cart.get", error)
        resolved_cart_id = _extract_cart_id(payload) or resolved_cart_id
        if resolved_cart_id != "current":
            _store_cart_id(ctx, base_site_id, effective_user_id, resolved_cart_id)
        await ctx.report_progress(1, total=1, message="Cart retrieved")
        await audit_event(
            ctx,
            "cart.get",
            {"base_site_id": base_site_id, "user_id": effective_user_id, "cart_id": resolved_cart_id},
        )
        return payload

    @server.tool("cart.create", description="Create a new empty cart.")
    async def cart_create(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
    ) -> JsonObject:
        await require_auth(ctx, "cart.create")
        await ctx.report_progress(0, total=1, message="Creating cart")
        client = occ_client_manager.get(ctx)
        effective_user_id, _ = _apply_impersonation(
            ctx, base_site_id, user_id, "current"
        )
        try:
            payload = await client.create_cart(
                base_site_id,
                effective_user_id,
            )
        except OccApiError as error:
            await handle_occ_error(ctx, "cart.create", error)
        new_cart_id = _extract_cart_id(payload)
        if new_cart_id:
            _store_cart_id(ctx, base_site_id, effective_user_id, new_cart_id)
        await ctx.report_progress(1, total=1, message="Cart created")
        await audit_event(
            ctx,
            "cart.create",
            {"base_site_id": base_site_id, "user_id": effective_user_id, "cart_id": new_cart_id},
        )
        return payload

    @server.tool("cart.add_item", description="Add a product to the current cart, creating a cart if needed.")
    async def cart_add_item(
        ctx: Context,
        product_code: Annotated[str, Field(description="Product code to add to cart.")],
        quantity: Annotated[int, Field(description="Quantity to add.", ge=1)] = 1,
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        cart_id: Annotated[str, Field(description="Cart identifier (defaults to 'current').")] = "current",
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
    ) -> JsonObject:
        await require_auth(ctx, "cart.add_item")
        await ctx.report_progress(0, total=2, message="Adding item to cart")
        client = occ_client_manager.get(ctx)
        payload: JsonObject | None = None
        effective_user_id, effective_cart_id = _apply_impersonation(
            ctx, base_site_id, user_id, cart_id
        )
        try:
            resolved_cart_id = await _resolve_cart_id(
                ctx, client, base_site_id, effective_user_id, effective_cart_id
            )
            await client.add_cart_entry(
                base_site_id,
                effective_user_id,
                resolved_cart_id,
                payload={"product": {"code": product_code}, "quantity": quantity},
            )
            payload = await client.get_cart(base_site_id, effective_user_id, resolved_cart_id)
        except OccApiError as error:
            # Auto-create cart if 404 on "current" cart
            if error.status_code in {401, 404} and effective_user_id == "anonymous":
                _clear_cart_id(ctx, base_site_id, effective_user_id)
                await ctx.report_progress(1, total=2, message="No cart found, creating one...")
                try:
                    new_cart = await client.create_cart(base_site_id, effective_user_id)
                    new_cart_id = new_cart.get("guid") or new_cart.get("code")
                    if not new_cart_id:
                        raise ToolError("Created anonymous cart without a guid/code.")
                    _store_cart_id(ctx, base_site_id, effective_user_id, new_cart_id)
                    resolved_cart_id = new_cart_id
                    await client.add_cart_entry(
                        base_site_id,
                        effective_user_id,
                        new_cart_id,
                        payload={"product": {"code": product_code}, "quantity": quantity},
                    )
                    payload = await client.get_cart(base_site_id, effective_user_id, new_cart_id)
                except OccApiError as create_error:
                    await handle_occ_error(ctx, "cart.add_item", create_error)
                    raise
            else:
                await handle_occ_error(ctx, "cart.add_item", error)
                raise
        if payload is None:
            raise ToolError("Failed to add item to cart.")
        resolved_cart_id = _extract_cart_id(payload) or resolved_cart_id
        if resolved_cart_id != "current":
            _store_cart_id(ctx, base_site_id, effective_user_id, resolved_cart_id)
        await ctx.report_progress(2, total=2, message="Item added to cart")
        await audit_event(
            ctx,
            "cart.add_item",
            {
                "base_site_id": base_site_id,
                "user_id": effective_user_id,
                "cart_id": resolved_cart_id,
                "product_code": product_code,
                "quantity": quantity,
            },
        )
        return payload

    @server.tool("cart.update_item", description="Update cart entry quantity or remove item (set quantity to 0).")
    async def cart_update_item(
        ctx: Context,
        entry_number: Annotated[int, Field(description="Entry number in cart (from cart.get).")],
        quantity: Annotated[int, Field(description="New quantity (0 to remove item).", ge=0)] = 1,
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        cart_id: Annotated[str, Field(description="Cart identifier (defaults to 'current').")] = "current",
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
    ) -> JsonObject:
        await require_auth(ctx, "cart.update_item")
        await ctx.report_progress(0, total=1, message="Updating cart entry")
        client = occ_client_manager.get(ctx)
        try:
            effective_user_id, effective_cart_id = _apply_impersonation(
                ctx, base_site_id, user_id, cart_id
            )
            resolved_cart_id = await _resolve_cart_id(
                ctx, client, base_site_id, effective_user_id, effective_cart_id
            )
            if quantity == 0:
                # Delete the entry and fetch updated cart
                await client.delete_cart_entry(
                    base_site_id,
                    effective_user_id,
                    resolved_cart_id,
                    str(entry_number),
                )
            else:
                # Update the entry quantity
                await client.update_cart_entry(
                    base_site_id,
                    effective_user_id,
                    resolved_cart_id,
                    str(entry_number),
                    payload={"quantity": quantity},
                )
        except OccApiError as error:
            await handle_occ_error(ctx, "cart.update_item", error)
            raise
        payload = await client.get_cart(base_site_id, effective_user_id, resolved_cart_id)
        resolved_cart_id = _extract_cart_id(payload) or resolved_cart_id
        if resolved_cart_id != "current":
            _store_cart_id(ctx, base_site_id, effective_user_id, resolved_cart_id)
        await ctx.report_progress(1, total=1, message="Entry updated")
        await audit_event(
            ctx,
            "cart.update_item",
            {
                "base_site_id": base_site_id,
                "user_id": effective_user_id,
                "cart_id": resolved_cart_id,
                "entry_number": entry_number,
                "quantity": quantity,
            },
        )
        return payload

    @server.tool("cart.delete", description="Delete the entire cart.")
    async def cart_delete(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        cart_id: Annotated[str, Field(description="Cart identifier (defaults to 'current').")] = "current",
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
    ) -> dict[str, Any]:
        await require_auth(ctx, "cart.delete")
        await ctx.report_progress(0, total=1, message="Deleting cart")
        client = occ_client_manager.get(ctx)
        try:
            effective_user_id, effective_cart_id = _apply_impersonation(
                ctx, base_site_id, user_id, cart_id
            )
            resolved_cart_id = await _resolve_cart_id(
                ctx, client, base_site_id, effective_user_id, effective_cart_id
            )
            metadata = await client.delete_cart(base_site_id, effective_user_id, resolved_cart_id)
        except OccApiError as error:
            await handle_occ_error(ctx, "cart.delete", error)
            raise
        _clear_cart_id(ctx, base_site_id, effective_user_id)
        await ctx.report_progress(1, total=1, message="Cart deleted")
        await audit_event(
            ctx,
            "cart.delete",
            {"base_site_id": base_site_id, "user_id": effective_user_id, "cart_id": resolved_cart_id},
        )
        return metadata

    @server.tool("cart.find_or_create", description="Get existing cart or create a new one.")
    async def cart_find_or_create(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
    ) -> JsonObject:
        """Return the current cart if it exists, otherwise create a new cart."""
        await require_auth(ctx, "cart.find_or_create")
        await ctx.report_progress(0, total=2, message="Checking for existing cart")
        client = occ_client_manager.get(ctx)
        effective_user_id, _ = _apply_impersonation(
            ctx, base_site_id, user_id, "current"
        )
        cached = _lookup_cart_id(ctx, base_site_id, effective_user_id)
        if cached:
            try:
                payload = await client.get_cart(base_site_id, effective_user_id, cached)
                await ctx.report_progress(2, total=2, message="Using existing cart")
                return payload
            except OccApiError as error:
                if error.status_code not in {401, 404}:
                    await handle_occ_error(ctx, "cart.find_or_create", error)
                    raise
                _clear_cart_id(ctx, base_site_id, effective_user_id)
        if effective_user_id == "anonymous":
            await ctx.report_progress(1, total=2, message="Creating new cart")
            try:
                new_cart = await client.create_cart(base_site_id, effective_user_id)
            except OccApiError as error:
                await handle_occ_error(ctx, "cart.find_or_create", error)
                raise
            new_cart_id = _extract_cart_id(new_cart)
            if new_cart_id:
                _store_cart_id(ctx, base_site_id, effective_user_id, new_cart_id)
            await ctx.report_progress(2, total=2, message="Cart created")
            return new_cart
        try:
            payload = await client.get_cart(base_site_id, effective_user_id, "current")
            cart_id_from_payload = _extract_cart_id(payload)
            if cart_id_from_payload:
                _store_cart_id(ctx, base_site_id, effective_user_id, cart_id_from_payload)
            await ctx.report_progress(2, total=2, message="Using existing cart")
            await audit_event(
                ctx,
                "cart.find_or_create",
                {"base_site_id": base_site_id, "user_id": effective_user_id, "cart_id": cart_id_from_payload},
            )
            return payload
        except OccApiError as error:
            if error.status_code == 404:
                await ctx.report_progress(1, total=2, message="Creating new cart")
                try:
                    new_cart = await client.create_cart(base_site_id, effective_user_id)
                except OccApiError as create_error:
                    await handle_occ_error(ctx, "cart.find_or_create", create_error)
                    raise
                new_cart_id = _extract_cart_id(new_cart)
                if new_cart_id:
                    _store_cart_id(ctx, base_site_id, effective_user_id, new_cart_id)
                await ctx.report_progress(2, total=2, message="Cart created")
                await audit_event(
                    ctx,
                    "cart.find_or_create",
                    {"base_site_id": base_site_id, "user_id": effective_user_id, "cart_id": new_cart_id},
                )
                return new_cart
            await handle_occ_error(ctx, "cart.find_or_create", error)
            raise

    @server.tool("cart.set_quantity", description="Set exact quantity for a product in cart.")
    async def cart_set_quantity(
        ctx: Context,
        product_code: Annotated[str, Field(description="Product code to update.")],
        quantity: Annotated[int, Field(description="New quantity (0 to remove from cart).", ge=0)] = 1,
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        cart_id: Annotated[str, Field(description="Cart identifier.")] = "current",
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
    ) -> JsonObject:
        """Set product to exact quantity. Adds product if missing, removes if qty=0."""
        await require_auth(ctx, "cart.set_quantity")
        await ctx.report_progress(0, total=3, message="Finding cart and product entry")
        client = occ_client_manager.get(ctx)

        # Get cart
        try:
            effective_user_id, effective_cart_id = _apply_impersonation(
                ctx, base_site_id, user_id, cart_id
            )
            resolved_cart_id = await _resolve_cart_id(
                ctx, client, base_site_id, effective_user_id, effective_cart_id
            )
            cart = await client.get_cart(base_site_id, effective_user_id, resolved_cart_id)
        except OccApiError as error:
            if error.status_code in {401, 404} and effective_user_id == "anonymous":
                _clear_cart_id(ctx, base_site_id, effective_user_id)
                await ctx.report_progress(1, total=3, message="Creating new cart")
                new_cart = await client.create_cart(base_site_id, effective_user_id)
                new_cart_id = new_cart.get("guid") or new_cart.get("code")
                if not new_cart_id:
                    raise ToolError("Created anonymous cart without a guid/code.")
                _store_cart_id(ctx, base_site_id, effective_user_id, new_cart_id)
                resolved_cart_id = new_cart_id
                cart = await client.get_cart(base_site_id, effective_user_id, resolved_cart_id)
            elif error.status_code == 404 and cart_id == "current":
                # No cart for authenticated user - create and continue
                await ctx.report_progress(1, total=3, message="Creating new cart")
                new_cart = await client.create_cart(base_site_id, effective_user_id)
                new_cart_id = new_cart.get("guid") or new_cart.get("code") or "current"
                resolved_cart_id = new_cart_id
                cart = await client.get_cart(base_site_id, effective_user_id, resolved_cart_id)
            else:
                await handle_occ_error(ctx, "cart.set_quantity", error)
                raise

        await ctx.report_progress(1, total=3, message="Finding product entry")

        # Find entry by product code
        entries = cart.get("entries", [])
        target_entry = None
        for entry in entries:
            entry_product = entry.get("product", {})
            if entry_product.get("code") == product_code:
                target_entry = entry
                break

        await ctx.report_progress(2, total=3, message="Updating cart")

        if target_entry:
            entry_number = str(target_entry.get("entryNumber"))
            if quantity == 0:
                await client.delete_cart_entry(base_site_id, effective_user_id, resolved_cart_id, entry_number)
            else:
                await client.update_cart_entry(
                    base_site_id, effective_user_id, resolved_cart_id, entry_number,
                    payload={"quantity": quantity}
                )
        else:
            if quantity > 0:
                await client.add_cart_entry(
                    base_site_id, effective_user_id, resolved_cart_id,
                    payload={"product": {"code": product_code}, "quantity": quantity}
                )

        result = await client.get_cart(base_site_id, effective_user_id, resolved_cart_id)
        resolved_cart_id = _extract_cart_id(result) or resolved_cart_id
        if resolved_cart_id != "current":
            _store_cart_id(ctx, base_site_id, effective_user_id, resolved_cart_id)
        await ctx.report_progress(3, total=3, message="Quantity updated")
        await audit_event(
            ctx,
            "cart.set_quantity",
            {
                "base_site_id": base_site_id,
                "user_id": effective_user_id,
                "cart_id": resolved_cart_id,
                "product_code": product_code,
                "quantity": quantity,
            },
        )
        return result

    @server.tool("cart.clear", description="Remove all items from cart while keeping the cart.")
    async def cart_clear(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        cart_id: Annotated[str, Field(description="Cart identifier.")] = "current",
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
    ) -> JsonObject:
        """Remove all entries from the cart, leaving an empty cart."""
        await require_auth(ctx, "cart.clear")
        await ctx.report_progress(0, total=2, message="Fetching cart")
        client = occ_client_manager.get(ctx)

        try:
            effective_user_id, effective_cart_id = _apply_impersonation(
                ctx, base_site_id, user_id, cart_id
            )
            resolved_cart_id = await _resolve_cart_id(
                ctx, client, base_site_id, effective_user_id, effective_cart_id
            )
            cart = await client.get_cart(base_site_id, effective_user_id, resolved_cart_id)
        except OccApiError as error:
            if error.status_code == 404 and cart_id == "current":
                # No cart - create empty one
                await ctx.report_progress(1, total=2, message="Creating empty cart")
                new_cart = await client.create_cart(base_site_id, effective_user_id)
                new_cart_id = _extract_cart_id(new_cart)
                if new_cart_id:
                    _store_cart_id(ctx, base_site_id, effective_user_id, new_cart_id)
                await ctx.report_progress(2, total=2, message="Done")
                return new_cart
            await handle_occ_error(ctx, "cart.clear", error)
            raise

        entries = cart.get("entries", [])
        if not entries:
            await ctx.report_progress(2, total=2, message="Cart already empty")
            return cart

        await ctx.report_progress(1, total=2, message=f"Clearing {len(entries)} item(s)")

        # Delete each entry
        entry_numbers = [str(e.get("entryNumber")) for e in entries if "entryNumber" in e]
        for entry_number in entry_numbers:
            try:
                await client.delete_cart_entry(base_site_id, effective_user_id, resolved_cart_id, entry_number)
            except OccApiError:
                # Continue on error - partial clear acceptable
                pass

        # Return final cart state
        result = await client.get_cart(base_site_id, effective_user_id, resolved_cart_id)
        resolved_cart_id = _extract_cart_id(result) or resolved_cart_id
        if resolved_cart_id != "current":
            _store_cart_id(ctx, base_site_id, effective_user_id, resolved_cart_id)
        await ctx.report_progress(2, total=2, message="Cart cleared")
        await audit_event(
            ctx,
            "cart.clear",
            {"base_site_id": base_site_id, "user_id": effective_user_id, "cart_id": resolved_cart_id},
        )
        return result
