"""Utility helpers shared across the MCP server."""

from __future__ import annotations

from typing import Any, Mapping


class OccApiError(RuntimeError):
    """Base class for OCC API errors."""

    def __init__(self, message: str, *, status_code: int | None = None, payload: Any | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload

    def to_dict(self) -> dict[str, Any]:
        """Provide a JSON-serializable representation of the error."""
        data: dict[str, Any] = {"error_message": str(self)}
        if self.status_code is not None:
            data["status_code"] = self.status_code
        if self.payload is not None:
            data["payload"] = self.payload
        return data


class ResourceNotFoundError(OccApiError):
    """Raised when a requested resource (product, cart, etc.) is not found (404)."""
    pass


class InvalidCredentialsError(OccApiError):
    """Raised when authentication fails or access is denied (401/403)."""
    pass


class CartValidationError(OccApiError):
    """Raised when a cart operation fails due to validation rules (400)."""
    pass


class StockLevelError(OccApiError):
    """Raised when there is insufficient stock for a request."""
    pass


def raise_for_occ_status(response: Any, payload: Any = None) -> None:
    """Raise a specific OccApiError subclass based on the response status code.
    
    Args:
        response: The HTTP response object (must have .status_code).
        payload: Optional error payload from the response body.
    """
    status = response.status_code
    
    if status == 404:
        raise ResourceNotFoundError(
            f"Resource not found (404): {payload}", 
            status_code=status, 
            payload=payload
        )
    elif status in (401, 403):
        raise InvalidCredentialsError(
            f"Access denied ({status}): {payload}", 
            status_code=status, 
            payload=payload
        )
    elif status == 400:
        # We could inspect payload for specific cart/stock errors here
        raise CartValidationError(
            f"Validation error (400): {payload}", 
            status_code=status, 
            payload=payload
        )
    
    # Fallback for other errors
    raise OccApiError(
        f"OCC request failed with status {status}", 
        status_code=status, 
        payload=payload
    )


def coalesce_fields(fields: str | None, default: str) -> str:
    """Return the provided fields value if present, otherwise fall back to the default."""
    if fields and fields.strip():
        return fields.strip()
    return default


def clean_params(params: Mapping[str, Any]) -> dict[str, Any]:
    """Remove keys whose values are ``None`` while preserving falsy values like 0."""
    return {key: value for key, value in params.items() if value is not None}
