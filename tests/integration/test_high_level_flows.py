"""Live end-to-end coverage for the high-level MCP tool surface."""

from __future__ import annotations

import time

import pytest
from fastmcp.client import Client
from fastmcp.exceptions import ToolError

from app.server import mcp
from .integration_utils import (
    configure_asm_agent,
    gather_product_context,
    reset_occ_client,
    structured,
)

ADDRESS = {
    "firstName": "Guest",
    "lastName": "User",
    "line1": "123 Main St",
    "town": "London",
    "postalCode": "SW1A1AA",
    "country": {"isocode": "GB"},
}


async def add_first_in_stock_product(client: Client, *, base_site_id: str) -> tuple[str, dict]:
    """Return the first product that can actually be added to cart."""
    context = await gather_product_context(client, base_site_id, product_page_size=8)
    products = context["products"]

    last_error: Exception | None = None
    for product in products:
        product_code = product["code"]
        try:
            add_result = await client.call_tool(
                "add_to_cart",
                {
                    "product_code": product_code,
                    "quantity": 1,
                    "base_site_id": base_site_id,
                },
            )
            return product_code, structured(add_result)
        except ToolError as error:
            last_error = error
            if "noStock" not in str(error):
                raise

    raise AssertionError(f"No in-stock product found in search results: {last_error}")


@pytest.mark.asyncio
@pytest.mark.live
async def test_high_level_guest_checkout_flow() -> None:
    """Exercise the full anonymous high-level checkout flow through MCP."""
    reset_occ_client()
    async with Client(mcp) as client:
        context = await gather_product_context(client, "apparel-uk", product_page_size=8)
        search_query = context["products"][0]["code"]
        search_result = await client.call_tool(
            "search_products",
            {
                "query": search_query,
                "base_site_id": "apparel-uk",
                "page_size": 8,
                "current_page": 0,
            },
        )
        search_payload = structured(search_result)
        assert "products" in search_payload, "Expected search_products payload"
        product_code, add_payload = await add_first_in_stock_product(
            client,
            base_site_id="apparel-uk",
        )

        product_result = await client.call_tool(
            "get_product",
            {"product_code": product_code, "base_site_id": "apparel-uk"},
        )
        product_payload = structured(product_result)
        assert product_payload.get("code") == product_code
        stock_level = product_payload.get("stock", {}).get("stockLevel")
        try:
            stock_level = int(stock_level) if stock_level is not None else None
        except (TypeError, ValueError):
            stock_level = None
        increase_quantity = 2 if (stock_level or 1) >= 2 else 1

        assert add_payload.get("statusCode") == "success"

        session_before = await client.call_tool("get_session_status", {})
        session_before_payload = structured(session_before)
        assert session_before_payload.get("current_user_id") == "anonymous"
        assert session_before_payload.get("current_cart_id")

        cart_result = await client.call_tool("get_cart", {"base_site_id": "apparel-uk"})
        cart_payload = structured(cart_result)
        assert cart_payload.get("guid"), "Expected anonymous cart GUID"
        assert cart_payload.get("totalItems") == 1

        update_two = await client.call_tool(
            "update_cart_entry",
            {
                "entry_number": 0,
                "quantity": increase_quantity,
                "base_site_id": "apparel-uk",
            },
        )
        assert structured(update_two).get("statusCode") == "success"

        update_one = await client.call_tool(
            "update_cart_entry",
            {"entry_number": 0, "quantity": 1, "base_site_id": "apparel-uk"},
        )
        assert structured(update_one).get("statusCode") == "success"

        guest_email = await client.call_tool(
            "set_guest_email",
            {"email": f"guest-{int(time.time())}@example.com", "base_site_id": "apparel-uk"},
        )
        assert structured(guest_email) == {}, "Expected set_guest_email to succeed without body"

        delivery_address = await client.call_tool(
            "set_delivery_address",
            {"address": ADDRESS, "base_site_id": "apparel-uk"},
        )
        assert structured(delivery_address).get("postalCode") == ADDRESS["postalCode"]

        modes_result = await client.call_tool(
            "get_delivery_modes",
            {"base_site_id": "apparel-uk"},
        )
        modes_payload = structured(modes_result)
        assert modes_payload.get("deliveryModes"), "Expected delivery modes"
        mode_code = modes_payload["deliveryModes"][0]["code"]

        set_mode = await client.call_tool(
            "set_delivery_mode",
            {"mode_code": mode_code, "base_site_id": "apparel-uk"},
        )
        assert structured(set_mode) == {}, "Expected set_delivery_mode to succeed without body"

        order_result = await client.call_tool(
            "place_order",
            {"base_site_id": "apparel-uk"},
        )
        order_payload = structured(order_result)
        assert order_payload.get("code"), "Expected order confirmation code"

        session_after = await client.call_tool("get_session_status", {})
        session_after_payload = structured(session_after)
        assert session_after_payload.get("current_cart_id") is None


