"""Checkout-related OCC endpoints kept separate from cart CRUD."""

from __future__ import annotations

from typing import Any

from app.models import JsonObject
from app.settings import settings
from app.utils import coalesce_fields
from ._types import SupportsOccHttp


class CheckoutMixin:
    @staticmethod
    def _requires_client_credentials(user_id: str) -> bool:
        return user_id == "anonymous"

    async def set_cart_delivery_address(
        self: SupportsOccHttp,
        base_site_id: str,
        user_id: str,
        cart_id: str,
        address: dict[str, Any],
        *,
        fields: str | None = None,
    ) -> JsonObject:
        params = {"fields": coalesce_fields(fields, settings.occ_default_fields)}
        path = f"/{base_site_id}/users/{user_id}/carts/{cart_id}/addresses/delivery"
        return await self.post_json(
            path,
            params=params,
            json_data=address,
            authenticated=True,
            use_client_credentials=self._requires_client_credentials(user_id),
        )

    async def set_cart_delivery_mode(
        self: SupportsOccHttp,
        base_site_id: str,
        user_id: str,
        cart_id: str,
        mode_code: str,
        *,
        fields: str | None = None,
    ) -> JsonObject:
        params = {
            "deliveryModeId": mode_code,
            "fields": coalesce_fields(fields, settings.occ_default_fields),
        }
        path = f"/{base_site_id}/users/{user_id}/carts/{cart_id}/deliverymode"
        return await self.put_json(
            path,
            params=params,
            json_data={},
            authenticated=True,
            use_client_credentials=self._requires_client_credentials(user_id),
        )

    async def get_cart_delivery_modes(
        self: SupportsOccHttp,
        base_site_id: str,
        user_id: str,
        cart_id: str,
        *,
        fields: str | None = None,
    ) -> JsonObject:
        params = {"fields": coalesce_fields(fields, settings.occ_default_fields)}
        path = f"/{base_site_id}/users/{user_id}/carts/{cart_id}/deliverymodes"
        return await self.get_json(
            path,
            params=params,
            authenticated=True,
            use_client_credentials=self._requires_client_credentials(user_id),
        )

    async def set_cart_email(
        self: SupportsOccHttp,
        base_site_id: str,
        cart_id: str,
        email: str,
    ) -> JsonObject:
        params = {"email": email}
        path = f"/{base_site_id}/users/anonymous/carts/{cart_id}/email"
        return await self.put_json(
            path,
            params=params,
            json_data={},
            authenticated=True,
            use_client_credentials=True,
        )

    async def set_cart_email_v2(
        self: SupportsOccHttp,
        base_site_id: str,
        cart_id: str,
        email: str,
    ) -> JsonObject:
        path = f"/{base_site_id}/users/anonymous/carts/{cart_id}/setEmail"
        return await self.put_json(
            path,
            params={},
            json_data={"email": email},
            authenticated=True,
            use_client_credentials=True,
        )

    async def set_cart_payment_details(
        self: SupportsOccHttp,
        base_site_id: str,
        user_id: str,
        cart_id: str,
        payload: dict[str, Any],
        *,
        fields: str | None = None,
    ) -> JsonObject:
        params = {"fields": coalesce_fields(fields, settings.occ_default_fields)}
        path = f"/{base_site_id}/users/{user_id}/carts/{cart_id}/paymentdetails"
        return await self.post_json(
            path,
            params=params,
            json_data=payload,
            authenticated=True,
            use_client_credentials=self._requires_client_credentials(user_id),
        )

    async def place_order(
        self: SupportsOccHttp,
        base_site_id: str,
        user_id: str,
        cart_id: str,
        *,
        fields: str | None = None,
    ) -> JsonObject:
        params = {
            "cartId": cart_id,
            "fields": coalesce_fields(fields, settings.occ_default_fields),
        }
        path = f"/{base_site_id}/users/{user_id}/orders"
        return await self.post_json(
            path,
            params=params,
            json_data={},
            authenticated=True,
            use_client_credentials=self._requires_client_credentials(user_id),
        )
