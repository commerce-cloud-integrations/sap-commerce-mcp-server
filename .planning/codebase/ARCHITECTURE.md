# Architecture

**Analysis Date:** 2025-01-23

## Pattern Overview

**Overall:** Layered MCP Server with Mixin-Based API Client

**Key Characteristics:**
- FastMCP framework provides MCP protocol implementation (tools, resources, transports)
- Domain-specific mixins compose a single HTTP client for all OCC API calls
- Tools layer translates MCP tool calls to OCC client method calls
- Singleton client instance shared across all tool invocations
- Async-first design using httpx for HTTP operations

## Layers

**MCP Server Layer:**
- Purpose: Expose functionality via Model Context Protocol
- Location: `app/server.py`
- Contains: FastMCP server initialization, lifespan management, custom routes
- Depends on: Tools layer, OCC client singleton
- Used by: MCP clients (stdio or SSE transport)

**Tools Layer:**
- Purpose: Define MCP tools with parameter validation and progress reporting
- Location: `app/tools/`
- Contains: Tool functions decorated with `@server.tool()`, organized by domain
- Depends on: OCC client, shared utilities, Pydantic for validation
- Used by: MCP Server layer (via `register_all()`)

**OCC Client Layer:**
- Purpose: HTTP communication with SAP Commerce OCC APIs
- Location: `app/occ_client/`
- Contains: Base HTTP client and domain-specific mixins
- Depends on: Settings, httpx, tenacity for retries
- Used by: Tools layer

**Configuration Layer:**
- Purpose: Centralized environment-based configuration
- Location: `app/settings.py`
- Contains: Pydantic Settings class with env var loading
- Depends on: pydantic-settings, python-dotenv
- Used by: OCC client, tools (via `settings` singleton)

**Shared Utilities:**
- Purpose: Type definitions, error handling, helper functions
- Location: `app/models.py`, `app/utils.py`
- Contains: Type aliases (`JsonObject`), `OccApiError` exception, param helpers
- Depends on: Nothing (leaf modules)
- Used by: OCC client, tools

## Data Flow

**MCP Tool Invocation:**

1. MCP client sends tool call (e.g., `products.get`)
2. FastMCP routes to registered tool function in `app/tools/products.py`
3. Tool validates parameters via Pydantic annotations
4. Tool calls corresponding `occ_client` method (e.g., `occ_client.get_product()`)
5. OCC client builds HTTP request with auth headers and retries
6. Response JSON returned through layers back to MCP client

**OAuth Token Flow:**

1. First request triggers `_ensure_token()` in base client
2. Token lock prevents concurrent token fetches
3. Client credentials POST to OAuth token URL
4. Token cached with expiry (60-second buffer for refresh)
5. Subsequent requests use cached token until near-expiry

**State Management:**
- Single `occ_client` instance at `app/occ_client/__init__.py:28`
- Single `settings` instance at `app/settings.py:72`
- OAuth token cached in client instance (`_cached_token`)
- HTTP client lifecycle managed via FastMCP lifespan context

## Key Abstractions

**OccClient (Composite):**
- Purpose: Single interface for all OCC API operations
- Examples: `app/occ_client/__init__.py`
- Pattern: Multiple inheritance from domain mixins + base class

**OccClientBase:**
- Purpose: Shared HTTP behavior (request, retry, auth, error handling)
- Examples: `app/occ_client/base.py`
- Pattern: Template method (private `_request` called by public methods)

**Domain Mixins:**
- Purpose: Group related API endpoints by business domain
- Examples: `app/occ_client/products.py`, `app/occ_client/carts.py`
- Pattern: Protocol-based mixin (uses `SupportsOccHttp` for type safety)

**Tool Registration:**
- Purpose: Organize tool definitions and attach to server
- Examples: `app/tools/products.py`, `app/tools/carts.py`
- Pattern: Each module has `register(server: FastMCP)` function with nested tool definitions

**OccApiError:**
- Purpose: Structured error from OCC API failures
- Examples: `app/utils.py`
- Pattern: Custom exception with status code and payload for debugging

## Entry Points

**Stdio Transport (MCP clients):**
- Location: `app/server.py:51-53` (`run_stdio()`)
- Triggers: `python -m app.server`
- Responsibilities: Initialize server, register tools, run stdio transport

**SSE Transport (HTTP):**
- Location: `app/server.py` (via fastmcp CLI)
- Triggers: `fastmcp serve app/server.py --sse :8080`
- Responsibilities: Same as stdio but with HTTP+SSE transport

**Health Check:**
- Location: `app/server.py:46-48`
- Triggers: `GET /health`
- Responsibilities: Return server status and configured base URL

**Module Import:**
- Location: `app/server.py`
- Triggers: Import of server module
- Responsibilities: Create FastMCP instance, register all tools, create `occ_client` singleton

## Error Handling

**Strategy:** Structured exceptions with context, caught and converted to MCP ToolError

**Patterns:**
- `OccApiError` captures HTTP status code and response payload
- `handle_occ_error()` in `app/tools/common.py` logs error via context and raises `ToolError`
- Retryable errors (429, 5xx) handled automatically by tenacity retry logic
- Non-retryable HTTP errors (4xx except 429) immediately raise `OccApiError`

**Error Flow:**
```
OCC API Error Response
    -> httpx.Response with status >= 400
    -> OccApiError(message, status_code, payload)
    -> handle_occ_error(ctx, tool_name, error)
    -> ctx.error() logs the error
    -> ToolError raised to MCP client
```

## Cross-Cutting Concerns

**Logging:**
- MCP Context provides `ctx.error()` for tool-level logging
- No standalone logging framework; errors flow through MCP context

**Validation:**
- Pydantic `Annotated[..., Field(...)]` on tool parameters
- `min_length`, `ge`, `examples` constraints on fields
- Settings validated via `pydantic-settings` on load

**Authentication:**
- OAuth2 client credentials flow (optional, enabled by env vars)
- Token caching with lock to prevent concurrent fetches
- 60-second expiry buffer ensures proactive refresh

**Retry Logic:**
- Exponential backoff via tenacity
- Retries on: 429 (rate limit), 500, 502, 503, 504
- Configurable max attempts and backoff ceiling via settings

**Request Timeout:**
- Configurable via `OCC_TIMEOUT_SECONDS` (default 30s)
- Applied to all HTTP operations via httpx.Timeout

---

*Architecture analysis: 2025-01-23*
