"""ASM (Assisted Service Module) service for customer impersonation."""

from __future__ import annotations

import asyncio
from typing import Any

from app.models import JsonObject
from app.utils import OccApiError

from .base import BaseService


class AsmService(BaseService):
    """High-level service for ASM operations.

    Provides simplified customer search and impersonation, managing
    session state for acting on behalf of customers.
    """

    async def search_customer(
        self,
        email_or_name: str,
        *,
        base_site_id: str | None = None,
        page: int | None = None,
        page_size: int | None = None,
    ) -> list[dict[str, Any]]:
        """Search for customers by email or name."""
        site_id = self._resolve_base_site(base_site_id)

        try:
            result = await self.client.search_customers(
                base_site=site_id,
                page=page,
                page_size=page_size,
                payload={"query": email_or_name},
            )

            customers = result.get("results") or result.get("entries") or []
            return [
                {
                    "customerId": customer.get("customerId") or customer.get("uid"),
                    "name": customer.get("name")
                    or f"{customer.get('firstName', '')} {customer.get('lastName', '')}".strip(),
                    "email": customer.get("uid") or customer.get("email"),
                    "firstName": customer.get("firstName"),
                    "lastName": customer.get("lastName"),
                }
                for customer in customers
            ]
        except OccApiError as error:
            await self._handle_occ_error("search_customer", error)

    async def impersonate_customer(
        self,
        customer_id: str,
        *,
        base_site_id: str | None = None,
        customer_email: str | None = None,
    ) -> dict[str, Any]:
        """Impersonate a customer, optionally binding the current cart first."""
        site_id = self._resolve_base_site(base_site_id)

        try:
            message: str

            if self.session.has_cart():
                cart_id = self._require_cart()
                await self.client.bind_cart(
                    base_site=site_id,
                    cart_id=cart_id,
                    customer_id=customer_id,
                )
                bound_cart_id = await self._resolve_customer_cart_id(site_id, customer_id)
                if bound_cart_id:
                    self.session.set_cart(bound_cart_id)
                    message = f"Cart {cart_id} bound to customer {customer_id} as {bound_cart_id}"
                else:
                    self.session.clear_cart()
                    message = (
                        f"Cart {cart_id} bound to customer {customer_id}; "
                        "customer cart id could not be resolved"
                    )
            else:
                message = f"Now acting as customer {customer_id} (no cart to bind)"

            self.session.impersonate_customer(customer_id, email=customer_email)

            return {
                "status": "success",
                "message": message,
                "customerId": customer_id,
                "isImpersonating": True,
            }
        except OccApiError as error:
            await self._handle_occ_error("impersonate_customer", error)

    async def end_impersonation(self) -> dict[str, Any]:
        """End customer impersonation and return to anonymous mode."""
        await asyncio.sleep(0)

        if not self.session.is_impersonating:
            return {
                "status": "warning",
                "message": "Not currently impersonating any customer",
            }

        customer_id = self.session.current_user_id
        self.session.clear_impersonation()
        self.session.clear_cart()

        return {
            "status": "success",
            "message": f"Ended impersonation of customer {customer_id}",
            "isImpersonating": False,
        }

    async def get_customer360(
        self,
        user_id: str,
        query: dict[str, Any],
        *,
        base_site_id: str | None = None,
    ) -> JsonObject:
        """Get Customer 360 data for a specific user."""
        site_id = self._resolve_base_site(base_site_id)

        try:
            return await self.client.get_customer360(
                base_site_id=site_id,
                user_id=user_id,
                payload=query,
            )
        except OccApiError as error:
            await self._handle_occ_error("get_customer360", error)

    async def _resolve_customer_cart_id(
        self,
        base_site_id: str,
        customer_id: str,
    ) -> str | None:
        """Resolve the active customer cart id after ASM bind-cart."""
        customer360 = await self.client.get_customer360(
            base_site_id=base_site_id,
            user_id=customer_id,
            payload={"customer360Queries": [{"type": "c360Cart"}]},
        )
        cart_entries = customer360.get("value") or []
        if not isinstance(cart_entries, list):
            return None

        for entry in cart_entries:
            if not isinstance(entry, dict):
                continue
            cart = entry.get("cart")
            if isinstance(cart, dict):
                cart_id = cart.get("code") or cart.get("guid")
                if cart_id:
                    return str(cart_id)

        return None
