from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, Mock, patch

import pytest
from fastmcp import Context

from app.tools import checkout
from app.tools import asm_high_level, carts_high_level



def _capture_tools(module: Any) -> dict[str, Any]:
    server = Mock()
    captured: dict[str, Any] = {}

    def tool_decorator(name, **kwargs):
        def wrapper(func):
            captured[name] = func
            return func

        return wrapper

    server.tool = tool_decorator
    module.register(server)
    return captured


@pytest.mark.asyncio
async def test_add_to_cart_binds_context_before_calling_service() -> None:
    captured = _capture_tools(carts_high_level)
    ctx = AsyncMock(spec=Context)

    with (
        patch("app.tools.carts_high_level.bind_context_session") as bind_context_session,
        patch("app.tools.carts_high_level.CartService") as cart_service,
    ):
        cart_service.return_value.add_to_cart = AsyncMock(return_value={"code": "cart-1"})

        result = await captured["add_to_cart"](
            ctx,
            product_code="SKU-1",
            quantity=2,
            base_site_id="apparel-uk",
        )

    bind_context_session.assert_called_once_with(ctx, "apparel-uk")
    cart_service.return_value.add_to_cart.assert_awaited_once_with(
        product_code="SKU-1",
        quantity=2,
        base_site_id="apparel-uk",
    )
    assert result == {"code": "cart-1"}
    assert ctx.report_progress.await_args_list[0].kwargs["message"] == "Adding 2x SKU-1 to cart"
    assert ctx.report_progress.await_args_list[-1].kwargs["message"] == "Product added to cart"


@pytest.mark.asyncio
async def test_clear_cart_returns_service_result_after_binding_context() -> None:
    captured = _capture_tools(carts_high_level)
    ctx = AsyncMock(spec=Context)

    with (
        patch("app.tools.carts_high_level.bind_context_session") as bind_context_session,
        patch("app.tools.carts_high_level.CartService") as cart_service,
    ):
        cart_service.return_value.clear_cart = AsyncMock(return_value={"status": "cleared"})

        result = await captured["clear_cart"](ctx, base_site_id="powertools-spa")

    bind_context_session.assert_called_once_with(ctx, "powertools-spa")
    cart_service.return_value.clear_cart.assert_awaited_once_with(base_site_id="powertools-spa")
    assert result == {"status": "cleared"}


@pytest.mark.asyncio
async def test_search_customer_binds_context_and_passes_pagination() -> None:
    captured = _capture_tools(asm_high_level)
    ctx = AsyncMock(spec=Context)
    expected = [{"uid": "customer-1"}]

    with (
        patch("app.tools.asm_high_level.bind_context_session") as bind_context_session,
        patch("app.tools.asm_high_level.AsmService") as asm_service,
    ):
        asm_service.return_value.search_customer = AsyncMock(return_value=expected)

        result = await captured["search_customer"](
            ctx,
            email_or_name="customer@example.com",
            base_site_id="apparel-uk",
            page=3,
            page_size=25,
        )

    bind_context_session.assert_called_once_with(ctx, "apparel-uk")
    asm_service.return_value.search_customer.assert_awaited_once_with(
        email_or_name="customer@example.com",
        base_site_id="apparel-uk",
        page=3,
        page_size=25,
    )
    assert result == expected


@pytest.mark.asyncio
async def test_end_impersonation_binds_context_without_base_site_override() -> None:
    captured = _capture_tools(asm_high_level)
    ctx = AsyncMock(spec=Context)

    with (
        patch("app.tools.asm_high_level.bind_context_session") as bind_context_session,
        patch("app.tools.asm_high_level.AsmService") as asm_service,
    ):
        asm_service.return_value.end_impersonation = AsyncMock(return_value={"status": "anonymous"})

        result = await captured["end_impersonation"](ctx)

    bind_context_session.assert_called_once_with(ctx)
    asm_service.return_value.end_impersonation.assert_awaited_once_with()
    assert result == {"status": "anonymous"}


@pytest.mark.asyncio
async def test_set_guest_email_binds_context_and_forwards_email() -> None:
    captured = _capture_tools(checkout)
    ctx = AsyncMock(spec=Context)

    with (
        patch("app.tools.checkout.bind_context_session") as bind_context_session,
        patch("app.tools.checkout.CheckoutService") as checkout_service,
    ):
        checkout_service.return_value.set_guest_email = AsyncMock(return_value={})

        result = await captured["set_guest_email"](
            ctx,
            email="guest@example.com",
            base_site_id="apparel-uk",
        )

    bind_context_session.assert_called_once_with(ctx, "apparel-uk")
    checkout_service.return_value.set_guest_email.assert_awaited_once_with(
        email="guest@example.com",
        base_site_id="apparel-uk",
    )
    assert result == {}


@pytest.mark.asyncio
async def test_place_order_forwards_payment_token_after_binding_context() -> None:
    captured = _capture_tools(checkout)
    ctx = AsyncMock(spec=Context)

    with (
        patch("app.tools.checkout.bind_context_session") as bind_context_session,
        patch("app.tools.checkout.CheckoutService") as checkout_service,
    ):
        checkout_service.return_value.place_order = AsyncMock(return_value={"code": "ORDER-1"})

        result = await captured["place_order"](
            ctx,
            base_site_id="electronics-spa",
            payment_token="tok_test_123",
        )

    bind_context_session.assert_called_once_with(ctx, "electronics-spa")
    checkout_service.return_value.place_order.assert_awaited_once_with(
        base_site_id="electronics-spa",
        payment_token="tok_test_123",
    )
    assert result == {"code": "ORDER-1"}
