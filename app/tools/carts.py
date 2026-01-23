"""FastMCP tools for cart and cart entry operations."""

from __future__ import annotations

from typing import Annotated, Any

from fastmcp import Context, FastMCP
from pydantic import Field

from app.models import JsonObject
from app.occ_client import occ_client
from app.settings import settings
from app.utils import OccApiError

from .common import handle_occ_error


def register(server: FastMCP) -> None:
    """Register cart-related tools with the FastMCP server."""

    @server.tool("carts.list", description="List carts for a user (defaults to anonymous).")
    async def carts_list(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
        current_page: Annotated[int | None, Field(ge=0)] = None,
        page_size: Annotated[int | None, Field(ge=1)] = None,
        sort: Annotated[str | None, Field(description="Optional sort key." )] = None,
        saved_carts_only: Annotated[bool | None, Field(description="Return only saved carts.")] = None,
        fields: Annotated[str | None, Field(description="Fields selector.")] = None,
    ) -> JsonObject:
        await ctx.report_progress(0, total=1, message="Fetching carts")
        try:
            payload = await occ_client.get_carts(
                base_site_id,
                user_id,
                current_page=current_page,
                page_size=page_size,
                sort=sort,
                saved_carts_only=saved_carts_only,
                fields=fields,
            )
        except OccApiError as error:
            await handle_occ_error(ctx, "carts.list", error)
        await ctx.report_progress(1, total=1, message="Retrieved carts")
        return payload

    @server.tool("carts.create", description="Create or restore a cart.")
    async def carts_create(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
        fields: Annotated[str | None, Field(description="Fields selector.")] = None,
        old_cart_id: Annotated[str | None, Field(description="Optional cart to restore.")] = None,
        to_merge_cart_guid: Annotated[str | None, Field(description="Cart GUID to merge.")] = None,
        to_merge_cart_id: Annotated[str | None, Field(description="Cart ID to merge.")] = None,
        cart: Annotated[dict[str, Any] | None, Field(description="Cart payload (CartWsDTO).")] = None,
    ) -> JsonObject:
        await ctx.report_progress(0, total=1, message="Creating cart")
        try:
            payload = await occ_client.create_cart(
                base_site_id,
                user_id,
                fields=fields,
                old_cart_id=old_cart_id,
                to_merge_cart_guid=to_merge_cart_guid,
                to_merge_cart_id=to_merge_cart_id,
                payload=cart,
            )
        except OccApiError as error:
            await handle_occ_error(ctx, "carts.create", error)
        await ctx.report_progress(1, total=1, message="Cart ready")
        return payload

    @server.tool("carts.get", description="Fetch a cart by ID.")
    async def carts_get(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        cart_id: Annotated[str, Field(description="Cart identifier.")] = "current",
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
        fields: Annotated[str | None, Field(description="Fields selector.")] = None,
    ) -> JsonObject:
        await ctx.report_progress(0, total=1, message="Fetching cart")
        try:
            payload = await occ_client.get_cart(
                base_site_id,
                user_id,
                cart_id,
                fields=fields,
            )
        except OccApiError as error:
            await handle_occ_error(ctx, "carts.get", error)
        await ctx.report_progress(1, total=1, message="Cart retrieved")
        return payload

    @server.tool("carts.delete", description="Delete a cart.")
    async def carts_delete(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        cart_id: Annotated[str, Field(description="Cart identifier.")] = "current",
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
    ) -> dict[str, Any]:
        await ctx.report_progress(0, total=1, message="Deleting cart")
        try:
            metadata = await occ_client.delete_cart(base_site_id, user_id, cart_id)
        except OccApiError as error:
            await handle_occ_error(ctx, "carts.delete", error)
        await ctx.report_progress(1, total=1, message="Cart deleted")
        return metadata

    @server.tool("cartEntries.list", description="List entries in a cart.")
    async def cart_entries_list(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        cart_id: Annotated[str, Field(description="Cart identifier.")] = "current",
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
        fields: Annotated[str | None, Field(description="Fields selector.")] = None,
    ) -> JsonObject:
        await ctx.report_progress(0, total=1, message="Fetching cart entries")
        try:
            payload = await occ_client.get_cart_entries(
                base_site_id,
                user_id,
                cart_id,
                fields=fields,
            )
        except OccApiError as error:
            await handle_occ_error(ctx, "cartEntries.list", error)
        await ctx.report_progress(1, total=1, message="Entries retrieved")
        return payload

    @server.tool("cartEntries.add", description="Add a product to a cart.")
    async def cart_entries_add(
        ctx: Context,
        entry: Annotated[dict[str, Any], Field(description="OrderEntry payload." )],
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        cart_id: Annotated[str, Field(description="Cart identifier.")] = "current",
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
        fields: Annotated[str | None, Field(description="Fields selector.")] = None,
    ) -> JsonObject:
        await ctx.report_progress(0, total=1, message="Adding cart entry")
        try:
            payload = await occ_client.add_cart_entry(
                base_site_id,
                user_id,
                cart_id,
                fields=fields,
                payload=entry,
            )
        except OccApiError as error:
            await handle_occ_error(ctx, "cartEntries.add", error)
        await ctx.report_progress(1, total=1, message="Entry added")
        return payload

    @server.tool("cartEntries.get", description="Get details of a cart entry.")
    async def cart_entries_get(
        ctx: Context,
        entry_number: Annotated[str, Field(description="Entry number.")],
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        cart_id: Annotated[str, Field(description="Cart identifier.")] = "current",
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
        fields: Annotated[str | None, Field(description="Fields selector.")] = None,
    ) -> JsonObject:
        await ctx.report_progress(0, total=1, message="Fetching cart entry")
        try:
            payload = await occ_client.get_cart_entry(
                base_site_id,
                user_id,
                cart_id,
                entry_number,
                fields=fields,
            )
        except OccApiError as error:
            await handle_occ_error(ctx, "cartEntries.get", error)
        await ctx.report_progress(1, total=1, message="Entry retrieved")
        return payload

    @server.tool("cartEntries.update", description="Update a cart entry via PUT.")
    async def cart_entries_update(
        ctx: Context,
        entry_number: Annotated[str, Field(description="Entry number.")],
        entry: Annotated[dict[str, Any], Field(description="OrderEntry payload.")],
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        cart_id: Annotated[str, Field(description="Cart identifier.")] = "current",
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
        fields: Annotated[str | None, Field(description="Fields selector.")] = None,
    ) -> JsonObject:
        await ctx.report_progress(0, total=1, message="Updating cart entry")
        try:
            payload = await occ_client.update_cart_entry(
                base_site_id,
                user_id,
                cart_id,
                entry_number,
                fields=fields,
                payload=entry,
            )
        except OccApiError as error:
            await handle_occ_error(ctx, "cartEntries.update", error)
        await ctx.report_progress(1, total=1, message="Entry updated")
        return payload

    @server.tool("cartEntries.patch", description="Patch a cart entry via PATCH.")
    async def cart_entries_patch(
        ctx: Context,
        entry_number: Annotated[str, Field(description="Entry number.")],
        entry: Annotated[dict[str, Any], Field(description="Partial OrderEntry payload.")],
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        cart_id: Annotated[str, Field(description="Cart identifier.")] = "current",
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
        fields: Annotated[str | None, Field(description="Fields selector.")] = None,
    ) -> JsonObject:
        await ctx.report_progress(0, total=1, message="Patching cart entry")
        try:
            payload = await occ_client.patch_cart_entry(
                base_site_id,
                user_id,
                cart_id,
                entry_number,
                fields=fields,
                payload=entry,
            )
        except OccApiError as error:
            await handle_occ_error(ctx, "cartEntries.patch", error)
        await ctx.report_progress(1, total=1, message="Entry patched")
        return payload

    @server.tool("cartEntries.delete", description="Delete a cart entry.")
    async def cart_entries_delete(
        ctx: Context,
        entry_number: Annotated[str, Field(description="Entry number.")],
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        cart_id: Annotated[str, Field(description="Cart identifier.")] = "current",
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
    ) -> dict[str, Any]:
        await ctx.report_progress(0, total=1, message="Deleting cart entry")
        try:
            metadata = await occ_client.delete_cart_entry(
                base_site_id,
                user_id,
                cart_id,
                entry_number,
            )
        except OccApiError as error:
            await handle_occ_error(ctx, "cartEntries.delete", error)
        await ctx.report_progress(1, total=1, message="Entry deleted")
        return metadata

    @server.tool("cart.get", description="Get the current cart with entries and totals.")
    async def cart_get(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        cart_id: Annotated[str, Field(description="Cart identifier.")] = "current",
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
    ) -> JsonObject:
        await ctx.report_progress(0, total=1, message="Fetching cart")
        try:
            payload = await occ_client.get_cart(
                base_site_id,
                user_id,
                cart_id,
            )
        except OccApiError as error:
            await handle_occ_error(ctx, "cart.get", error)
        await ctx.report_progress(1, total=1, message="Cart retrieved")
        return payload

    @server.tool("cart.create", description="Create a new empty cart.")
    async def cart_create(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
    ) -> JsonObject:
        await ctx.report_progress(0, total=1, message="Creating cart")
        try:
            payload = await occ_client.create_cart(
                base_site_id,
                user_id,
            )
        except OccApiError as error:
            await handle_occ_error(ctx, "cart.create", error)
        await ctx.report_progress(1, total=1, message="Cart created")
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
        await ctx.report_progress(0, total=2, message="Adding item to cart")
        try:
            payload = await occ_client.add_cart_entry(
                base_site_id,
                user_id,
                cart_id,
                payload={"product": {"code": product_code}, "quantity": quantity},
            )
        except OccApiError as error:
            # Auto-create cart if 404 on "current" cart
            if error.status_code == 404 and cart_id == "current":
                await ctx.report_progress(1, total=2, message="No cart found, creating one...")
                try:
                    new_cart = await occ_client.create_cart(base_site_id, user_id)
                    new_cart_id = new_cart.get("guid") or new_cart.get("code")
                    if new_cart_id:
                        payload = await occ_client.add_cart_entry(
                            base_site_id,
                            user_id,
                            new_cart_id,
                            payload={"product": {"code": product_code}, "quantity": quantity},
                        )
                except OccApiError as create_error:
                    await handle_occ_error(ctx, "cart.add_item", create_error)
                    raise
            else:
                await handle_occ_error(ctx, "cart.add_item", error)
                raise
        await ctx.report_progress(2, total=2, message="Item added to cart")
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
        await ctx.report_progress(0, total=1, message="Updating cart entry")
        try:
            if quantity == 0:
                # Delete the entry and fetch updated cart
                await occ_client.delete_cart_entry(
                    base_site_id,
                    user_id,
                    cart_id,
                    str(entry_number),
                )
                payload = await occ_client.get_cart(base_site_id, user_id, cart_id)
            else:
                # Update the entry quantity
                payload = await occ_client.update_cart_entry(
                    base_site_id,
                    user_id,
                    cart_id,
                    str(entry_number),
                    payload={"quantity": quantity},
                )
        except OccApiError as error:
            await handle_occ_error(ctx, "cart.update_item", error)
            raise
        await ctx.report_progress(1, total=1, message="Entry updated")
        return payload

    @server.tool("cart.delete", description="Delete the entire cart.")
    async def cart_delete(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        cart_id: Annotated[str, Field(description="Cart identifier (defaults to 'current').")] = "current",
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
    ) -> dict[str, Any]:
        await ctx.report_progress(0, total=1, message="Deleting cart")
        try:
            metadata = await occ_client.delete_cart(base_site_id, user_id, cart_id)
        except OccApiError as error:
            await handle_occ_error(ctx, "cart.delete", error)
            raise
        await ctx.report_progress(1, total=1, message="Cart deleted")
        return metadata

    @server.tool("cart.find_or_create", description="Get existing cart or create a new one.")
    async def cart_find_or_create(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
    ) -> JsonObject:
        """Return the current cart if it exists, otherwise create a new cart."""
        await ctx.report_progress(0, total=2, message="Checking for existing cart")
        try:
            payload = await occ_client.get_cart(base_site_id, user_id, "current")
            await ctx.report_progress(2, total=2, message="Using existing cart")
            return payload
        except OccApiError as error:
            if error.status_code == 404:
                await ctx.report_progress(1, total=2, message="Creating new cart")
                new_cart = await occ_client.create_cart(base_site_id, user_id)
                await ctx.report_progress(2, total=2, message="Cart created")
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
        await ctx.report_progress(0, total=3, message="Finding cart and product entry")

        # Get cart
        try:
            cart = await occ_client.get_cart(base_site_id, user_id, cart_id)
        except OccApiError as error:
            if error.status_code == 404 and cart_id == "current":
                # No cart - create and add product if quantity > 0
                await ctx.report_progress(1, total=3, message="Creating new cart")
                new_cart = await occ_client.create_cart(base_site_id, user_id)
                if quantity > 0:
                    await ctx.report_progress(2, total=3, message="Adding product")
                    new_cart_id = new_cart.get("guid") or new_cart.get("code")
                    return await occ_client.add_cart_entry(
                        base_site_id, user_id, new_cart_id,
                        payload={"product": {"code": product_code}, "quantity": quantity}
                    )
                await ctx.report_progress(3, total=3, message="Done")
                return new_cart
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
                await occ_client.delete_cart_entry(base_site_id, user_id, cart_id, entry_number)
                result = await occ_client.get_cart(base_site_id, user_id, cart_id)
            else:
                result = await occ_client.update_cart_entry(
                    base_site_id, user_id, cart_id, entry_number,
                    payload={"quantity": quantity}
                )
        else:
            if quantity == 0:
                result = cart  # Product not in cart, nothing to do
            else:
                result = await occ_client.add_cart_entry(
                    base_site_id, user_id, cart_id,
                    payload={"product": {"code": product_code}, "quantity": quantity}
                )

        await ctx.report_progress(3, total=3, message="Quantity updated")
        return result

    @server.tool("cart.clear", description="Remove all items from cart while keeping the cart.")
    async def cart_clear(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        cart_id: Annotated[str, Field(description="Cart identifier.")] = "current",
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
    ) -> JsonObject:
        """Remove all entries from the cart, leaving an empty cart."""
        await ctx.report_progress(0, total=2, message="Fetching cart")

        try:
            cart = await occ_client.get_cart(base_site_id, user_id, cart_id)
        except OccApiError as error:
            if error.status_code == 404 and cart_id == "current":
                # No cart - create empty one
                await ctx.report_progress(1, total=2, message="Creating empty cart")
                new_cart = await occ_client.create_cart(base_site_id, user_id)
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
                await occ_client.delete_cart_entry(base_site_id, user_id, cart_id, entry_number)
            except OccApiError:
                # Continue on error - partial clear acceptable
                pass

        # Return final cart state
        result = await occ_client.get_cart(base_site_id, user_id, cart_id)
        await ctx.report_progress(2, total=2, message="Cart cleared")
        return result
