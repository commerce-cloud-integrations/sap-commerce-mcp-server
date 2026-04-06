"""Checkout service for high-level order placement operations."""

from __future__ import annotations

from typing import Any

from app.models import JsonObject
from app.utils import OccApiError

from ._guest_checkout import build_guest_payment_payload
from .base import BaseService


class CheckoutService(BaseService):
    """High-level service for checkout and order operations.

    Provides simplified checkout flow management, including address,
    delivery mode, and order placement.
    """

    async def set_delivery_address(
        self,
        address: dict[str, Any],
        *,
        base_site_id: str | None = None,
    ) -> JsonObject:
        """Set the delivery address for the current cart.

        Args:
            address: Address details (firstName, lastName, line1, city, postalCode, country, etc.).
            base_site_id: Optional base site ID. Uses session default if not provided.

        Returns:
            The updated cart with delivery address.

        Raises:
            ValueError: If no cart exists in the session.
            OccApiError: If the operation fails.
        """
        site_id = self._resolve_base_site(base_site_id)

        cart_id = self._require_cart()

        try:
            # Create and assign delivery address to cart
            cart = await self.client.set_cart_delivery_address(
                base_site_id=site_id,
                user_id=self.session.current_user_id,
                cart_id=cart_id,
                address=address,
            )
            return cart
        except OccApiError as error:
            await self._handle_occ_error("set_delivery_address", error)

    async def set_delivery_mode(
        self,
        mode_code: str,
        *,
        base_site_id: str | None = None,
    ) -> JsonObject:
        """Set the delivery mode for the current cart.

        Args:
            mode_code: Delivery mode code (e.g., "standard", "express").
            base_site_id: Optional base site ID. Uses session default if not provided.

        Returns:
            The updated cart with delivery mode.

        Raises:
            ValueError: If no cart exists in the session.
            OccApiError: If the operation fails.
        """
        site_id = self._resolve_base_site(base_site_id)

        cart_id = self._require_cart()

        try:
            cart = await self.client.set_cart_delivery_mode(
                base_site_id=site_id,
                user_id=self.session.current_user_id,
                cart_id=cart_id,
                mode_code=mode_code,
            )
            return cart
        except OccApiError as error:
            await self._handle_occ_error("set_delivery_mode", error)

    async def get_delivery_modes(
        self,
        *,
        base_site_id: str | None = None,
    ) -> JsonObject:
        """Get available delivery modes for the current cart.

        Args:
            base_site_id: Optional base site ID. Uses session default if not provided.

        Returns:
            List of available delivery modes.

        Raises:
            ValueError: If no cart exists in the session.
            OccApiError: If the operation fails.
        """
        site_id = self._resolve_base_site(base_site_id)

        cart_id = self._require_cart()

        try:
            modes = await self.client.get_cart_delivery_modes(
                base_site_id=site_id,
                user_id=self.session.current_user_id,
                cart_id=cart_id,
            )
            return modes
        except OccApiError as error:
            await self._handle_occ_error("get_delivery_modes", error)

    async def set_guest_email(
        self,
        email: str,
        *,
        base_site_id: str | None = None,
    ) -> JsonObject:
        """Set the email for guest checkout.

        This is required for anonymous (guest) checkouts.

        Args:
            email: Customer email address.
            base_site_id: Optional base site ID. Uses session default if not provided.

        Returns:
            The updated cart with email.

        Raises:
            ValueError: If no cart exists or if not in anonymous mode.
            OccApiError: If the operation fails.
        """
        site_id = self._resolve_base_site(base_site_id)

        cart_id = self._require_cart()

        # Only allow setting email for anonymous users
        if not self.session.is_anonymous():
            raise ValueError(
                "Cannot set guest email for authenticated users. "
                "Email is already associated with the customer account."
            )

        try:
            try:
                cart = await self.client.set_cart_email_v2(
                    base_site_id=site_id,
                    cart_id=cart_id,
                    email=email,
                )
            except OccApiError:
                cart = await self.client.set_cart_email(
                    base_site_id=site_id,
                    cart_id=cart_id,
                    email=email,
                )
            return cart
        except OccApiError as error:
            await self._handle_occ_error("set_guest_email", error)

    async def place_order(
        self,
        *,
        base_site_id: str | None = None,
        payment_token: str | None = None,
    ) -> JsonObject:
        """Place an order from the current cart.

        This finalizes the checkout process and creates an order.

        Args:
            base_site_id: Optional base site ID. Uses session default if not provided.
            payment_token: Optional payment token (for future Stripe integration).

        Returns:
            Order confirmation with order code and details.

        Raises:
            ValueError: If no cart exists or required checkout steps are missing.
            OccApiError: If the order placement fails.
        """
        site_id = self._resolve_base_site(base_site_id)

        cart_id = self._require_cart()

        try:
            if self.session.is_anonymous():
                await self._ensure_guest_payment_details(site_id, cart_id)

            # `payment_token` is intentionally reserved for a future payment integration.
            # Today the checkout flow relies on the existing cart payment details.
            _ = payment_token

            order = await self.client.place_order(
                base_site_id=site_id,
                user_id=self.session.current_user_id,
                cart_id=cart_id,
            )

            # Clear cart from session after successful order placement
            self.session.clear_cart()

            return order
        except OccApiError as error:
            await self._handle_occ_error("place_order", error)

    async def _ensure_guest_payment_details(self, base_site_id: str, cart_id: str) -> None:
        """Attach a test-friendly payment payload for anonymous checkout when missing."""
        cart = await self.client.get_cart(
            base_site_id=base_site_id,
            user_id="anonymous",
            cart_id=cart_id,
            authenticated=False,
        )
        await self.client.set_cart_payment_details(
            base_site_id=base_site_id,
            user_id="anonymous",
            cart_id=cart_id,
            payload=build_guest_payment_payload(cart),
        )
