from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, Mock, patch

import httpx
import pytest
from fastmcp import Context

from app.occ_client import OccClient
from app.occ_client._shared import (
    extract_error_payload,
    is_retryable_exception,
    normalize_base_url,
    normalize_path,
    parse_response,
)
from app.settings import Settings
from app.tools import asm_low_level, basesites, catalogs, categories, products, stores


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


def _settings_mock() -> Mock:
    settings_mock = Mock(spec=Settings)
    settings_mock.accepts_json = True
    settings_mock.occ_default_fields = "DEFAULT"
    settings_mock.asm_base_url = "https://example.com/asm"
    return settings_mock


def test_shared_helpers_cover_success_and_fallback_paths() -> None:
    settings_mock = Mock()
    settings_mock.accepts_json = True
    json_response = httpx.Response(200, json={"ok": True}, headers={"content-type": "application/json"})
    text_response = httpx.Response(200, text="plain", headers={"content-type": "text/plain"})
    bad_json_response = httpx.Response(200, content=b"{oops", headers={"content-type": "application/json"})

    with patch("app.occ_client._shared.settings", settings_mock):
        assert parse_response(json_response) == {"ok": True}
        assert parse_response(httpx.Response(200, content=b"")) == {}
        with pytest.raises(Exception):
            parse_response(bad_json_response)

    settings_mock.accepts_json = False
    with patch("app.occ_client._shared.settings", settings_mock):
        parsed = parse_response(text_response)
        assert parsed["raw"] == "plain"

    assert extract_error_payload(json_response) == {"ok": True}
    assert extract_error_payload(text_response) == "plain"
    assert normalize_path("/x/y") == "x/y"
    assert normalize_base_url("https://example.com/base") == "https://example.com/base/"

    retryable = httpx.HTTPStatusError(
        "boom",
        request=httpx.Request("GET", "https://example.com"),
        response=httpx.Response(500, request=httpx.Request("GET", "https://example.com")),
    )
    non_retryable = httpx.HTTPStatusError(
        "boom",
        request=httpx.Request("GET", "https://example.com"),
        response=httpx.Response(404, request=httpx.Request("GET", "https://example.com")),
    )
    assert is_retryable_exception(retryable) is True
    assert is_retryable_exception(non_retryable) is False
    assert is_retryable_exception(httpx.ConnectError("boom")) is True


@pytest.mark.asyncio
async def test_asm_mixin_shapes_requests() -> None:
    settings_mock = _settings_mock()
    client = OccClient()

    with (
        patch("app.settings.settings", settings_mock),
        patch.object(client, "_request_with_base_url", new_callable=AsyncMock) as request_with_base_url,
    ):
        request_with_base_url.return_value = {"ok": True}

        await client.bind_cart("apparel-uk", "cart-1", "customer-1")
        await client.get_customer360("apparel-uk", "customer-1", {"x": 1})
        await client.create_customer("apparel-uk", {"uid": "new"})
        await client.search_customers("apparel-uk", page=1, page_size=10, sort="byNameAsc", payload={"query": "john"})
        await client.suggest_customers("apparel-uk", {"customerQuery": "jo"})

    assert request_with_base_url.await_count == 5
    first = request_with_base_url.await_args_list[0]
    assert first.args[0] == "https://example.com/asm"
    assert first.args[2] == "/bind-cart"


