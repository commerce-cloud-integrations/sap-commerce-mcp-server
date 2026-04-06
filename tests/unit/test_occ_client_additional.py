"""Additional tests for OCC client cart operations to increase coverage."""

from __future__ import annotations

from app.utils import OccApiError

from unittest.mock import AsyncMock, patch

import pytest

from app.occ_client import OccClient


@pytest.mark.asyncio
async def test_get_carts_with_saved_carts_only() -> None:
    """Test OccClient.get_carts with saved_carts_only parameter."""
    client = OccClient()
    
    mock_response = {
        "carts": [{"code": "saved-cart1"}],
    }
    
    with patch.object(client, "get_json", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        
        result = await client.get_carts(
            "powertools-spa",
            "user1",
            saved_carts_only=True,
        )
        
        assert len(result["carts"]) == 1


@pytest.mark.asyncio
async def test_create_cart_with_merge() -> None:
    """Test OccClient.create_cart with cart merging."""
    client = OccClient()
    
    mock_response = {"code": "merged-cart", "guid": "guid123"}
    
    with patch.object(client, "post_json", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response
        
        result = await client.create_cart(
            "powertools-spa",
            "user1",
            to_merge_cart_guid="old-guid",
        )
        
        assert result["code"] == "merged-cart"


@pytest.mark.asyncio
async def test_create_cart_with_old_cart_id() -> None:
    """Test OccClient.create_cart with old_cart_id parameter."""
    client = OccClient()
    
    mock_response = {"code": "restored-cart"}
    
    with patch.object(client, "post_json", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response
        
        result = await client.create_cart(
            "powertools-spa",
            "user1",
            old_cart_id="old-cart",
        )
        
        assert result["code"] == "restored-cart"


@pytest.mark.asyncio
async def test_create_anonymous_cart_skips_auth() -> None:
    """Anonymous OCC cart creation should avoid authenticated headers."""
    client = OccClient()

    with patch.object(client, "post_json", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = {"guid": "anon-guid"}

        await client.create_cart("apparel-uk", "anonymous")

        assert mock_post.await_args.kwargs["authenticated"] is False


@pytest.mark.asyncio
async def test_get_products_by_category() -> None:
    """Test OccClient.get_products_by_category method."""
    client = OccClient()
    
    mock_response = {
        "products": [{"code": "PROD1"}],
        "pagination": {"totalResults": 1},
    }
    
    with patch.object(client, "get_json", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        
        result = await client.get_products_by_category(
            "powertools-spa",
            "1",
            current_page=0,
            page_size=20,
        )
        
        assert len(result["products"]) == 1


@pytest.mark.asyncio
async def test_search_products_with_sort() -> None:
    """Test OccClient.search_products with sort parameter."""
    client = OccClient()
    
    mock_response = {
        "products": [{"code": "PROD1"}],
    }
    
    with patch.object(client, "get_json", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        
        result = await client.search_products(
            "powertools-spa",
            query="drill",
            sort="price-asc",
        )
        
        assert len(result["products"]) == 1


@pytest.mark.asyncio
async def test_get_carts_returns_empty_for_anonymous_class_cast_error() -> None:
    """Anonymous cart listing should degrade gracefully on SAP's inconsistent payloads."""
    client = OccClient()
    error = OccApiError(
        "boom",
        status_code=500,
        payload={"errors": [{"type": "ClassCastError"}]},
    )

    with patch.object(client, "get_json", new_callable=AsyncMock) as mock_get:
        mock_get.side_effect = error

        result = await client.get_carts("apparel-uk", "anonymous")

    assert result == {"carts": []}


@pytest.mark.asyncio
async def test_get_carts_reraises_non_anonymous_occ_errors() -> None:
    """Authenticated cart listing should still surface unexpected OCC errors."""
    client = OccClient()
    error = OccApiError("boom", status_code=500, payload={"errors": [{"type": "OtherError"}]})

    with patch.object(client, "get_json", new_callable=AsyncMock) as mock_get:
        mock_get.side_effect = error

        with pytest.raises(OccApiError):
            await client.get_carts("apparel-uk", "current")


@pytest.mark.asyncio
async def test_set_cart_email_v2_uses_client_credentials() -> None:
    """Guest checkout email updates must stay on the client-credentials auth path."""
    client = OccClient()

    with patch.object(client, "put_json", new_callable=AsyncMock) as mock_put:
        mock_put.return_value = {}

        await client.set_cart_email_v2("apparel-uk", "cart-1", "guest@example.com")

    assert mock_put.await_args.kwargs["authenticated"] is True
    assert mock_put.await_args.kwargs["use_client_credentials"] is True
    assert mock_put.await_args.kwargs["json_data"] == {"email": "guest@example.com"}


@pytest.mark.asyncio
async def test_place_order_uses_client_credentials_for_anonymous_checkout() -> None:
    """Anonymous checkout order placement must keep the explicit client-credentials flag."""
    client = OccClient()

    with patch.object(client, "post_json", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = {"code": "ORDER-1"}

        await client.place_order("apparel-uk", "anonymous", "cart-1")

    assert mock_post.await_args.kwargs["authenticated"] is True
    assert mock_post.await_args.kwargs["use_client_credentials"] is True
