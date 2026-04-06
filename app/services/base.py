"""Base service class for high-level OCC operations."""

from __future__ import annotations

from typing import NoReturn

import app.occ_client as occ_module
from app.occ_client import OccClient
from app.session import SessionContext, get_current_session
from app.utils import OccApiError

class BaseService:
    """Base class for service layer operations.

    Provides common utilities for accessing the OCC client and session context.
    """

    def __init__(
        self,
        session: SessionContext | None = None,
        client: OccClient | None = None,
    ):
        """Initialize the service.

        Args:
            session: Optional session context. If not provided, uses the global session.
            client: Optional OCC client. If not provided, uses the global client.
        """
        self._session = session
        self._client = client

    @property
    def session(self) -> SessionContext:
        """Get the current session context.

        Returns:
            The session context for this service instance.

        Raises:
            ValueError: If no session exists and base_site_id is required.
        """
        if self._session is None:
            self._session = get_current_session()
        return self._session

    @property
    def client(self) -> OccClient:
        """Get the OCC client instance.

        Returns:
            The injected OCC client, or the global default client.
        """
        return self._client if self._client is not None else occ_module.occ_client

    def _raise_no_cart_error(self) -> NoReturn:
        """Raise an error indicating no cart exists in the session.

        Raises:
            CartRequiredError: Always raised with a descriptive message.
        """
        raise CartRequiredError(
            "No cart exists in the current session. "
            "Please add items to cart first or create a cart explicitly."
        )

    def _raise_no_base_site_error(self) -> NoReturn:
        """Raise an error indicating no base site is configured.

        Raises:
            SessionRequiredError: Always raised with a descriptive message.
        """
        raise SessionRequiredError(
            "No base site configured in session. "
            "Please provide base_site_id or initialize a session first."
        )

    def _require_cart(self) -> str:
        """Ensure a cart exists in the session and return its ID.

        Returns:
            The current cart ID.

        Raises:
            ValueError: If no cart exists in the session.
        """
        if not self.session.has_cart():
            self._raise_no_cart_error()
        return self.session.current_cart_id or self._raise_no_cart_error()

    def _require_base_site(self) -> str:
        """Ensure a base site is configured and return it.

        Returns:
            The base site ID.

        Raises:
            ValueError: If no base site is configured.
        """
        if not self.session.base_site_id:
            self._raise_no_base_site_error()
        return self.session.base_site_id

    def _resolve_base_site(self, base_site_id: str | None = None) -> str:
        """Resolve the active base site from the override or current session."""
        return base_site_id or self._require_base_site()

    async def _handle_occ_error(self, operation: str, error: OccApiError) -> NoReturn:
        """Handle OCC API errors with context.

        Args:
            operation: The operation being performed (for error messages).
            error: The OCC API error that occurred.

        Raises:
            OccApiError: Always re-raises the error after logging/handling.
        """
        # In the future, we could add logging here
        # For now, just re-raise with context
        raise error


class ServiceError(Exception):
    """Base exception for service layer errors."""

    pass


class CartRequiredError(ServiceError):
    """Raised when a cart is required but doesn't exist in the session."""

    pass


class SessionRequiredError(ServiceError):
    """Raised when session state is required but not available."""

    pass


class ValidationError(ServiceError):
    """Raised when validation of input parameters fails."""

    pass
