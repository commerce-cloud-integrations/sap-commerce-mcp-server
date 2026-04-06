"""Session state management for the MCP server.

This module provides session management to track cart state, user context,
and impersonation status across MCP tool calls.
"""

from __future__ import annotations

from contextvars import ContextVar
from dataclasses import dataclass
from typing import ClassVar

from fastmcp import Context


@dataclass
class SessionContext:
    """Tracks the current session state for cart and customer context.

    Attributes:
        base_site_id: The OCC base site identifier for this session.
        current_cart_id: The active cart identifier (GUID or code).
        current_user_id: The current user identifier (defaults to "anonymous").
        is_impersonating: Whether the session is impersonating a customer via ASM.
        impersonated_customer_email: Email of impersonated customer (if any).
    """

    base_site_id: str
    current_cart_id: str | None = None
    current_user_id: str = "anonymous"
    is_impersonating: bool = False
    impersonated_customer_email: str | None = None

    def is_anonymous(self) -> bool:
        """Check if the session is in anonymous mode."""
        return self.current_user_id == "anonymous" and not self.is_impersonating

    def has_cart(self) -> bool:
        """Check if a cart is currently tracked in the session."""
        return self.current_cart_id is not None

    def clear_cart(self) -> None:
        """Clear the current cart from the session."""
        self.current_cart_id = None

    def clear_impersonation(self) -> None:
        """Clear customer impersonation and return to anonymous mode."""
        self.current_user_id = "anonymous"
        self.is_impersonating = False
        self.impersonated_customer_email = None

    def set_cart(self, cart_id: str) -> None:
        """Set the current cart ID."""
        self.current_cart_id = cart_id

    def impersonate_customer(self, customer_id: str, email: str | None = None) -> None:
        """Set the session to impersonate a customer.

        Args:
            customer_id: The customer's unique identifier.
            email: Optional email address of the customer.
        """
        self.current_user_id = customer_id
        self.is_impersonating = True
        self.impersonated_customer_email = email


class SessionManager:
    """Manages session contexts for MCP clients using contextvars.

    This ensures that concurrent requests (e.g., via SSE) maintain isolated
    session states.
    """

    _session_ctx: ClassVar[ContextVar[SessionContext | None]] = ContextVar(
        "session_context", default=None
    )
    _session_key_ctx: ClassVar[ContextVar[str | None]] = ContextVar(
        "session_context_key", default=None
    )
    _sessions: ClassVar[dict[str, SessionContext]] = {}
    _default_base_site: ClassVar[str] = "powertools-spa"  # Default from settings

    @classmethod
    def set_default_base_site(cls, base_site_id: str) -> None:
        """Set the default base site for new sessions."""
        cls._default_base_site = base_site_id

    @classmethod
    def get_session(cls, base_site_id: str | None = None) -> SessionContext:
        """Get the current session context, creating one if needed.

        Args:
            base_site_id: Optional base site ID. If not provided, uses the
                existing session's base_site_id or the default.

        Returns:
            The current session context.
        """
        session = cls._session_ctx.get()
        session_key = cls._session_key_ctx.get() or "__default__"

        if session is None:
            session = cls._sessions.get(session_key)

        if session is None:
            site_id = base_site_id or cls._default_base_site
            session = SessionContext(base_site_id=site_id)
            cls._sessions[session_key] = session
            cls._session_ctx.set(session)
        elif base_site_id and session.base_site_id != base_site_id:
            # Base site changed - create new session context for this request
            session = SessionContext(base_site_id=base_site_id)
            cls._sessions[session_key] = session
            cls._session_ctx.set(session)

        return session

    @classmethod
    def create_session(cls, base_site_id: str) -> SessionContext:
        """Create a new session context, replacing any existing session.

        Args:
            base_site_id: The base site identifier for the new session.

        Returns:
            The newly created session context.
        """
        session = SessionContext(base_site_id=base_site_id)
        session_key = cls._session_key_ctx.get() or "__default__"
        cls._sessions[session_key] = session
        cls._session_ctx.set(session)
        return session

    @classmethod
    def clear_session(cls) -> None:
        """Clear the current session context entirely."""
        session_key = cls._session_key_ctx.get()
        if session_key is not None:
            cls._sessions.pop(session_key, None)
        cls._session_ctx.set(None)

    @classmethod
    def has_session(cls) -> bool:
        """Check if a session currently exists."""
        return cls._session_ctx.get() is not None

    @classmethod
    def bind_context(cls, session_id: str | None, base_site_id: str | None = None) -> SessionContext:
        """Bind the current request to a persistent session keyed by FastMCP session ID."""
        session_key = session_id or "__default__"
        cls._session_key_ctx.set(session_key)
        session = cls._sessions.get(session_key)
        if session is None:
            site_id = base_site_id or cls._default_base_site
            session = SessionContext(base_site_id=site_id)
            cls._sessions[session_key] = session
        elif base_site_id and session.base_site_id != base_site_id:
            session = SessionContext(base_site_id=base_site_id)
            cls._sessions[session_key] = session
        cls._session_ctx.set(session)
        return session


# Convenience functions for common session operations

def get_current_session(base_site_id: str | None = None) -> SessionContext:
    """Get the current session context.

    Args:
        base_site_id: Optional base site ID to use if creating a new session.

    Returns:
        The current session context.
    """
    return SessionManager.get_session(base_site_id)


def clear_current_session() -> None:
    """Clear the current session context."""
    SessionManager.clear_session()


def create_new_session(base_site_id: str) -> SessionContext:
    """Create a new session, replacing any existing session.

    Args:
        base_site_id: The base site identifier for the new session.

    Returns:
        The newly created session context.
    """
    return SessionManager.create_session(base_site_id)


def bind_context_session(ctx: Context, base_site_id: str | None = None) -> SessionContext:
    """Bind FastMCP request context to a persistent session for this client session."""
    return SessionManager.bind_context(ctx.session_id, base_site_id)
