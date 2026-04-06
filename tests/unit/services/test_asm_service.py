from unittest.mock import AsyncMock, Mock

import pytest

from app.services.asm import AsmService
from app.session import SessionContext


@pytest.fixture
def mock_session():
    session = Mock(spec=SessionContext)
    session.base_site_id = "test-site"
    session.current_user_id = "anonymous"
    session.is_impersonating = False
    return session


@pytest.fixture
def mock_client():
    return AsyncMock()


@pytest.fixture
def service(mock_session, mock_client):
    return AsmService(session=mock_session, client=mock_client)


@pytest.mark.asyncio
async def test_customer_search(service, mock_client):
    mock_client.search_customers.return_value = {
        "results": [
            {
                "customerId": "123",
                "uid": "john@example.com",
                "firstName": "John",
                "lastName": "Doe",
            }
        ]
    }

    result = await service.search_customer(email_or_name="john")

    mock_client.search_customers.assert_called_with(
        base_site="test-site",
        page=None,
        page_size=None,
        payload={"query": "john"},
    )
    assert len(result) == 1
    assert result[0]["customerId"] == "123"


@pytest.mark.asyncio
async def test_customer_search_accepts_entries_shape(service, mock_client):
    mock_client.search_customers.return_value = {
        "entries": [
            {
                "customerId": "456",
                "uid": "asm.customer@example.com",
                "firstName": "ASM",
                "lastName": "Customer",
            }
        ]
    }

    result = await service.search_customer(email_or_name="asm.customer@example.com")

    assert len(result) == 1
    assert result[0]["customerId"] == "456"


@pytest.mark.asyncio
async def test_impersonate_customer(service, mock_session, mock_client):
    mock_session.has_cart.return_value = False

    result = await service.impersonate_customer(customer_id="cust123", customer_email="test@example.com")

    mock_session.impersonate_customer.assert_called_with("cust123", email="test@example.com")
    assert result["status"] == "success"
    assert result["isImpersonating"] is True


@pytest.mark.asyncio
async def test_impersonate_customer_resolves_bound_customer_cart_id(service, mock_session, mock_client):
    mock_session.has_cart.return_value = True
    mock_session.current_cart_id = "anon-guid"
    mock_client.get_customer360.return_value = {
        "value": [
            {
                "type": "c360Cart",
                "cart": {"code": "00009000"},
            }
        ]
    }

    result = await service.impersonate_customer(
        customer_id="cust123",
        customer_email="test@example.com",
    )

    mock_client.bind_cart.assert_awaited_once_with(
        base_site="test-site",
        cart_id="anon-guid",
        customer_id="cust123",
    )
    mock_session.set_cart.assert_called_once_with("00009000")
    assert "00009000" in result["message"]


@pytest.mark.asyncio
async def test_end_impersonation(service, mock_session):
    mock_session.is_impersonating = True
    mock_session.current_user_id = "cust123"

    result = await service.end_impersonation()

    mock_session.clear_impersonation.assert_called_once()
    mock_session.clear_cart.assert_called_once()
    assert result["status"] == "success"
