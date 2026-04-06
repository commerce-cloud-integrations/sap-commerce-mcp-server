from unittest.mock import AsyncMock, Mock

import pytest

from app.services.base import CartRequiredError
from app.services.checkout import CheckoutService
from app.session import SessionContext

@pytest.fixture
def mock_session():
    session = Mock(spec=SessionContext)
    session.base_site_id = "test-site"
    session.current_cart_id = "test-cart-id"
    session.current_user_id = "test-user"
    session.is_anonymous.return_value = False
    session.has_cart.return_value = True
    return session

@pytest.fixture
def mock_client():
    return AsyncMock()

@pytest.fixture
def service(mock_session, mock_client):
    return CheckoutService(session=mock_session, client=mock_client)

@pytest.mark.asyncio
async def test_set_delivery_address(service, mock_client):
    address = {"firstName": "John", "lastName": "Doe"}
    mock_client.set_cart_delivery_address.return_value = {"code": "test-cart-id"}
    
    cart = await service.set_delivery_address(address=address)
    
    mock_client.set_cart_delivery_address.assert_called_with(
        base_site_id="test-site",
        user_id="test-user",
        cart_id="test-cart-id",
        address=address
    )
    assert cart["code"] == "test-cart-id"

@pytest.mark.asyncio
async def test_set_delivery_address_no_cart(service, mock_session):
    mock_session.current_cart_id = None
    mock_session.has_cart.return_value = False
    
    with pytest.raises(CartRequiredError):
        await service.set_delivery_address(address={})

@pytest.mark.asyncio
async def test_set_delivery_mode(service, mock_client):
    mock_client.set_cart_delivery_mode.return_value = {"code": "test-cart-id"}
    
    await service.set_delivery_mode(mode_code="standard")
    
    mock_client.set_cart_delivery_mode.assert_called_with(
        base_site_id="test-site",
        user_id="test-user",
        cart_id="test-cart-id",
        mode_code="standard"
    )

@pytest.mark.asyncio
async def test_get_delivery_modes(service, mock_client):
    mock_client.get_cart_delivery_modes.return_value = {"deliveryModes": []}
    
    modes = await service.get_delivery_modes()
    
    mock_client.get_cart_delivery_modes.assert_called_with(
        base_site_id="test-site",
        user_id="test-user",
        cart_id="test-cart-id"
    )
    assert modes == {"deliveryModes": []}

@pytest.mark.asyncio
async def test_set_guest_email_anonymous(service, mock_session, mock_client):
    # Setup anonymous session
    mock_session.current_user_id = "anonymous"
    mock_session.is_anonymous.return_value = True
    
    mock_client.set_cart_email_v2.return_value = {"code": "test-cart-id"}
    
    await service.set_guest_email(email="guest@example.com")
    
    mock_client.set_cart_email_v2.assert_called_with(
        base_site_id="test-site",
        cart_id="test-cart-id",
        email="guest@example.com"
    )

@pytest.mark.asyncio
async def test_set_guest_email_authenticated(service, mock_session):
    # Setup authenticated session
    mock_session.is_anonymous.return_value = False
    
    with pytest.raises(ValueError, match="Cannot set guest email for authenticated users"):
        await service.set_guest_email(email="guest@example.com")

@pytest.mark.asyncio
async def test_place_order(service, mock_session, mock_client):
    mock_client.place_order.return_value = {"code": "ORDER-123"}
    
    order = await service.place_order()
    
    mock_client.place_order.assert_called_with(
        base_site_id="test-site",
        user_id="test-user",
        cart_id="test-cart-id"
    )
    assert order["code"] == "ORDER-123"
    mock_session.clear_cart.assert_called_once()
