# Codebase Concerns

**Analysis Date:** 2026-01-23

## Tech Debt

**Missing Input Validation on Tool Payloads:**
- Issue: Tool parameters like `entry`, `cart`, `query`, and `customer` accept `dict[str, Any]` without schema validation. Invalid payloads pass through to OCC API which then returns errors.
- Files: `app/tools/carts.py` (lines 55, 136, 183, 208), `app/tools/asm.py` (lines 35, 58, 93, 122)
- Impact: Poor error messages when malformed payloads sent; debugging burden shifts to users
- Fix approach: Define Pydantic models for OrderEntry, CartWsDTO, Customer360Request, CustomerSearchInput payloads and validate before API calls

**Weak Type Aliases:**
- Issue: `JsonObject = Dict[str, Any]` and `JsonValue = Any` provide no type safety. All API responses are untyped dictionaries.
- Files: `app/models.py` (lines 7-8)
- Impact: No IDE autocompletion, runtime errors when accessing missing keys, no compile-time validation
- Fix approach: Define TypedDict or Pydantic models for common OCC response shapes (Cart, Product, Catalog, etc.)

**Global Singleton Client Pattern:**
- Issue: `occ_client = OccClient()` instantiated at module import time creates testing complexity and prevents multiple client configurations
- Files: `app/occ_client/__init__.py` (line 28)
- Impact: Tests must call `reset_occ_client()` to get fresh HTTP sessions; no support for multiple OCC tenants
- Fix approach: Use dependency injection or factory pattern; pass client as parameter to tools

**Missing docs Directory:**
- Issue: `DOCS_PATH` in server.py references `docs/api-docs.json` which does not exist
- Files: `app/server.py` (line 17)
- Impact: The `occ/docs` resource returns a path to a non-existent file
- Fix approach: Either add the OpenAPI spec file or remove the resource registration

## Known Bugs

**Unreachable Code After handle_occ_error:**
- Symptoms: Code after exception handling is unreachable when error occurs
- Files: All `app/tools/*.py` files - e.g., `app/tools/carts.py` (lines 44-45 after line 43)
- Trigger: When `OccApiError` is raised, `handle_occ_error` raises `ToolError`, but subsequent progress reporting still exists
- Workaround: Currently harmless as `handle_occ_error` always raises, but code is misleading

**Potential UnboundLocalError in Tests:**
- Symptoms: `probe_cart_guid` may be referenced before assignment
- Files: `tests/test_integration_cart_flow.py` (line 69)
- Trigger: If cart creation fails before `probe_cart_guid` is assigned
- Workaround: Check uses `"probe_cart_guid" in locals()` which is fragile

## Security Considerations

**OAuth Credentials in Memory:**
- Risk: OAuth client_secret and access_token stored in plain memory; tokens cached without encryption
- Files: `app/occ_client/base.py` (lines 69, 249, 270), `app/settings.py` (line 35)
- Current mitigation: Tokens expire and refresh automatically
- Recommendations: Use secure credential storage in production; consider encrypting cached tokens

**No Input Sanitization on Path Parameters:**
- Risk: User-provided `base_site_id`, `user_id`, `cart_id`, `product_code` inserted directly into URL paths
- Files: All `app/occ_client/*.py` mixins - e.g., `app/occ_client/carts.py` (lines 34, 56, 68, 77)
- Current mitigation: httpx handles URL encoding
- Recommendations: Add explicit validation for path segment characters; reject suspicious patterns

**Default to localhost in Production:**
- Risk: `DEFAULT_OCC_BASE_URL = "https://localhost:9002/occ/v2"` could expose local services if env not properly configured
- Files: `app/settings.py` (line 14)
- Current mitigation: None
- Recommendations: Require explicit OCC_BASE_URL; fail startup if not provided

## Performance Bottlenecks

**No Request Caching:**
- Problem: Every tool call hits the OCC API; repeated calls for same data waste resources
- Files: `app/occ_client/base.py` (entire request flow)
- Cause: No caching layer for GET requests
- Improvement path: Add TTL-based cache for catalog, product, and store data (immutable/slowly changing)

