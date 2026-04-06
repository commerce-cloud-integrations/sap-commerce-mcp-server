"""Small shared helpers for OCC/ASM client plumbing."""

from __future__ import annotations

from typing import Any, cast

import httpx

from app.models import JsonObject
from app.settings import settings
from app.utils import OccApiError

RETRY_STATUS_CODES: set[int] = {429, 500, 502, 503, 504}


def is_retryable_exception(exc: BaseException) -> bool:
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in RETRY_STATUS_CODES
    return isinstance(exc, httpx.TransportError)


def parse_response(response: httpx.Response) -> JsonObject:
    if settings.accepts_json:
        if not response.content or not response.content.strip():
            return {}
        try:
            return cast(JsonObject, response.json())
        except ValueError as exc:
            raise OccApiError(
                "Failed to decode JSON response from OCC",
                status_code=response.status_code,
                payload=response.text,
            ) from exc
    return {
        "raw": response.text,
        "content_type": response.headers.get("content-type"),
    }


def extract_error_payload(response: httpx.Response) -> Any:
    if "application/json" in response.headers.get("content-type", ""):
        try:
            return response.json()
        except Exception:  # noqa: BLE001 - fallback to raw text
            return response.text
    return response.text


def normalize_path(path: str) -> str:
    return path.lstrip("/")


def normalize_base_url(base_url: str) -> str:
    return base_url.rstrip("/") + "/"
