"""Additional unit tests for OCC client cart operations."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from app.occ_client import OccClient


@pytest.mark.asyncio
async def test_get_cart_entries() -> None:
    """Test OccClient.get_cart_entries method."""
    client = OccClient()
    
    mock_response = {
        "orderEntries": [
            {"entryNumber": 0, "product": {"code": "PROD1"}},
        ]
    }
    
    with patch.object(client, "get_json", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        
        result = await client.get_cart_entries(
            "powertools-spa",
            "anonymous",
            "cart123",
            fields="FULL",
        )
        
        assert len(result["orderEntries"]) == 1
        mock_get.assert_called_once()
        assert mock_get.await_args.kwargs["authenticated"] is False


@pytest.mark.asyncio
async def test_get_cart_entry() -> None:
    """Test OccClient.get_cart_entry method."""
    client = OccClient()
    
    mock_response = {
        "entryNumber": 0,
        "product": {"code": "PROD1"},
        "quantity": 2,
    }
    
    with patch.object(client, "get_json", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        
        result = await client.get_cart_entry(
            "powertools-spa",
            "anonymous",
            "cart123",
            "0",
        )
        
        assert result["quantity"] == 2


@pytest.mark.asyncio
async def test_get_cart() -> None:
    """Test OccClient.get_cart method."""
    client = OccClient()
    
    mock_response = {"code": "cart123", "totalItems": 3}
    
    with patch.object(client, "get_json", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        
        result = await client.get_cart(
            "powertools-spa",
            "anonymous",
            "cart123",
        )
        
        assert result["code"] == "cart123"
        assert result["totalItems"] == 3
        assert mock_get.await_args.kwargs["authenticated"] is False


@pytest.mark.asyncio
async def test_add_cart_entry_skips_auth_for_anonymous_cart() -> None:
    """Anonymous OCC cart entry adds should stay unauthenticated."""
    client = OccClient()

    with patch.object(client, "post_json", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = {"statusCode": "success"}

        await client.add_cart_entry(
            "apparel-uk",
            "anonymous",
            "cart123",
            payload={"product": {"code": "300464995"}, "quantity": 1},
        )

        assert mock_post.await_args.kwargs["authenticated"] is False


@pytest.mark.asyncio
async def test_get_catalogs() -> None:
    """Test OccClient.get_catalogs method."""
    client = OccClient()
    
    mock_response = {
        "catalogs": [
            {"id": "catalog1", "name": "Catalog 1"},
        ]
    }
    
    with patch.object(client, "get_json", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        
        result = await client.get_catalogs("powertools-spa")
        
        assert len(result["catalogs"]) == 1


@pytest.mark.asyncio
async def test_get_catalog() -> None:
    """Test OccClient.get_catalog method."""
    client = OccClient()
    
    mock_response = {
        "id": "catalog1",
        "catalogVersions": [],
    }
    
    with patch.object(client, "get_json", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        
        result = await client.get_catalog(
            "powertools-spa",
            "catalog1",
        )
        
        assert result["id"] == "catalog1"


@pytest.mark.asyncio
async def test_get_catalog_version() -> None:
    """Test OccClient.get_catalog_version method."""
    client = OccClient()
    
    mock_response = {
        "id": "Online",
        "active": True,
    }
    
    with patch.object(client, "get_json", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        
        result = await client.get_catalog_version(
            "powertools-spa",
            "catalog1",
            "Online",
        )
        
        assert result["id"] == "Online"


@pytest.mark.asyncio
async def test_get_product() -> None:
    """Test OccClient.get_product method."""
    client = OccClient()
    
    mock_response = {
        "code": "PROD1",
        "name": "Product 1",
    }
    
    with patch.object(client, "get_json", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        
        result = await client.get_product(
            "powertools-spa",
            "PROD1",
        )
        
        assert result["code"] == "PROD1"


@pytest.mark.asyncio
async def test_get_stores() -> None:
    """Test OccClient.get_stores method."""
    client = OccClient()
    
    mock_response = {
        "stores": [
            {"name": "store1"},
        ]
    }
    
    with patch.object(client, "get_json", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        
        result = await client.get_stores("powertools-spa")
        
        assert len(result["stores"]) == 1


@pytest.mark.asyncio
async def test_get_store() -> None:
    """Test OccClient.get_store method."""
    client = OccClient()
    
    mock_response = {
        "name": "store1",
        "pointsOfService": [],
    }
    
    with patch.object(client, "get_json", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        
        result = await client.get_store(
            "powertools-spa",
            "store1",
        )
        
        assert result["name"] == "store1"
