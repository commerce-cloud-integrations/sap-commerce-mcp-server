"""Shared protocol types for OCC HTTP-capable clients."""

from __future__ import annotations

from typing import Any, Literal, Protocol

from app.models import JsonObject


class SupportsOccHttp(Protocol):
    @staticmethod
    def _requires_auth(user_id: str) -> bool: ...

    @staticmethod
    def _requires_client_credentials(user_id: str) -> bool: ...

    async def get_json(
        self,
        path: str,
        *,
        params: dict[str, Any],
        authenticated: bool = True,
        use_client_credentials: bool = False,
    ) -> JsonObject: ...

    async def head_metadata(
        self,
        path: str,
        *,
        params: dict[str, Any],
        authenticated: bool = True,
        use_client_credentials: bool = False,
    ) -> dict[str, Any]: ...

    async def post_json(
        self,
        path: str,
        *,
        params: dict[str, Any],
        json_data: dict[str, Any] | list[Any] | None,
        authenticated: bool = True,
        use_client_credentials: bool = False,
    ) -> JsonObject: ...

    async def put_json(
        self,
        path: str,
        *,
        params: dict[str, Any],
        json_data: dict[str, Any] | list[Any] | None,
        authenticated: bool = True,
        use_client_credentials: bool = False,
    ) -> JsonObject: ...

    async def patch_json(
        self,
        path: str,
        *,
        params: dict[str, Any],
        json_data: dict[str, Any] | list[Any] | None,
        authenticated: bool = True,
        use_client_credentials: bool = False,
    ) -> JsonObject: ...

    async def delete(
        self,
        path: str,
        *,
        params: dict[str, Any],
        expect_body: bool = False,
        authenticated: bool = True,
        use_client_credentials: bool = False,
    ) -> JsonObject | dict[str, Any]: ...

    async def _request_with_base_url(
        self,
        base_url: str,
        method: Literal["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE"],
        path: str,
        *,
        params: dict[str, Any],
        parse_response: bool = True,
        json_data: dict[str, Any] | list[Any] | None = None,
        authenticated: bool = True,
        use_client_credentials: bool = False,
    ) -> JsonObject | dict[str, Any]: ...