@pytest.mark.asyncio
@pytest.mark.live
async def test_high_level_cart_cleanup_and_asm_flow(monkeypatch) -> None:
    """Cover cart cleanup plus the ASM search/bind/end-impersonation tool flow."""
    configure_asm_agent(monkeypatch)
    async with Client(mcp) as client:
        context = await gather_product_context(client, "apparel-uk", product_page_size=8)
        search_query = context["products"][0]["code"]
        product_search = await client.call_tool(
            "search_products",
            {
                "query": search_query,
                "base_site_id": "apparel-uk",
                "page_size": 8,
                "current_page": 0,
            },
        )
        assert "products" in structured(product_search), "Expected search_products payload"
        product_code, add_payload = await add_first_in_stock_product(
            client,
            base_site_id="apparel-uk",
        )
        assert add_payload.get("statusCode") == "success"

        removed = await client.call_tool(
            "remove_from_cart",
            {"entry_number": 0, "base_site_id": "apparel-uk"},
        )
        removed_payload = structured(removed)
        assert removed_payload.get("totalItems") in {0, None}

        add_again = await client.call_tool(
            "add_to_cart",
            {"product_code": product_code, "quantity": 1, "base_site_id": "apparel-uk"},
        )
        assert structured(add_again).get("statusCode") == "success"

        cleared = await client.call_tool("clear_cart", {"base_site_id": "apparel-uk"})
        assert structured(cleared)["status"] == "success"

        readded = await client.call_tool(
            "add_to_cart",
            {"product_code": product_code, "quantity": 1, "base_site_id": "apparel-uk"},
        )
        assert structured(readded).get("statusCode") == "success"

        search_result = await client.call_tool(
            "search_customer",
            {"email_or_name": "dummyuser1@dummy.com", "base_site_id": "apparel-uk"},
        )
        search_payload = structured(search_result)
        customer = search_payload["result"][0]
        assert customer["customerId"] == "dummyuser1@dummy.com"

        impersonate_result = await client.call_tool(
            "impersonate_customer",
            {
                "customer_id": customer["customerId"],
                "customer_email": customer["email"],
                "base_site_id": "apparel-uk",
            },
        )
        impersonate_payload = structured(impersonate_result)
        assert impersonate_payload["isImpersonating"] is True
        assert "bound" in impersonate_payload["message"]

        session_payload = structured(await client.call_tool("get_session_status", {}))
        assert session_payload["current_user_id"] == "dummyuser1@dummy.com"
        assert session_payload["is_impersonating"] is True
        assert session_payload["current_cart_id"]

        customer_cart = structured(
            await client.call_tool("get_cart", {"base_site_id": "apparel-uk"})
        )
        assert customer_cart.get("code"), "Expected bound customer cart code"
        assert customer_cart.get("totalItems") == 1

        post_bind_add = structured(
            await client.call_tool(
                "add_to_cart",
                {"product_code": product_code, "quantity": 1, "base_site_id": "apparel-uk"},
            )
        )
        assert post_bind_add.get("statusCode") in {"success", "noStock"}

        refreshed_customer_cart = structured(
            await client.call_tool("get_cart", {"base_site_id": "apparel-uk"})
        )
        assert refreshed_customer_cart.get("code"), "Expected customer cart to remain readable after add"

        end_result = await client.call_tool("end_impersonation", {})
        assert structured(end_result)["isImpersonating"] is False

        final_status = structured(await client.call_tool("get_session_status", {}))
        assert final_status["current_user_id"] == "anonymous"
        assert final_status["current_cart_id"] is None
