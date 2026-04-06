"""Base OCC client with shared HTTP behaviour."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any, Literal, cast

import httpx
from tenacity import AsyncRetrying, retry_if_exception, stop_after_attempt, wait_exponential

from app.models import JsonObject
from app.settings import settings
from app.utils import OccApiError, raise_for_occ_status
from ._shared import (
    RETRY_STATUS_CODES,
    extract_error_payload,
    is_retryable_exception,
    normalize_base_url,
    normalize_path,
    parse_response as decode_response,
)

FORM_URLENCODED = "application/x-www-form-urlencoded"


class OccClientBase:
    """Shared HTTP plumbing for OCC API calls."""

    def __init__(self) -> None:
        self._client = self._create_async_client()
        self._token_lock = asyncio.Lock()
        self._cached_token: tuple[str, datetime] | None = None

    async def aclose(self) -> None:
        """Close the underlying HTTP client."""
        await self._client.aclose()

    async def get_json(
        self,
        path: str,
        *,
        params: dict[str, Any],
        authenticated: bool = True,
        use_client_credentials: bool = False,
    ) -> JsonObject:
        """Perform a GET request and return the decoded JSON payload."""
        return await self._request(
            "GET",
            path,
            params=params,
            authenticated=authenticated,
            use_client_credentials=use_client_credentials,
        )

    async def head_metadata(
        self,
        path: str,
        *,
        params: dict[str, Any],
        authenticated: bool = True,
        use_client_credentials: bool = False,
    ) -> dict[str, Any]:
        """Perform a HEAD request and return response metadata."""
        return await self._request(
            "HEAD",
            path,
            params=params,
            parse_response=False,
            authenticated=authenticated,
            use_client_credentials=use_client_credentials,
        )

    async def post_json(
        self,
        path: str,
        *,
        params: dict[str, Any],
        json_data: dict[str, Any] | list[Any] | None,
        authenticated: bool = True,
        use_client_credentials: bool = False,
    ) -> JsonObject:
        """Perform a POST request with JSON body and return the decoded payload."""
        return await self._request(
            "POST",
            path,
            params=params,
            json_data=json_data,
            authenticated=authenticated,
            use_client_credentials=use_client_credentials,
        )

    async def put_json(
        self,
        path: str,
        *,
        params: dict[str, Any],
        json_data: dict[str, Any] | list[Any] | None,
        authenticated: bool = True,
        use_client_credentials: bool = False,
    ) -> JsonObject:
        """Perform a PUT request with JSON body and return the decoded payload."""
        return await self._request(
            "PUT",
            path,
            params=params,
            json_data=json_data,
            authenticated=authenticated,
            use_client_credentials=use_client_credentials,
        )

    async def patch_json(
        self,
        path: str,
        *,
        params: dict[str, Any],
        json_data: dict[str, Any] | list[Any] | None,
        authenticated: bool = True,
        use_client_credentials: bool = False,
    ) -> JsonObject:
        """Perform a PATCH request with JSON body and return the decoded payload."""
        return await self._request(
            "PATCH",
            path,
            params=params,
            json_data=json_data,
            authenticated=authenticated,
            use_client_credentials=use_client_credentials,
        )

    async def delete(
        self,
        path: str,
        *,
        params: dict[str, Any],
        expect_body: bool = False,
        authenticated: bool = True,
        use_client_credentials: bool = False,
    ) -> JsonObject | dict[str, Any]:
        """Perform a DELETE request, optionally parsing a response body."""
        return await self._request(
            "DELETE",
            path,
            params=params,
            parse_response=expect_body,
            authenticated=authenticated,
            use_client_credentials=use_client_credentials,
        )

    async def _get(self, path: str, *, params: dict[str, Any]) -> JsonObject:
        return await self.get_json(path, params=params)

    async def _head(self, path: str, *, params: dict[str, Any]) -> dict[str, Any]:
        return await self.head_metadata(path, params=params)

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
    ) -> JsonObject | dict[str, Any]:
        """Make a request with a custom base URL (for ASM endpoints)."""
        normalized_path = normalize_path(path)
        # Create a temporary client with the custom base URL
        timeout = httpx.Timeout(settings.occ_timeout_seconds)
        async with httpx.AsyncClient(
            base_url=normalize_base_url(base_url),
            timeout=timeout,
            headers={"Accept": settings.occ_accept},
            verify=settings.occ_ssl_verify,
            cookies=self._client.cookies,
        ) as temp_client:
            retrying = AsyncRetrying(
                stop=stop_after_attempt(settings.occ_retry_attempts),
                wait=wait_exponential(
                    multiplier=1, min=1, max=settings.occ_retry_backoff_max_seconds
                ),
                retry=retry_if_exception(is_retryable_exception),
                reraise=True,
            )

            try:
                async for attempt in retrying:
                    with attempt:
                        headers = await self._build_headers(
                            authenticated=authenticated,
                            use_client_credentials=use_client_credentials,
                        )
                        response = await temp_client.request(
                            method,
                            normalized_path,
                            params=params,
                            headers=headers,
                            json=json_data,
                        )
                        if response.status_code >= 400:
                            if response.status_code in RETRY_STATUS_CODES:
                                response.raise_for_status()
                            raise_for_occ_status(
                                response,
                                payload=extract_error_payload(response),
                            )

                        if parse_response:
                            payload = decode_response(response)
                            self._merge_cookies(temp_client.cookies)
                            return payload
                        self._merge_cookies(temp_client.cookies)
                        return {
                            "status_code": response.status_code,
                            "headers": dict(response.headers),
                        }
            except httpx.HTTPStatusError as exc:
                response = exc.response
                raise_for_occ_status(response, payload=extract_error_payload(response))
            except httpx.TransportError as exc:
                raise OccApiError(
                    f"Transport error while communicating with OCC: {exc}"
                ) from exc

        raise OccApiError("OCC request did not complete successfully")

    def _merge_cookies(self, source: Any) -> None:
        """Merge real httpx cookie jars from temporary base-url clients."""
        if isinstance(source, httpx.Cookies):
            self._client.cookies.update(source)

    async def _request(
        self,
        method: Literal["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE"],
        path: str,
        *,
        params: dict[str, Any],
        parse_response: bool = True,
        json_data: dict[str, Any] | list[Any] | None = None,
        authenticated: bool = True,
        use_client_credentials: bool = False,
    ) -> JsonObject | dict[str, Any]:
        normalized_path = normalize_path(path)
        self._ensure_client()
        retrying = AsyncRetrying(
            stop=stop_after_attempt(settings.occ_retry_attempts),
            wait=wait_exponential(
                multiplier=1, min=1, max=settings.occ_retry_backoff_max_seconds
            ),
            retry=retry_if_exception(is_retryable_exception),
            reraise=True,
        )

        try:
            async for attempt in retrying:
                with attempt:
                    headers = await self._build_headers(
                        authenticated=authenticated,
                        use_client_credentials=use_client_credentials,
                    )
                    response = await self._client.request(
                        method,
                        normalized_path,
                        params=params,
                        headers=headers,
                        json=json_data,
                    )
                    if response.status_code >= 400:
                        if response.status_code in RETRY_STATUS_CODES:
                            response.raise_for_status()
                        raise_for_occ_status(
                            response,
                            payload=extract_error_payload(response),
                        )

                    if parse_response:
                        return decode_response(response)
                    return {
                        "status_code": response.status_code,
                        "headers": dict(response.headers),
                    }
        except httpx.HTTPStatusError as exc:
            response = exc.response
            raise_for_occ_status(response, payload=extract_error_payload(response))
        except httpx.TransportError as exc:
            raise OccApiError(
                f"Transport error while communicating with OCC: {exc}"
            ) from exc

        raise OccApiError("OCC request did not complete successfully")

    async def _build_headers(
        self,
        *,
        authenticated: bool = True,
        use_client_credentials: bool = False,
    ) -> dict[str, str]:
        headers: dict[str, str] = {"Accept": settings.occ_accept}

        if not authenticated:
            return headers

        if settings.use_oauth:
            token = await self._ensure_token(use_client_credentials=use_client_credentials)
            headers["Authorization"] = f"Bearer {token}"
        elif settings.use_basic_auth:
            import base64
            credentials = f"{settings.occ_basic_auth_user}:{settings.occ_basic_auth_password}"
            encoded = base64.b64encode(credentials.encode()).decode()
            headers["Authorization"] = f"Basic {encoded}"
            
        return headers

    async def _ensure_token(self, *, use_client_credentials: bool = False) -> str:
        if not settings.use_oauth:
            raise OccApiError("OAuth credentials are not configured.")

        async with self._token_lock:
            if (
                not use_client_credentials
                and self._cached_token
                and not self._token_expired(self._cached_token)
            ):
                return self._cached_token[0]

            data = self._build_token_request_data(
                use_client_credentials=use_client_credentials
            )
            response = await self._request_oauth_token(data)

            payload = response.json()
            access_token = cast(str | None, payload.get("access_token"))
            expires_in = payload.get("expires_in", 0)
            if not access_token:
                raise OccApiError("OAuth token response missing access_token", payload=payload)

            expires_at = datetime.now(UTC) + timedelta(seconds=int(expires_in or 0))
            if not use_client_credentials:
                self._cached_token = (access_token, expires_at)
            return access_token

    def _build_token_request_data(
        self,
        *,
        use_client_credentials: bool,
    ) -> dict[str, str]:
        if (
            not use_client_credentials
            and settings.oauth_username
            and settings.oauth_password
        ):
            data = {
                "grant_type": "password",
                "client_id": settings.oauth_client_id or "",
                "client_secret": settings.oauth_client_secret or "",
                "username": settings.oauth_username,
                "password": settings.oauth_password,
            }
        else:
            data = {
                "grant_type": "client_credentials",
                "client_id": settings.oauth_client_id or "",
                "client_secret": settings.oauth_client_secret or "",
            }

        data["scope"] = self._resolve_oauth_scope(data["grant_type"])
        return data

    def _resolve_oauth_scope(self, grant_type: str) -> str:
        if settings.oauth_scope:
            return settings.oauth_scope
        return "basic" if grant_type == "password" else "extended"

    async def _request_oauth_token(self, data: dict[str, str]) -> httpx.Response:
        """Request an OAuth token using the most compatible credential strategy."""
        request_variants = self._build_oauth_request_variants(data)

        last_response: httpx.Response | None = None
        for request_kwargs in request_variants:
            response = await self._client.post(**request_kwargs)
            last_response = response
            if response.status_code < 400:
                return response

        assert last_response is not None
        payload = extract_error_payload(last_response)
        raise OccApiError(
            "Failed to obtain OAuth token",
            status_code=last_response.status_code,
            payload=payload,
        )

    def _build_oauth_request_variants(self, data: dict[str, str]) -> list[dict[str, Any]]:
        request_variants = [
            self._token_request_variant(str(settings.oauth_token_url), data),
            self._token_request_variant(
                str(settings.oauth_token_url),
                self._strip_client_credentials(data),
                use_basic_client_auth=True,
            ),
        ]

        if data.get("grant_type") != "password" or not settings.default_base_site:
            return request_variants

        login_url = f"{settings.oauth_token_url}?forLogin=true"
        login_data = {**data, "site": settings.default_base_site}
        request_variants.extend(
            [
                self._token_request_variant(login_url, login_data),
                self._token_request_variant(
                    login_url,
                    self._strip_client_credentials(login_data),
                    use_basic_client_auth=True,
                ),
            ]
        )
        return request_variants

    def _token_request_variant(
        self,
        url: str,
        data: dict[str, str],
        *,
        use_basic_client_auth: bool = False,
    ) -> dict[str, Any]:
        request_kwargs: dict[str, Any] = {
            "url": url,
            "data": data,
            "headers": {"Content-Type": FORM_URLENCODED},
        }
        if use_basic_client_auth:
            request_kwargs["auth"] = (
                settings.oauth_client_id or "",
                settings.oauth_client_secret or "",
            )
        return request_kwargs

    @staticmethod
    def _strip_client_credentials(data: dict[str, str]) -> dict[str, str]:
        return {
            key: value
            for key, value in data.items()
            if key not in {"client_id", "client_secret"}
        }

    def _token_expired(self, token_info: tuple[str, datetime]) -> bool:
        _, expires_at = token_info
        return datetime.now(UTC) + timedelta(seconds=60) >= expires_at

    def _create_async_client(self) -> httpx.AsyncClient:
        timeout = httpx.Timeout(settings.occ_timeout_seconds)
        return httpx.AsyncClient(
            base_url=normalize_base_url(str(settings.occ_base_url)),
            timeout=timeout,
            headers={"Accept": settings.occ_accept},
            verify=settings.occ_ssl_verify,
        )

    def _ensure_client(self) -> None:
        if getattr(self._client, "is_closed", False):
            self._client = self._create_async_client()
