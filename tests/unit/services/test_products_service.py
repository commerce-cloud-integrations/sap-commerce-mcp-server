from unittest.mock import AsyncMock, MagicMock, Mock

import pytest

from app.services.products import ProductService
from app.session import SessionContext

@pytest.fixture
def mock_session():
    session = Mock(spec=SessionContext)
    session.base_site_id = "test-site"
    return session

@pytest.fixture
def mock_client():
    client = MagicMock()
    # Setup default AsyncMocks for methods to avoid "awaiting MagicMock" issues if not set
    client.search_products = AsyncMock()
    client.get_product = AsyncMock()
    client.get_product_stock = AsyncMock()
    return client

@pytest.fixture
def service(mock_session, mock_client):
    return ProductService(session=mock_session, client=mock_client)

@pytest.mark.asyncio
async def test_search_products(service, mock_client):
    mock_client.search_products.return_value = {"products": [], "pagination": {}}
    
    result = await service.search_products(query="camera", current_page=1)
    
    mock_client.search_products.assert_called_with(
        base_site_id="test-site",
        query="camera",
        page_size=None,
        current_page=1,
    )
    assert result == {"products": [], "pagination": {}}

@pytest.mark.asyncio
async def test_get_product(service, mock_client):
    mock_client.get_product.return_value = {"code": "123", "name": "Camera"}
    
    product = await service.get_product(product_code="123")
    
    mock_client.get_product.assert_called_with(
        base_site_id="test-site",
        product_code="123"
    )
    assert product["code"] == "123"

@pytest.mark.asyncio
async def test_get_stock(service, mock_client):
    mock_client.get_product_stock.return_value = {"stockLevelStatus": "inStock"}
    
    stock = await service.get_product_stock(product_code="123")
    
    mock_client.get_product_stock.assert_called_with(
        base_site_id="test-site",
        product_code="123",
        location=None,
        latitude=None,
        longitude=None,
    )
    assert stock["stockLevelStatus"] == "inStock"
