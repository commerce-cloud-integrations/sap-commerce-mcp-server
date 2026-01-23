# External Integrations

**Analysis Date:** 2026-01-23

## APIs & External Services

**SAP Commerce OCC (Omni Commerce Connect):**
- Primary integration - wraps SAP Commerce REST APIs
- SDK/Client: Custom `OccClient` in `app/occ_client/`
- Base URL: `OCC_BASE_URL` env var (default: `https://localhost:9002/occ/v2`)
- Auth: OAuth2 client credentials or anonymous access

**SAP Commerce ASM (Assisted Service Module):**
- Customer impersonation and 360-degree views
- Integrated via `AsmMixin` in `app/occ_client/asm.py`
- Endpoints: `/customers`, `/customers/search`, `/customers/suggestions/search`, `/users/{userId}/customer360`

## OCC API Domains

**Base Sites:** `app/occ_client/basesites.py`
- `GET /basesites` - List available commerce sites

**Catalogs:** `app/occ_client/catalogs.py`
- `GET /{baseSiteId}/catalogs` - List catalogs
- `GET /{baseSiteId}/catalogs/{catalogId}` - Get catalog details
- `GET /{baseSiteId}/catalogs/{catalogId}/{catalogVersionId}` - Get catalog version

**Categories:** `app/occ_client/categories.py`
- `GET /{baseSiteId}/categories/{categoryId}/products` - Products in category

**Products:** `app/occ_client/products.py`
- `GET /{baseSiteId}/products/{productCode}` - Product details
- `GET /{baseSiteId}/products/{productCode}/stock` - Stock levels
- `HEAD /{baseSiteId}/products/{productCode}/stock` - Stock count metadata

**Stores:** `app/occ_client/stores.py`
- `GET /{baseSiteId}/stores` - List stores
- `GET /{baseSiteId}/stores/{storeId}` - Store details

**Carts:** `app/occ_client/carts.py`
- Full CRUD for carts and cart entries
- Anonymous and authenticated user support
- Endpoints: `/{baseSiteId}/users/{userId}/carts/*`

## Data Storage

**Databases:**
- None - Stateless service, all data from OCC APIs

**File Storage:**
- Local filesystem for OpenAPI spec docs only (`docs/api-docs.json`)

**Caching:**
- In-memory OAuth token caching with 60-second expiry buffer
- Implemented in `app/occ_client/base.py` via `_cached_token`

## Authentication & Identity

**OAuth2 Client Credentials:**
- Provider: SAP Commerce OAuth server
- Implementation: `app/occ_client/base.py` `_ensure_token()` method
- Token URL: `OAUTH_TOKEN_URL` env var
- Credentials: `OAUTH_CLIENT_ID`, `OAUTH_CLIENT_SECRET` env vars
- Scope: `OAUTH_SCOPE` env var (optional)
- Auto-refresh: Tokens cached until 60 seconds before expiry

**Anonymous Access:**
- Supported when OAuth not configured
- Uses `user_id="anonymous"` for cart operations

## Monitoring & Observability

**Error Tracking:**
- None integrated - errors returned via MCP protocol

**Logs:**
- Standard Python logging (implicit)
- No structured logging framework

**Health Check:**
- `GET /health` endpoint returns `{"status": "ok", "base_url": "..."}`
- Docker healthcheck configured in `docker-compose.yml`

## CI/CD & Deployment

**Hosting:**
- Docker container deployment
- `Dockerfile` uses `python:3.13-slim` base
- Port 8080 for SSE transport

**CI Pipeline:**
- None detected in repository

**Container Build:**
```dockerfile
FROM python:3.13-slim
CMD ["fastmcp", "serve", "app/server.py", "--sse", ":8080"]
```

## Environment Configuration

**Required env vars (for production):**
- `OCC_BASE_URL` - SAP Commerce OCC endpoint

**Optional env vars:**
- `OCC_DEFAULT_FIELDS` - Default field projection (default: "DEFAULT")
- `OCC_ACCEPT` - Accept header (default: "application/json")
- `OCC_TIMEOUT_SECONDS` - Request timeout (default: 30)
- `OCC_RETRY_ATTEMPTS` - Retry count (default: 3)
- `OCC_RETRY_BACKOFF_MAX_SECONDS` - Max backoff (default: 10)
- `OAUTH_TOKEN_URL` - OAuth token endpoint
- `OAUTH_CLIENT_ID` - OAuth client ID
- `OAUTH_CLIENT_SECRET` - OAuth client secret
- `OAUTH_SCOPE` - OAuth scope

**Secrets location:**
- Environment variables via `.env` file or container env
- `.env.example` provides template

## HTTP Retry Strategy

**Retryable status codes:** 429, 500, 502, 503, 504

**Retry behavior:**
- Exponential backoff: min 1s, max configurable via `OCC_RETRY_BACKOFF_MAX_SECONDS`
- Max attempts: configurable via `OCC_RETRY_ATTEMPTS`
- Also retries on `httpx.TransportError`

**Implementation:** `app/occ_client/base.py` using `tenacity.AsyncRetrying`

## Webhooks & Callbacks

**Incoming:**
- None

**Outgoing:**
- None

## Error Handling

**OCC API Errors:**
- Custom `OccApiError` exception in `app/utils.py`
- Captures: status code, error payload
- Serializable via `to_dict()` method

**Transport Errors:**
- Wrapped in `OccApiError` with descriptive message
- Includes original exception context

---

*Integration audit: 2026-01-23*
