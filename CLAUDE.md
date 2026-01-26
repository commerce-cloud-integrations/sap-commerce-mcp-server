# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a FastMCP server that wraps SAP Commerce's OCC (Omni Commerce Connect) REST APIs and ASM (Assisted Service Module) APIs. It provides a simplified interface for AI agents to interact with e-commerce functionality including product discovery, cart management, and customer impersonation.

## Build and Development Commands

```bash
# Install/lock dependencies
uv sync

# Run in stdio mode (for MCP clients)
python -m app.server

# Run in SSE mode (HTTP+SSE on port 8080)
fastmcp serve app/server.py --sse :8080

# Run tests
pytest -q                                    # Full suite (unit + smoke + integration)
pytest tests/test_smoke.py -s                # Smoke tests only
pytest tests/test_integration_live.py -s     # Discovery flow integration tests
pytest tests/test_integration_cart_flow.py -s # Cart lifecycle integration tests

# Lint
ruff check
```

## Architecture

The codebase follows a **mixin-based architecture** that separates concerns by domain:

### Core Components

- **`app/server.py`**: FastMCP server initialization, registers all tools/resources via `register_all()`
- **`app/settings.py`**: Centralized Pydantic settings loaded from environment variables
- **`app/occ_client/`**: OCC API client organized as domain-specific mixins
  - `base.py`: HTTP client with retry logic, OAuth token management, error handling
  - `*.py`: Domain mixins (products, catalogs, carts, asm, stores, categories, basesites)
- **`app/tools/`**: FastMCP tool implementations organized by domain (mirrors occ_client structure)

### OCC Client Pattern

The `OccClient` class (in `app/occ_client/__init__.py`) is a **composite of mixins** that each add domain-specific methods. Each mixin follows the pattern:

```python
class SomeDomainMixin:
    async def get_something(self, ..., base_site_id: str) -> JsonObject:
        return await self.get_json(f"/{base_site_id}/endpoint", params={...})
```

The base client (`OccClientBase`) provides:
- `get_json()`, `post_json()`, `put_json()`, `patch_json()`, `delete()`, `head_metadata()`
- Automatic retry with exponential backoff for 429, 500-504 status codes
- OAuth token caching and refresh (when `use_oauth=True`)
- Structured error handling via `OccApiError`

### Tool Registration Pattern

Each `app/tools/*.py` module has a `register(server: FastMCP)` function that decorates functions with `@mcp.tool()` or `@mcp.resource()`. The central `register_all()` in `app/tools/__init__.py` calls all domain-specific registers.

## Environment Configuration

Copy `.env.example` to `.env` and configure:

- `OCC_BASE_URL`: SAP Commerce OCC endpoint (default: public tenant)
- `OCC_ACCEPT`: Media type for requests (default: `application/json`)
- `OCC_TIMEOUT_SECONDS`: Request timeout
- `OCC_RETRY_ATTEMPTS`: Max retry attempts for transient failures
- `OAUTH_*`: OAuth credentials (optional - when set, enables OAuth2 client credentials flow)

Default flows use the `apparel-uk` base site which supports anonymous cart operations.

## Testing Guidelines

- **Framework**: pytest with pytest-asyncio
- **Integration tests** require network access to OCC endpoints
- Use `structured(result)` helper from `tests/integration_utils.py` to access tool return values
- Async tests must be decorated with `@pytest.mark.asyncio`
- Test files: `test_smoke.py`, `test_integration_live.py`, `test_integration_cart_flow.py`

## Adding New Features

### Adding a new OCC endpoint:

1. Add methods to the appropriate mixin in `app/occ_client/*.py` (or create a new mixin)
2. Create corresponding tools in `app/tools/*.py`
3. Register tools in the domain's `register()` function
4. Add integration tests in `tests/`

### Adding a new domain:

1. Create `app/occ_client/{domain}.py` with a mixin class extending HTTP methods
2. Add the mixin to `OccClient` in `app/occ_client/__init__.py`
3. Create `app/tools/{domain}.py` with tools and a `register()` function
4. Call `register_{domain}_tools(server)` in `app/tools/__init__.py`
5. Add tests in `tests/test_integration_{domain}.py`

## Key Dependencies

- **fastmcp** (>=0.2.0): MCP server framework
- **httpx** (>=0.27.0): Async HTTP client
- **pydantic** (v2): Data validation and settings
- **tenacity** (>=8.2.2): Retry logic with exponential backoff
- **pytest** + **pytest-asyncio**: Async test support

## Important Notes

- All OCC client methods are async
- The server uses a singleton `occ_client` instance initialized at module import
- HTTP client is properly closed via the `lifespan()` context manager in `server.py`
- OAuth tokens are cached and refreshed automatically (60-second buffer before expiry)
- Error responses from OCC are wrapped in `OccApiError` with structured payload information
