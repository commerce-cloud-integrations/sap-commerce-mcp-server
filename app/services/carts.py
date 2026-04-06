"""Cart service for high-level cart operations."""

from __future__ import annotations

from app.models import JsonObject
from app.utils import OccApiError

from .base import BaseService


class CartService(BaseService):
    """High-level service for cart operations.

    Provides simplified cart management, hiding OCC complexity and managing
    cart state across the session.
    """

    async def add_to_cart(
        self,
        product_code: str,
        quantity: int = 1,
        *,
        base_site_id: str | None = None,
    ) -> JsonObject:
        """Add a product to the current cart.

        If no cart exists in the session, a new cart will be created automatically.
        The cart ID is stored in the session for subsequent operations.

        Args:
            product_code: The product code to add.
            quantity: The quantity to add (default: 1).
            base_site_id: Optional base site ID. Uses session default if not provided.

        Returns:
            The updated cart details.

        Raises:
            OccApiError: If the operation fails.
            ValueError: If base_site_id is not provided and not in session.
        """
        site_id = self._resolve_base_site(base_site_id)

        # Get or create cart
        if not self.session.has_cart():
            # Create a new cart
            cart = await self._ensure_cart(site_id)
            cart_id = self._extract_cart_id(cart)
            self.session.set_cart(cart_id)
        else:
            cart_id = self._require_cart()

        # Add product to cart
        try:
            entry_payload = {
                "product": {"code": product_code},
                "quantity": quantity,
            }

            updated_cart = await self.client.add_cart_entry(
                base_site_id=site_id,
                user_id=self.session.current_user_id,
                cart_id=cart_id,
                payload=entry_payload,
            )
            return updated_cart
        except OccApiError as error:
            await self._handle_occ_error("add_to_cart", error)

    async def get_cart(
        self,
        *,
        base_site_id: str | None = None,
    ) -> JsonObject:
        """Get the current cart from the session.

        Args:
            base_site_id: Optional base site ID. Uses session default if not provided.

        Returns:
            The current cart details.

        Raises:
            ValueError: If no cart exists in the session.
            OccApiError: If the cart cannot be retrieved.
        """
        site_id = self._resolve_base_site(base_site_id)

        cart_id = self._require_cart()

        try:
            cart = await self.client.get_cart(
                base_site_id=site_id,
                user_id=self.session.current_user_id,
                cart_id=cart_id,
            )
            return cart
        except OccApiError as error:
            await self._handle_occ_error("get_cart", error)

    async def update_cart_entry(
        self,
        entry_number: int,
        quantity: int,
        *,
        base_site_id: str | None = None,
    ) -> JsonObject:
        """Update the quantity of a cart entry.

        Args:
            entry_number: The entry number to update.
            quantity: The new quantity (set to 0 to remove).
            base_site_id: Optional base site ID. Uses session default if not provided.

        Returns:
            The updated cart details.

        Raises:
            ValueError: If no cart exists in the session.
            OccApiError: If the update fails.
        """
        site_id = self._resolve_base_site(base_site_id)

        cart_id = self._require_cart()

        try:
            # If quantity is 0, delete the entry
            if quantity == 0:
                await self.client.delete_cart_entry(
                    base_site_id=site_id,
                    user_id=self.session.current_user_id,
                    cart_id=cart_id,
                    entry_number=str(entry_number),
                )
                # Return the updated cart
                return await self.get_cart(base_site_id=site_id)
            else:
                # Update the entry quantity
                entry_payload = {"quantity": quantity}
                updated_cart = await self.client.update_cart_entry(
                    base_site_id=site_id,
                    user_id=self.session.current_user_id,
                    cart_id=cart_id,
                    entry_number=str(entry_number),
                    payload=entry_payload,
                )
                return updated_cart
        except OccApiError as error:
            await self._handle_occ_error("update_cart_entry", error)

    async def remove_from_cart(
        self,
        entry_number: int,
        *,
        base_site_id: str | None = None,
    ) -> JsonObject:
        """Remove an item from the cart.

        Args:
            entry_number: The entry number to remove.
            base_site_id: Optional base site ID. Uses session default if not provided.

        Returns:
            The updated cart details.

        Raises:
            ValueError: If no cart exists in the session.
            OccApiError: If the removal fails.
        """
        # This is a convenience wrapper around update_cart_entry with quantity=0
        return await self.update_cart_entry(
            entry_number=entry_number,
            quantity=0,
            base_site_id=base_site_id,
        )

    async def clear_cart(
        self,
        *,
        base_site_id: str | None = None,
    ) -> dict[str, str]:
        """Clear the current cart from the session and optionally delete it.

        Args:
            base_site_id: Optional base site ID. Uses session default if not provided.

        Returns:
            A status message.

        Raises:
            ValueError: If no cart exists in the session.
            OccApiError: If the deletion fails.
        """
        site_id = self._resolve_base_site(base_site_id)

        cart_id = self._require_cart()

        try:
            await self.client.delete_cart(
                base_site_id=site_id,
                user_id=self.session.current_user_id,
                cart_id=cart_id,
            )
            self.session.clear_cart()
            return {"status": "success", "message": "Cart cleared"}
        except OccApiError as error:
            await self._handle_occ_error("clear_cart", error)

    # === Private Helper Methods ===

    async def _ensure_cart(self, base_site_id: str) -> JsonObject:
        """Ensure a cart exists for the current user, creating one if needed.

        Args:
            base_site_id: The base site identifier.

        Returns:
            The cart object.

        Raises:
            OccApiError: If cart creation fails.
        """
        try:
            cart = await self.client.create_cart(
                base_site_id=base_site_id,
                user_id=self.session.current_user_id,
            )
            return cart
        except OccApiError as error:
            await self._handle_occ_error("create_cart", error)

    def _extract_cart_id(self, cart: JsonObject) -> str:
        """Extract the cart ID from a cart response.

        For anonymous carts, this is the 'guid' field.
        For customer carts, this is the 'code' field.

        Args:
            cart: The cart object from OCC.

        Returns:
            The cart identifier.

        Raises:
            ValueError: If neither guid nor code is found.
        """
        # Try guid first (anonymous carts)
        cart_id = cart.get("guid") or cart.get("code")
        if not cart_id:
            raise ValueError("Cart response missing both 'guid' and 'code' fields")
        return str(cart_id)
