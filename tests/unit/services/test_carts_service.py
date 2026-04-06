from unittest.mock import AsyncMock, Mock

import pytest

from app.services.base import CartRequiredError
from app.services.carts import CartService
from app.session import SessionContext
from app.utils import OccApiError

@pytest.fixture
def mock_session():
    session = Mock(spec=SessionContext)
    session.base_site_id = "test-site"
    session.current_cart_id = "test-cart-id"
    session.current_user_id = "anonymous"
    session.is_anonymous.return_value = True
    return session

@pytest.fixture
def mock_client():
    return AsyncMock()

@pytest.fixture
def service(mock_session, mock_client):
    return CartService(session=mock_session, client=mock_client)

@pytest.mark.asyncio
async def test_get_cart_existing(service, mock_session, mock_client):
    mock_client.get_cart.return_value = {"code": "test-cart-id", "entries": []}
    
    cart = await service.get_cart()
    
    assert cart["code"] == "test-cart-id"
    mock_client.get_cart.assert_called_with(
        base_site_id="test-site",
        user_id="anonymous",
        cart_id="test-cart-id"
    )

@pytest.mark.asyncio
async def test_get_cart_none(service, mock_session):
    mock_session.current_cart_id = None
    mock_session.has_cart.return_value = False
    
    with pytest.raises(CartRequiredError):
        await service.get_cart()

@pytest.mark.asyncio
async def test_add_to_cart(service, mock_session, mock_client):
    mock_client.add_cart_entry.return_value = {"entry": {"product": {"code": "123"}}}
    
    await service.add_to_cart(product_code="123", quantity=2)
    
    mock_client.add_cart_entry.assert_called_with(
        base_site_id="test-site",
        user_id="anonymous",
        cart_id="test-cart-id",
        payload={"product": {"code": "123"}, "quantity": 2}
    )

@pytest.mark.asyncio
async def test_add_to_cart_creates_cart(service, mock_session, mock_client):
    # Setup: No cart exists
    mock_session.current_cart_id = None
    mock_session.has_cart.return_value = False
    
    # Expectation: Create cart then add entry
    mock_client.create_cart.return_value = {"guid": "new-cart-guid", "code": "new-cart-code"}
    mock_client.add_cart_entry.return_value = {"entry": {}}
    
    await service.add_to_cart(product_code="123")
    
    mock_client.create_cart.assert_called_once()
    mock_session.set_cart.assert_called_with("new-cart-guid")
    mock_client.add_cart_entry.assert_called_with(
        base_site_id="test-site",
        user_id="anonymous",
        cart_id="new-cart-guid",
        payload={"product": {"code": "123"}, "quantity": 1}
    )

@pytest.mark.asyncio
async def test_remove_from_cart(service, mock_client, mock_session):
    mock_session.has_cart.return_value = True
    mock_client.get_cart.return_value = {"code": "test-cart-id", "entries": []}
    
    await service.remove_from_cart(entry_number=1)
    
    # remove_from_cart calls update_cart_entry with quantity=0, which triggers delete_cart_entry
    mock_client.delete_cart_entry.assert_called_with(
        base_site_id="test-site",
        user_id="anonymous",
        cart_id="test-cart-id",
        entry_number="1"
    )

@pytest.mark.asyncio
async def test_error_handling(service, mock_client):
    mock_client.get_cart.side_effect = OccApiError("API Error", status_code=500)
    
    with pytest.raises(OccApiError):
        await service.get_cart()