@pytest.mark.asyncio
async def test_checkout_and_product_mixins_shape_requests() -> None:
    settings_mock = _settings_mock()
    client = OccClient()

    with patch("app.occ_client.checkout.settings", settings_mock), patch(
        "app.occ_client.products.settings", settings_mock
    ), patch.object(client, "post_json", new_callable=AsyncMock) as post_json, patch.object(
        client, "put_json", new_callable=AsyncMock
    ) as put_json, patch.object(client, "get_json", new_callable=AsyncMock) as get_json, patch.object(
        client, "head_metadata", new_callable=AsyncMock
    ) as head_metadata:
        post_json.return_value = {"code": "ORDER-1"}
        put_json.return_value = {}
        get_json.return_value = {"products": []}
        head_metadata.return_value = {"headers": {"x-total-count": "7"}}

        await client.set_cart_delivery_address("apparel-uk", "current", "cart-1", {"line1": "Main"})
        await client.set_cart_delivery_mode("apparel-uk", "anonymous", "cart-1", "standard")
        await client.get_cart_delivery_modes("apparel-uk", "current", "cart-1")
        await client.set_cart_email("apparel-uk", "cart-1", "guest@example.com")
        await client.set_cart_email_v2("apparel-uk", "cart-1", "guest@example.com")
        await client.set_cart_payment_details("apparel-uk", "anonymous", "cart-1", {"type": "card"})
        await client.place_order("apparel-uk", "anonymous", "cart-1")
        await client.search_products("apparel-uk", "shirt", sort="name:asc")
        await client.get_product("apparel-uk", "SKU-1")
        await client.get_product_stock("apparel-uk", "SKU-1", location="London")
        metadata = await client.head_product_stock("apparel-uk", "SKU-1", location="London")

    assert metadata["total_stock_levels"] == 7
    assert put_json.await_args_list[0].kwargs["authenticated"] is True
    assert put_json.await_args_list[1].kwargs["use_client_credentials"] is True
    assert post_json.await_args_list[-1].kwargs["use_client_credentials"] is True


@pytest.mark.asyncio
async def test_tool_modules_execute_success_paths() -> None:
    ctx = AsyncMock(spec=Context)

    tool_modules = [
        (basesites, "basesites.list", (), {"fields": None}),
        (catalogs, "catalogs.list", (), {"base_site_id": "apparel-uk"}),
        (catalogs, "catalogs.get", (), {"base_site_id": "apparel-uk", "catalog_id": "catalog"}),
        (
            catalogs,
            "catalogVersions.get",
            (),
            {"base_site_id": "apparel-uk", "catalog_id": "catalog", "catalog_version_id": "Online"},
        ),
        (categories, "categories.products", (), {"base_site_id": "apparel-uk", "category_id": "tools"}),
        (stores, "stores.list", (), {"base_site_id": "apparel-uk"}),
        (stores, "stores.get", (), {"base_site_id": "apparel-uk", "base_store_uid": "powertools"}),
        (
            asm_low_level,
            "asm.customer360",
            (),
            {"base_site_id": "apparel-uk", "user_id": "user1", "query": {"x": 1}},
        ),
        (
            asm_low_level,
            "asm.customers.create",
            (),
            {"base_site": "apparel-uk", "customer": {"uid": "user1"}},
        ),
        (
            asm_low_level,
            "asm.customers.search",
            (),
            {"base_site": "apparel-uk", "filters": {"query": "user1"}},
        ),
        (
            asm_low_level,
            "asm.customers.suggest",
            (),
            {"base_site": "apparel-uk", "query": {"customerQuery": "us"}},
        ),
        (products, "products.get", (), {"base_site_id": "apparel-uk", "product_code": "SKU-1"}),
        (products, "products.stock", (), {"base_site_id": "apparel-uk", "product_code": "SKU-1"}),
        (products, "products.stockCount", (), {"base_site_id": "apparel-uk", "product_code": "SKU-1"}),
    ]

    for module, tool_name, args, kwargs in tool_modules:
        captured = _capture_tools(module)
        with patch(f"{module.__name__}.occ_client") as occ_client_mock:
            for attr in (
                "get_basesites",
                "get_catalogs",
                "get_catalog",
                "get_catalog_version",
                "get_products_by_category",
                "get_stores",
                "get_store",
                "get_customer360",
                "create_customer",
                "search_customers",
                "suggest_customers",
                "get_product",
                "get_product_stock",
                "head_product_stock",
            ):
                setattr(occ_client_mock, attr, AsyncMock(return_value={"ok": True}))

            result = await captured[tool_name](ctx, *args, **kwargs)

        assert result == {"ok": True}
