# Coding Conventions

**Analysis Date:** 2026-01-23

## Naming Patterns

**Files:**
- Lowercase with underscores for modules: `occ_client.py`, `base_sites.py`
- Domain-specific naming: file names match domain area (e.g., `products.py`, `carts.py`, `asm.py`)

**Functions:**
- snake_case for all functions: `get_product()`, `handle_occ_error()`, `reset_occ_client()`
- Async functions use same convention: `async def get_json()`, `async def aclose()`
- Getters prefixed with `get_`: `get_catalogs()`, `get_cart()`, `get_product_stock()`
- Actions use verb prefixes: `create_cart()`, `delete_cart()`, `add_cart_entry()`
- Boolean helpers: `_is_retryable_exception()`, `_token_expired()`

**Variables:**
- snake_case for all variables: `base_site_id`, `product_code`, `cart_guid`
- Private members prefixed with underscore: `self._client`, `self._token_lock`, `self._cached_token`
- Constants in UPPER_SNAKE_CASE: `RETRY_STATUS_CODES`, `DEFAULT_OCC_BASE_URL`, `TARGET_BASE_SITE`

**Types:**
- PascalCase for classes: `OccClient`, `OccClientBase`, `ProductsMixin`, `Settings`
- Type aliases use PascalCase: `JsonObject`, `JsonValue`
- Protocols use PascalCase with descriptive names: `SupportsOccHttp`

**MCP Tools:**
- Dot-notation for tool names: `"products.get"`, `"carts.create"`, `"cartEntries.add"`
- Domain prefix followed by action: `basesites.list`, `catalogs.get`, `asm.customer360`

## Code Style

**Formatting:**
- Tool: ruff (configured in dev dependencies)
- Line length: Default (88 characters implied by ruff defaults)
- Indentation: 4 spaces

**Linting:**
- Tool: ruff (>=0.4.0)
- Key rules observed:
  - `BLE001` exception suppression allowed with comment: `# noqa: BLE001 - fallback to raw text`
  - Type annotations required on all public functions
  - Future annotations import at top of every module

**Docstrings:**
- Triple-quoted strings for module docstrings
- Single-line docstrings for simple functions
- Example from `app/utils.py`:
```python
"""Utility helpers shared across the MCP server."""

def coalesce_fields(fields: str | None, default: str) -> str:
    """Return the provided fields value if present, otherwise fall back to the default."""
```

## Import Organization

**Order:**
1. Future annotations: `from __future__ import annotations`
2. Standard library: `asyncio`, `datetime`, `typing`, `pathlib`, `functools`
3. Third-party packages: `httpx`, `pydantic`, `tenacity`, `fastmcp`
4. Local application imports: `from app.models import JsonObject`

**Pattern from `app/occ_client/base.py`:**
```python
from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any, Literal, Protocol

import httpx
from tenacity import AsyncRetrying, retry_if_exception, stop_after_attempt, wait_exponential

from app.models import JsonObject
from app.settings import settings
from app.utils import OccApiError
```

**Relative imports:**
- Used within packages: `from .base import SupportsOccHttp`
- Explicit relative imports for sibling modules: `from .common import handle_occ_error`

**Path Aliases:**
- None configured; use absolute imports from `app.*`

## Type Annotations

**All public functions require type annotations:**
```python
async def get_product(
    self: SupportsOccHttp,
    base_site_id: str,
    product_code: str,
    *,
    fields: str | None = None,
) -> JsonObject:
```

**Use union syntax with `|` (Python 3.10+):**
- `str | None` instead of `Optional[str]`
- `dict[str, Any] | list[Any] | None` for complex unions

**Use `Annotated` for MCP tool parameters:**
```python
from typing import Annotated
from pydantic import Field

base_site_id: Annotated[
    str,
    Field(description="OCC base site identifier.", min_length=1, examples=["powertools-spa"]),
]
```

**Protocol for mixin typing:**
```python
class SupportsOccHttp(Protocol):
    async def get_json(self, path: str, *, params: dict[str, Any]) -> JsonObject: ...
```

## Error Handling

**Custom exception class:**
- Location: `app/utils.py`
- Class: `OccApiError(RuntimeError)`
- Contains: `status_code`, `payload`, `to_dict()` method

**Pattern for OCC client errors:**
```python
if response.status_code >= 400:
    if response.status_code in RETRY_STATUS_CODES:
        response.raise_for_status()  # Triggers retry
    raise OccApiError(
        f"OCC request failed with status {response.status_code}",
        status_code=response.status_code,
        payload=self._extract_error_payload(response),
    )
```

