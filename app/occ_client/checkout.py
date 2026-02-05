"""Checkout-related OCC client mixin."""

from __future__ import annotations

from typing import Any

from app.models import JsonObject
from app.settings import settings
from app.utils import clean_params, coalesce_fields

from .base import SupportsOccHttp


class CheckoutMixin:
    async def create_delivery_address(
        self: SupportsOccHttp,
        base_site_id: str,
        user_id: str,
        cart_id: str,
        payload: dict[str, Any],
        *,
        fields: str | None = None,
    ) -> JsonObject:
        params = {"fields": coalesce_fields(fields, settings.occ_default_fields)}
        path = f"/{base_site_id}/users/{user_id}/carts/{cart_id}/addresses/delivery"
        return await self.post_json(path, params=params, json_data=payload or {})

    async def set_delivery_address(
        self: SupportsOccHttp,
        base_site_id: str,
        user_id: str,
        cart_id: str,
        address_id: str,
    ) -> JsonObject:
        params = {"addressId": address_id}
        path = f"/{base_site_id}/users/{user_id}/carts/{cart_id}/addresses/delivery"
        return await self.put_json(path, params=params, json_data=None)

    async def delete_delivery_address(
        self: SupportsOccHttp,
        base_site_id: str,
        user_id: str,
        cart_id: str,
    ) -> dict[str, Any]:
        path = f"/{base_site_id}/users/{user_id}/carts/{cart_id}/addresses/delivery"
        return await self.delete(path, params={}, expect_body=False)

    async def get_delivery_modes(
        self: SupportsOccHttp,
        base_site_id: str,
        user_id: str,
        cart_id: str,
        *,
        fields: str | None = None,
    ) -> JsonObject:
        params = {"fields": coalesce_fields(fields, settings.occ_default_fields)}
        path = f"/{base_site_id}/users/{user_id}/carts/{cart_id}/deliverymodes"
        return await self.get_json(path, params=params)

    async def set_delivery_mode(
        self: SupportsOccHttp,
        base_site_id: str,
        user_id: str,
        cart_id: str,
        delivery_mode_id: str,
    ) -> JsonObject:
        params = {"deliveryModeId": delivery_mode_id}
        path = f"/{base_site_id}/users/{user_id}/carts/{cart_id}/deliverymode"
        return await self.put_json(path, params=params, json_data=None)

    async def set_cart_email(
        self: SupportsOccHttp,
        base_site_id: str,
        user_id: str,
        cart_id: str,
        email: str,
    ) -> JsonObject:
        params = {"email": email}
        path = f"/{base_site_id}/users/{user_id}/carts/{cart_id}/email"
        return await self.put_json(path, params=params, json_data=None)

    async def validate_cart(
        self: SupportsOccHttp,
        base_site_id: str,
        user_id: str,
        cart_id: str,
        *,
        fields: str | None = None,
    ) -> JsonObject:
        params = {"fields": coalesce_fields(fields, settings.occ_default_fields)}
        path = f"/{base_site_id}/users/{user_id}/carts/{cart_id}/validate"
        return await self.post_json(path, params=params, json_data={})

    async def create_payment_details(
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
        return await self.post_json(path, params=params, json_data=payload or {})

    async def set_payment_details(
        self: SupportsOccHttp,
        base_site_id: str,
        user_id: str,
        cart_id: str,
        payment_details_id: str,
    ) -> JsonObject:
        params = {"paymentDetailsId": payment_details_id}
        path = f"/{base_site_id}/users/{user_id}/carts/{cart_id}/paymentdetails"
        return await self.put_json(path, params=params, json_data=None)

    async def set_payment_type(
        self: SupportsOccHttp,
        base_site_id: str,
        user_id: str,
        cart_id: str,
        payment_type: str,
        *,
        purchase_order_number: str | None = None,
        fields: str | None = None,
    ) -> JsonObject:
        params = clean_params(
            {
                "paymentType": payment_type,
                "purchaseOrderNumber": purchase_order_number,
                "fields": coalesce_fields(fields, settings.occ_default_fields),
            }
        )
        path = f"/{base_site_id}/users/{user_id}/carts/{cart_id}/paymenttype"
        return await self.put_json(path, params=params, json_data=None)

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
        return await self.post_json(path, params=params, json_data=None)