**Synchronous OAuth Token Refresh:**
- Problem: Token refresh blocks the request that triggers it
- Files: `app/occ_client/base.py` (lines 237-271)
- Cause: Token refreshed only when expired, holding lock during network call
- Improvement path: Proactively refresh tokens before expiry in background task

**No Connection Pooling Configuration:**
- Problem: Default httpx connection pool settings may not be optimal for high concurrency
- Files: `app/occ_client/base.py` (lines 277-283)
- Cause: No limits configuration on AsyncClient
- Improvement path: Configure `limits=httpx.Limits()` with appropriate pool sizes

## Fragile Areas

**Tool Error Handling Pattern:**
- Files: `app/tools/carts.py`, `app/tools/asm.py`, `app/tools/products.py`, etc.
- Why fragile: Every tool repeats identical try/except pattern with progress reporting; easy to miss or implement incorrectly
- Safe modification: Extract into decorator or context manager
- Test coverage: Only integration tests; no unit tests for error paths

**Mixin Composition Order:**
- Files: `app/occ_client/__init__.py` (lines 15-24)
- Why fragile: MRO (Method Resolution Order) depends on mixin listing order; `OccClientBase` must be last
- Safe modification: Add comment explaining MRO requirement; consider alternative composition
- Test coverage: No test verifies correct method resolution

**settings Module Import Side Effect:**
- Files: `app/settings.py` (lines 12, 72)
- Why fragile: `load_dotenv()` and `settings = get_settings()` execute at import; test isolation requires care
- Safe modification: Use explicit initialization; avoid module-level side effects
- Test coverage: Tests work around this with environment manipulation

## Scaling Limits

**Single Client Instance:**
- Current capacity: One OCC backend per server instance
- Limit: Cannot connect to multiple SAP Commerce tenants
- Scaling path: Refactor to support multiple clients keyed by tenant ID

**No Rate Limiting:**
- Current capacity: Unlimited requests to OCC API
- Limit: May trigger OCC backend rate limits or overload
- Scaling path: Add client-side rate limiting with token bucket or leaky bucket

## Dependencies at Risk

**fastmcp Version Pinning:**
- Risk: `fastmcp>=0.2.0` allows any future version; breaking changes could occur
- Impact: Deployment failures after dependency update
- Migration plan: Pin to specific minor version (e.g., `fastmcp>=0.2.0,<0.3.0`)

**Python 3.13 Requirement:**
- Risk: `requires-python = ">=3.13"` limits deployment environments
- Impact: Cannot run on older Python versions common in enterprise
- Migration plan: Test compatibility with Python 3.11/3.12; relax version if compatible

## Missing Critical Features

**No Logging Infrastructure:**
- Problem: No structured logging; only error context passed via `ctx.error()`
- Blocks: Production debugging, audit trails, performance monitoring

**No Health Check with OCC Connectivity:**
- Problem: `/health` endpoint only returns static config; doesn't verify OCC connectivity
- Blocks: Proper readiness probes in Kubernetes deployments

**No Request Tracing:**
- Problem: No correlation IDs or distributed tracing headers
- Blocks: End-to-end request tracking across MCP client and OCC backend

## Test Coverage Gaps

**No Unit Tests:**
- What's not tested: Individual mixin methods, error handling paths, retry logic
- Files: `app/occ_client/*.py`, `app/tools/*.py`
- Risk: Regressions in error handling or retry logic go unnoticed
- Priority: High

**No Mock-based Tests:**
- What's not tested: Behavior when OCC returns various error codes, malformed responses
- Files: `app/occ_client/base.py`
- Risk: Edge cases in error extraction, retry decisions untested
- Priority: High

**OAuth Flow Not Tested:**
- What's not tested: Token acquisition, refresh, expiry handling, concurrent token refresh
- Files: `app/occ_client/base.py` (lines 237-275)
- Risk: OAuth failures in production discovered late
- Priority: Medium

**ASM Tools Require Auth:**
- What's not tested: ASM endpoints in integration tests (require OAuth)
- Files: `app/tools/asm.py`
- Risk: ASM functionality untested against real backend
- Priority: Medium

---

*Concerns audit: 2026-01-23*