**Pattern for tool error handling:**
```python
try:
    payload = await occ_client.get_product(...)
except OccApiError as error:
    await handle_occ_error(ctx, "products.get", error)
```

**Error handler in `app/tools/common.py`:**
```python
async def handle_occ_error(ctx: Context, tool_name: str, error: OccApiError) -> NoReturn:
    """Log OCC API errors and re-raise as ToolError."""
    await ctx.error(f"{tool_name} failed: {error}", extra=error.to_dict())
    raise ToolError(str(error)) from error
```

**Retry logic:**
- Retryable status codes: `{429, 500, 502, 503, 504}`
- Transport errors are retryable
- Uses tenacity with exponential backoff

## Logging

**Framework:** FastMCP Context logging

**Patterns:**
- Progress reporting: `await ctx.report_progress(0, total=1, message="Fetching product")`
- Error logging: `await ctx.error(f"{tool_name} failed: {error}", extra=error.to_dict())`
- Info logging: `await ctx.info("categories.products completed", extra=params)`

**No direct use of Python logging module in application code.**

## Comments

**When to Comment:**
- Inline comments for suppressing linter rules: `# noqa: BLE001 - fallback to raw text`
- Type ignore comments when needed: `# type: ignore[misc]`

**JSDoc/TSDoc:**
- Not applicable (Python project)

**Docstrings preferred over comments for explaining function purpose.**

## Function Design

**Size:**
- Functions kept focused on single responsibility
- Longest functions are ~50 lines (e.g., `_request` method)

**Parameters:**
- Use keyword-only parameters with `*` separator for optional arguments:
```python
async def get_product(
    self: SupportsOccHttp,
    base_site_id: str,
    product_code: str,
    *,
    fields: str | None = None,
) -> JsonObject:
```

**Default values:**
- `None` for optional parameters
- Meaningful defaults where appropriate: `user_id: str = "anonymous"`

**Return Values:**
- Return `JsonObject` (alias for `Dict[str, Any]`) for API responses
- Return `dict[str, Any]` for metadata responses (HEAD requests, deletions)
- Use `NoReturn` type hint for functions that always raise

## Module Design

**Exports:**
- Use `__all__` for package-level exports: `__all__ = ["OccClient", "occ_client"]`
- Explicit re-exports in `__init__.py`

**Barrel Files:**
- `app/occ_client/__init__.py` aggregates all mixins into composite client
- `app/tools/__init__.py` provides `register_all()` function

**Mixin Pattern:**
```python
class ProductsMixin:
    async def get_product(self: SupportsOccHttp, ...) -> JsonObject:
        ...

class OccClient(
    ProductsMixin,
    CartsMixin,
    # ... other mixins
    OccClientBase,
):
    """Composite OCC client exposing all supported endpoints."""
```

**Tool Registration Pattern:**
```python
def register(server: FastMCP) -> None:
    """Register product tools on the FastMCP server."""

    @server.tool("products.get", description="Retrieve product details by code.")
    async def products_get(...) -> JsonObject:
        ...
```

## Async Patterns

**All OCC client methods are async:**
```python
async def get_json(self, path: str, *, params: dict[str, Any]) -> JsonObject:
    return await self._request("GET", path, params=params)
```

**Context managers for resource cleanup:**
```python
@asynccontextmanager
async def lifespan(_: FastMCP) -> AsyncIterator[None]:
    try:
        yield
    finally:
        await occ_client.aclose()
```

**Lock for thread-safe token management:**
```python
async with self._token_lock:
    if self._cached_token and not self._token_expired(self._cached_token):
        return self._cached_token[0]
```

## Pydantic Conventions

**Settings class pattern:**
```python
class Settings(BaseSettings):
    occ_base_url: AnyHttpUrl = Field(
        DEFAULT_OCC_BASE_URL,
        alias="OCC_BASE_URL",
        validation_alias="OCC_BASE_URL",
    )

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @computed_field
    @property
    def use_oauth(self) -> bool:
        return bool(self.oauth_token_url and self.oauth_client_id)
```

**Field validation:**
```python
@field_validator("oauth_token_url", mode="before")
@classmethod
def _empty_string_to_none(cls, value: Any) -> Any:
    if isinstance(value, str) and not value.strip():
        return None
    return value
```

---

*Convention analysis: 2026-01-23*
