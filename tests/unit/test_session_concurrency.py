import asyncio
import pytest
from app.session import SessionManager

@pytest.mark.asyncio
async def test_session_concurrency_isolation():
    """Verify that sessions are isolated between concurrent async tasks."""
    
    # Define a task that sets a specific session state and verifies it after a delay
    async def session_task(task_id: str, delay: float):
        # 1. Create a session for this task
        base_site = f"site-{task_id}"
        session = SessionManager.create_session(base_site_id=base_site)
        
        # 2. Set some state
        cart_id = f"cart-{task_id}"
        session.set_cart(cart_id)
        
        # Verify immediate state
        current = SessionManager.get_session()
        assert current.base_site_id == base_site
        assert current.current_cart_id == cart_id
        
        # 3. Yield control to allow other tasks to run
        await asyncio.sleep(delay)
        
        # 4. Verify state is still preserved and not overwritten by other tasks
        current_after_sleep = SessionManager.get_session()
        assert current_after_sleep.base_site_id == base_site
        assert current_after_sleep.current_cart_id == cart_id
        
        return True

    # Run multiple tasks concurrently
    results = await asyncio.gather(
        session_task("A", 0.1),
        session_task("B", 0.2),
        session_task("C", 0.05)
    )
    
    assert all(results)

@pytest.mark.asyncio
async def test_session_context_propagation():
    """Verify that session context propagates to child tasks."""
    
    base_site = "parent-site"
    SessionManager.create_session(base_site_id=base_site)
    
    def child_task():
        # Should see the parent's session
        session = SessionManager.get_session()
        return session.base_site_id

    child_site = child_task()
    assert child_site == base_site


def test_bind_context_reuses_session_by_fastmcp_session_id():
    """FastMCP client sessions should keep cart state across separate tool calls."""
    SessionManager.clear_session()

    first = SessionManager.bind_context("client-1", base_site_id="apparel-uk")
    first.set_cart("cart-123")

    second = SessionManager.bind_context("client-1", base_site_id="apparel-uk")

    assert second.current_cart_id == "cart-123"
    assert second.base_site_id == "apparel-uk"


def test_bind_context_isolates_different_fastmcp_sessions():
    """Different FastMCP sessions must not share persistent cart state."""
    SessionManager.clear_session()

    SessionManager.bind_context("client-A", base_site_id="site-a").set_cart("cart-a")
    SessionManager.bind_context("client-B", base_site_id="site-b").set_cart("cart-b")

    session_a = SessionManager.bind_context("client-A")
    session_b = SessionManager.bind_context("client-B")

    assert session_a.current_cart_id == "cart-a"
    assert session_b.current_cart_id == "cart-b"


def test_bind_context_replaces_session_when_base_site_changes_for_same_client():
    """A base-site switch for one FastMCP client should not leak the previous cart."""
    SessionManager.clear_session()

    first = SessionManager.bind_context("client-1", base_site_id="apparel-uk")
    first.set_cart("cart-123")

    switched = SessionManager.bind_context("client-1", base_site_id="electronics-spa")

    assert switched.base_site_id == "electronics-spa"
    assert switched.current_cart_id is None


def test_clear_session_only_removes_the_current_bound_client_session():
    """Clearing one bound client should not erase another client's persisted state."""
    SessionManager.bind_context("client-A", base_site_id="site-a").set_cart("cart-a")
    SessionManager.bind_context("client-B", base_site_id="site-b").set_cart("cart-b")

    SessionManager.bind_context("client-A")
    SessionManager.clear_session()

    session_b = SessionManager.bind_context("client-B")

    assert session_b.base_site_id == "site-b"
    assert session_b.current_cart_id == "cart-b"
