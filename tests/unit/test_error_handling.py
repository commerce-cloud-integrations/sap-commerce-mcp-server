import pytest
from unittest.mock import Mock, AsyncMock
from fastmcp import Context
from fastmcp.exceptions import ToolError

from app.utils import (
    raise_for_occ_status, 
    ResourceNotFoundError, 
    InvalidCredentialsError, 
    CartValidationError,
    OccApiError
)
from app.tools.common import handle_occ_error

def test_raise_for_occ_status_404():
    response = Mock()
    response.status_code = 404
    
    with pytest.raises(ResourceNotFoundError) as exc:
        raise_for_occ_status(response, payload="Not Found")
    assert "Resource not found" in str(exc.value)

def test_raise_for_occ_status_401():
    response = Mock()
    response.status_code = 401
    
    with pytest.raises(InvalidCredentialsError) as exc:
        raise_for_occ_status(response, payload="Unauthorized")
    assert "Access denied" in str(exc.value)

def test_raise_for_occ_status_400():
    response = Mock()
    response.status_code = 400
    
    with pytest.raises(CartValidationError) as exc:
        raise_for_occ_status(response, payload="Bad Request")
    assert "Validation error" in str(exc.value)

def test_raise_for_occ_status_500():
    response = Mock()
    response.status_code = 500
    
    with pytest.raises(OccApiError) as exc:
        raise_for_occ_status(response, payload="Server Error")
    assert "OCC request failed with status 500" in str(exc.value)

@pytest.mark.asyncio
async def test_handle_occ_error_resource_not_found():
    ctx = AsyncMock(spec=Context)
    error = ResourceNotFoundError("Item not found", status_code=404)
    
    with pytest.raises(ToolError) as exc:
        await handle_occ_error(ctx, "test_tool", error)
    
    assert "The requested resource was not found" in str(exc.value)
    ctx.error.assert_called_once()

@pytest.mark.asyncio
async def test_handle_occ_error_invalid_credentials():
    ctx = AsyncMock(spec=Context)
    error = InvalidCredentialsError("Bad token", status_code=401)
    
    with pytest.raises(ToolError) as exc:
        await handle_occ_error(ctx, "test_tool", error)
    
    assert "Access denied" in str(exc.value)
    ctx.error.assert_called_once()

@pytest.mark.asyncio
async def test_handle_occ_error_generic():
    ctx = AsyncMock(spec=Context)
    error = OccApiError("Something went wrong", status_code=500)
    
    with pytest.raises(ToolError) as exc:
        await handle_occ_error(ctx, "test_tool", error)
    
    assert "An error occurred while communicating with SAP Commerce" in str(exc.value)
    ctx.error.assert_called_once()
