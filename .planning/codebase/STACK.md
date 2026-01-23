# Technology Stack

**Analysis Date:** 2026-01-23

## Languages

**Primary:**
- Python 3.13+ - All application code, tests, and tooling

**Secondary:**
- None

## Runtime

**Environment:**
- Python 3.13 (minimum required)
- Docker-based deployment option via `python:3.13-slim` image

**Package Manager:**
- uv (Astral) - Modern Python package manager
- Lockfile: `uv.lock` present (155KB, comprehensive dependency lock)

## Frameworks

**Core:**
- FastMCP >=0.2.0 - MCP (Model Context Protocol) server framework for AI agent interactions
- Starlette (via FastMCP) - ASGI web framework for HTTP/SSE transport

**HTTP Client:**
- httpx >=0.27.0 - Async HTTP client for OCC API calls

**Configuration:**
- Pydantic >=2.6.0 - Data validation and type coercion
- pydantic-settings >=2.2.1 - Environment-based settings management
- python-dotenv >=1.0.1 - .env file loading

**Resilience:**
- tenacity >=8.2.2 - Retry logic with exponential backoff

**Testing:**
- pytest >=8.1.0 - Test runner
- pytest-asyncio >=0.23.0 - Async test support

**Linting:**
- ruff >=0.4.0 - Fast Python linter/formatter

## Key Dependencies

**Critical:**
- `fastmcp` - Core MCP server implementation; provides `FastMCP`, `Context`, `@server.tool()` decorators
- `httpx` - All external HTTP communication; async client with timeout/retry support
- `pydantic` - All settings validation, tool parameter validation via `Field` annotations

**Infrastructure:**
- `tenacity` - Retry decorator for transient HTTP failures (429, 5xx)
- `python-dotenv` - Loads `.env` at startup via `load_dotenv()` in `app/settings.py`

## Configuration

**Environment:**
- All config via environment variables or `.env` file
- Settings class in `app/settings.py` with Pydantic validation
- Key configs:
  - `OCC_BASE_URL` - SAP Commerce OCC endpoint (required for non-local)
  - `OCC_TIMEOUT_SECONDS` - HTTP timeout (default: 30)
  - `OCC_RETRY_ATTEMPTS` - Max retry count (default: 3)
  - `OAUTH_*` - OAuth2 client credentials (optional)

**Build:**
- `pyproject.toml` - Project metadata and dependencies
- `uv.lock` - Locked dependency versions
- `Dockerfile` - Container build configuration

## Platform Requirements

**Development:**
- Python 3.13+
- uv package manager
- Network access to SAP Commerce OCC endpoint

**Production:**
- Docker container recommended
- Port 8080 for SSE transport
- Environment variables for OCC and OAuth configuration

## Transport Modes

**stdio:**
- Default MCP transport for local AI client integration
- Run: `python -m app.server`

**SSE (HTTP + Server-Sent Events):**
- HTTP transport for network deployment
- Run: `fastmcp serve app/server.py --sse :8080`
- Health check: `GET /health`

---

*Stack analysis: 2026-01-23*
