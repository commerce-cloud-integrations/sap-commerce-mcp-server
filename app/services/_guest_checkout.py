"""Helpers for anonymous/guest checkout preparation."""

from __future__ import annotations

from typing import Any

from app.models import JsonObject


def build_guest_payment_payload(cart: JsonObject) -> dict[str, Any]:
    """Build a test-friendly guest payment payload from the current cart state."""
    delivery_address = cart.get("deliveryAddress") or {}
    billing_address = {
        "titleCode": delivery_address.get("titleCode") or "mr",
        "firstName": delivery_address.get("firstName") or "Guest",
        "lastName": delivery_address.get("lastName") or "Customer",
        "line1": delivery_address.get("line1") or "123 Main St",
        "line2": delivery_address.get("line2") or "",
        "postalCode": delivery_address.get("postalCode") or "12345",
        "phone": delivery_address.get("phone") or "11123234545",
        "town": delivery_address.get("town") or "somecity",
        "country": delivery_address.get("country") or {"isocode": "US"},
        "region": delivery_address.get("region") or {"isocode": "US-NY"},
    }
    email = (
        delivery_address.get("email")
        or cart.get("guestEmail")
        or cart.get("user", {}).get("uid")
        or "guest@example.com"
    )
    return {
        "accountHolderName": f"{billing_address['firstName']} {billing_address['lastName']}".strip(),
        "cardNumber": "4111111111111111",
        "cardType": {"code": "visa"},
        "expiryMonth": "01",
        "expiryYear": "2117",
        "defaultPayment": True,
        "saved": True,
        "billingAddress": {
            **billing_address,
            "email": email,
        },
    }
