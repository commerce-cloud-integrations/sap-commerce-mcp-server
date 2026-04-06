from __future__ import annotations

from unittest.mock import AsyncMock, Mock, patch

import pytest
from fastmcp import Context

from app.server import health_route, occ_docs_resource, run_stdio
from app.services.asm import AsmService
from app.services.base import SessionRequiredError
from app.services.carts import CartService
from app.services.checkout import CheckoutService
from app.services.products import ProductService
from app.session import (
    SessionContext,
    SessionManager,
    bind_context_session,
    clear_current_session,
    create_new_session,
    get_current_session,
)
from app.utils import OccApiError


def test_session_context_helpers_cover_state_changes() -> None:
    session = SessionContext(base_site_id="apparel-uk")

    assert session.is_anonymous() is True
    assert session.has_cart() is False

    session.set_cart("cart-1")
    assert session.has_cart() is True
    session.clear_cart()
    assert session.current_cart_id is None

    session.impersonate_customer("customer-1", email="customer@example.com")
    assert session.is_anonymous() is False
    session.clear_impersonation()
    assert session.current_user_id == "anonymous"
    assert session.impersonated_customer_email is None


def test_session_manager_helper_functions_cover_public_api() -> None:
    SessionManager.clear_session()
    original_default_base_site = SessionManager._default_base_site
    SessionManager.set_default_base_site("electronics-spa")

    try:
        created = create_new_session("apparel-uk")
        assert created.base_site_id == "apparel-uk"
        assert get_current_session().base_site_id == "apparel-uk"

        ctx = Mock(spec=Context)
        ctx.session_id = "client-42"
        bound = bind_context_session(ctx, "powertools-spa")
        assert bound.base_site_id == "powertools-spa"

        clear_current_session()
        recreated = get_current_session()
        assert recreated.base_site_id == "electronics-spa"
    finally:
        SessionManager.set_default_base_site(original_default_base_site)
        SessionManager.clear_session()


@pytest.mark.asyncio
async def test_server_helpers_return_expected_payloads() -> None:
    docs_payload = await occ_docs_resource()
    assert "path" in docs_payload

    response = await health_route(Mock())
    assert response.status_code == 200
    assert b'"status":"ok"' in response.body


def test_run_stdio_calls_mcp_stdio_transport() -> None:
    with patch("app.server.mcp.run") as run:
        run_stdio()

    run.assert_called_once_with(transport="stdio")


def test_base_service_raises_when_base_site_missing() -> None:
    session = Mock(spec=SessionContext)
    session.base_site_id = None

    service = ProductService(session=session, client=Mock())

    with pytest.raises(SessionRequiredError):
        service._require_base_site()


@pytest.mark.asyncio
async def test_asm_service_warning_and_customer360_fallbacks() -> None:
    session = Mock(spec=SessionContext)
    session.base_site_id = "apparel-uk"
    session.is_impersonating = False
    client = AsyncMock()
    service = AsmService(session=session, client=client)

    result = await service.end_impersonation()
    assert result["status"] == "warning"

    client.get_customer360.return_value = {"value": "not-a-list"}
    assert await service._resolve_customer_cart_id("apparel-uk", "user1") is None

    client.get_customer360.return_value = {"value": [{"cart": {"guid": "guid-1"}}]}
    assert await service._resolve_customer_cart_id("apparel-uk", "user1") == "guid-1"


@pytest.mark.asyncio
async def test_cart_service_private_helpers_and_branches() -> None:
    session = Mock(spec=SessionContext)
    session.base_site_id = "apparel-uk"
    session.current_user_id = "anonymous"
    session.current_cart_id = "cart-1"
    session.has_cart.return_value = True
    client = AsyncMock()
    service = CartService(session=session, client=client)

    client.update_cart_entry.return_value = {"updated": True}
    updated = await service.update_cart_entry(0, 2)
    assert updated == {"updated": True}

    client.delete_cart.return_value = {}
    cleared = await service.clear_cart()
    assert cleared["status"] == "success"
    session.clear_cart.assert_called()

    client.create_cart.return_value = {"code": "customer-cart"}
    ensured = await service._ensure_cart("apparel-uk")
    assert ensured == {"code": "customer-cart"}
    assert service._extract_cart_id({"code": "customer-cart"}) == "customer-cart"

    with pytest.raises(ValueError):
        service._extract_cart_id({})


@pytest.mark.asyncio
async def test_checkout_and_product_services_cover_fallback_branches() -> None:
    session = Mock(spec=SessionContext)
    session.base_site_id = "apparel-uk"
    session.current_cart_id = "cart-1"
    session.current_user_id = "anonymous"
    session.has_cart.return_value = True
    session.is_anonymous.return_value = True
    client = AsyncMock()

    checkout_service = CheckoutService(session=session, client=client)
    client.set_cart_email_v2.side_effect = OccApiError("boom", status_code=500)
    client.set_cart_email.return_value = {"email": "guest@example.com"}

    email_result = await checkout_service.set_guest_email("guest@example.com")
    assert email_result == {"email": "guest@example.com"}

    client.get_cart.return_value = {"code": "cart-1"}
    client.set_cart_payment_details.return_value = {}
    client.place_order.return_value = {"code": "ORDER-1"}
    order = await checkout_service.place_order(payment_token="tok-test")
    assert order["code"] == "ORDER-1"

    product_service = ProductService(session=session, client=client)
    client.search_products.return_value = {"products": []}
    client.get_product.return_value = {"code": "SKU-1"}
    client.get_product_stock.return_value = {"stockLevelStatus": "inStock"}

    assert await product_service.search_products("shirt") == {"products": []}
    assert (await product_service.get_product("SKU-1"))["code"] == "SKU-1"
    assert (await product_service.get_product_stock("SKU-1"))["stockLevelStatus"] == "inStock"
