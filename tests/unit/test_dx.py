import pytest
from unittest.mock import Mock, AsyncMock, patch
from fastmcp import Context

from app.tools.session import register as register_session_tools
from app.session import SessionContext

@pytest.mark.asyncio
async def test_get_session_status():
    # Setup mock session
    session = SessionContext(
        base_site_id="test-site",
        current_cart_id="test-cart",
        current_user_id="test-user",
        is_impersonating=True,
        impersonated_customer_email="customer@example.com"
    )
    
    with patch("app.tools.session.get_current_session", return_value=session):
        # Mock FastMCP server
        server = Mock()
        
        # Capture the decorated function
        captured_tools = {}
        def tool_decorator(name, **kwargs):
            def wrapper(func):
                captured_tools[name] = func
                return func
            return wrapper
        server.tool = tool_decorator
        
        register_session_tools(server)
        
        # Get the function
        tool_func = captured_tools["get_session_status"]
        
        # Mock Context
        ctx = AsyncMock(spec=Context)
        
        # Call the tool
        status = await tool_func(ctx)
        
        assert status["base_site_id"] == "test-site"
        assert status["current_cart_id"] == "test-cart"
        assert status["is_impersonating"] is True
        assert status["impersonated_customer_email"] == "customer@example.com"
        
        # Verify info log
        ctx.info.assert_called_once()


@pytest.mark.asyncio
async def test_fuzzy_matching_exact():
    """Test that exact match is preferred."""
    with patch("app.tools.checkout.CheckoutService") as MockService:
        service_instance = MockService.return_value
        service_instance.get_delivery_modes = AsyncMock(return_value={
            "deliveryModes": [
                {"code": "standard", "name": "Standard Delivery"},
                {"code": "express", "name": "Express Delivery"}
            ]
        })
        service_instance.set_delivery_mode = AsyncMock(return_value={"code": "cart123"})
        
        # We need to access the tool function. 
        # Since it's nested, we'll use a helper to get it from the module if we can, 
        # or we can just test the logic if we extract it.
        # For now, let's rely on the fact that we modified the file and trust the logic, 
        # or use a more integration-style test if we had the server running.
        
        # Let's try to import the module and inspect the `register` function to get the tool.
        from app.tools import checkout
        
        server = Mock()
        # Capture the decorator
        decorators = {}
        def tool_decorator(name, **kwargs):
            def wrapper(func):
                decorators[name] = func
                return func
            return wrapper
        server.tool = tool_decorator
        
        checkout.register(server)
        set_delivery_mode = decorators["set_delivery_mode"]
        
        ctx = AsyncMock(spec=Context)
        
        # Test Exact Match
        await set_delivery_mode(ctx, mode_code="standard")
        service_instance.set_delivery_mode.assert_called_with(
            mode_code="standard", base_site_id=None
        )

@pytest.mark.asyncio
async def test_fuzzy_matching_partial():
    """Test that partial match works."""
    with patch("app.tools.checkout.CheckoutService") as MockService:
        service_instance = MockService.return_value
        service_instance.get_delivery_modes = AsyncMock(return_value={
            "deliveryModes": [
                {"code": "delivery-mode-standard", "name": "Standard Delivery"},
                {"code": "delivery-mode-express", "name": "Express Delivery"}
            ]
        })
        service_instance.set_delivery_mode = AsyncMock(return_value={"code": "cart123"})
        
        from app.tools import checkout
        server = Mock()
        decorators = {}
        def tool_decorator(name, **kwargs):
            def wrapper(func):
                decorators[name] = func
                return func
            return wrapper
        server.tool = tool_decorator
        
        checkout.register(server)
        set_delivery_mode = decorators["set_delivery_mode"]
        
        ctx = AsyncMock(spec=Context)
        
        # Test Fuzzy Match "standard" -> "delivery-mode-standard"
        await set_delivery_mode(ctx, mode_code="standard")
        service_instance.set_delivery_mode.assert_called_with(
            mode_code="delivery-mode-standard", base_site_id=None
        )
        ctx.info.assert_called_with("Fuzzy matched 'standard' to 'delivery-mode-standard' (Standard Delivery)")

@pytest.mark.asyncio
async def test_fuzzy_matching_ambiguous():
    """Test that ambiguous match raises error."""
    with patch("app.tools.checkout.CheckoutService") as MockService:
        service_instance = MockService.return_value
        service_instance.get_delivery_modes = AsyncMock(return_value={
            "deliveryModes": [
                {"code": "standard-ground", "name": "Standard Ground"},
                {"code": "standard-air", "name": "Standard Air"}
            ]
        })
        
        from app.tools import checkout
        server = Mock()
        decorators = {}
        def tool_decorator(name, **kwargs):
            def wrapper(func):
                decorators[name] = func
                return func
            return wrapper
        server.tool = tool_decorator
        
        checkout.register(server)
        set_delivery_mode = decorators["set_delivery_mode"]
        
        ctx = AsyncMock(spec=Context)
        
        # Test Ambiguous Match "standard"
        with pytest.raises(ValueError) as exc:
            await set_delivery_mode(ctx, mode_code="standard")
        
        assert "Ambiguous delivery mode 'standard'" in str(exc.value)
        assert "standard-ground" in str(exc.value)
        assert "standard-air" in str(exc.value)

@pytest.mark.asyncio
async def test_fuzzy_matching_none():
    """Test that no match raises error with options."""
    with patch("app.tools.checkout.CheckoutService") as MockService:
        service_instance = MockService.return_value
        service_instance.get_delivery_modes = AsyncMock(return_value={
            "deliveryModes": [
                {"code": "express", "name": "Express"}
            ]
        })
        
        from app.tools import checkout
        server = Mock()
        decorators = {}
        def tool_decorator(name, **kwargs):
            def wrapper(func):
                decorators[name] = func
                return func
            return wrapper
        server.tool = tool_decorator
        
        checkout.register(server)
        set_delivery_mode = decorators["set_delivery_mode"]
        
        ctx = AsyncMock(spec=Context)
        
        # Test No Match
        with pytest.raises(ValueError) as exc:
            await set_delivery_mode(ctx, mode_code="slow")
        
        assert "Delivery mode 'slow' not found" in str(exc.value)
        assert "express" in str(exc.value)
