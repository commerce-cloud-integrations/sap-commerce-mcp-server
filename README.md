# SAP Commerce MCP Server

This project exposes a Model Context Protocol (MCP) server that wraps a growing subset of the SAP Commerce OCC APIs—covering discovery flows, product lookups, store details, ASM endpoints, and cart management. The server supports both stdio and HTTP+SSE transports so it can be used by local MCP-capable agents or remote services.

<p align="center">
  <a href="https://cloud.digitalocean.com/apps/new?repo=https://github.com/commerce-cloud-integrations/sap-commerce-mcp-server">
    <img src="https://www.deploytodo.com/do-btn-blue.svg" alt="Deploy to DigitalOcean" />
  </a>
  <a href="https://render.com/deploy?repo=https://github.com/commerce-cloud-integrations/sap-commerce-mcp-server">
    <img src="https://render.com/images/deploy-to-render-button.svg" alt="Deploy to Render" />
  </a>
</p>

## Features
- Discovery suite that lists base sites, store locations, catalogs, catalog versions, and category products.
- Product detail + stock lookup helpers to support agent-assisted merchandising tasks.
- Cart and cart-entry operations for both authenticated and anonymous users.
- Checkout orchestration (`checkout.run`) to set email, delivery address/mode, payment, and optionally place orders.
- ASM Customer 360 and customer search endpoints for support-focused agents.
- ASM cart binding with server-side impersonation state for customer session workflows.
- FastMCP transport over stdio (`python -m app.server`) and SSE (`fastmcp serve app/server.py --sse :8080`).
- Configurable base URL, fields, media type, and timeouts via environment variables (see `.env.example`).
- Docker and Docker Compose support for containerized deployments.

## Getting Started

1. **Initialize the environment**
   ```bash
   uv sync
   ```

2. **Configuration**
   ```bash
   cp .env.example .env
   ```
   Update `OCC_BASE_URL` in `.env` to point at your SAP Commerce OCC endpoint. The example defaults to `https://localhost:9002/occ/v2`.
   For OAuth, set `OAUTH_CLIENT_ID`/`OAUTH_CLIENT_SECRET` and `OAUTH_TOKEN_URL`.  
   `OAUTH_GRANT_TYPE` supports `auto`, `client_credentials`, or `password`.  
   For ASM agent login, use `OAUTH_GRANT_TYPE=password` with `OAUTH_USERNAME` and `OAUTH_PASSWORD`.
   To protect all tools, set `MCP_API_KEY` and pass it as the `x-api-key` header (or `Authorization: Bearer <token>`). For stdio usage, set `MCP_ALLOW_STDIO_UNAUTH=true` to bypass header enforcement.

3. **Run in stdio mode**
   ```bash
   python -m app.server
   ```

4. **Run in SSE mode**
   ```bash
   fastmcp serve app/server.py --sse :8080
   ```

5. **Docker**
   ```bash
   docker build -t sap-commerce-mcp .
   docker run --env-file .env -p 8080:8080 sap-commerce-mcp
   ```

6. **Docker Compose**
   ```bash
   docker compose up --build
   ```

## Testing
- Run the full suite (includes unit + smoke checks):
  ```bash
  pytest -q
  ```
- Run only the discovery live flow (spins up the MCP server in-process and hits the public OCC API):
  ```bash
  pytest tests/test_integration_live.py -s
  ```
- Run the cart lifecycle flow (creates and mutates an anonymous cart against the live API):
  ```bash
  pytest tests/test_integration_cart_flow.py -s
  ```

> **Note**  
> Both the smoke and live integration tests reach out to the public SAP Commerce OCC endpoint referenced in your `.env`; they require network access and a working internet connection.

## Checkout Example
Use `checkout.run` to orchestrate delivery, payment, and order placement in one call:

```json
{
  "base_site_id": "apparel-uk",
  "user_id": "anonymous",
  "cart_id": "current",
  "email": "buyer@example.com",
  "delivery_address": {
    "firstName": "Ada",
    "lastName": "Lovelace",
    "line1": "123 Example Street",
    "town": "London",
    "postalCode": "SW1A 1AA",
    "country": { "isocode": "GB" }
  },
  "delivery_mode_id": "standard-gb",
  "payment_type": "CARD",
  "validate": true,
  "place_order": false
}
```

To place the order immediately, set `place_order` to `true`.

## Documentation
- MCP manifest, resources, and tool registration live under `app/server.py`.
- Contribution guide for agents and automation: `AGENTS.md`

## Security
- `MCP_API_KEY` enables simple API-key authentication for all tools.
- Audit logging is enabled by default (`MCP_AUDIT_ENABLED=true`) and emitted via FastMCP `ctx.info`.

## Supported OCC Endpoints
- **Base Sites**
  - [x] `GET /basesites`
- **Stores**
  - [x] `GET /{baseSiteId}/stores`
  - [x] `GET /{baseSiteId}/basestores/{baseStoreUid}`
- **Catalogs**
  - [x] `GET /{baseSiteId}/catalogs`
  - [x] `GET /{baseSiteId}/catalogs/{catalogId}`
  - [x] `GET /{baseSiteId}/catalogs/{catalogId}/{catalogVersionId}`
- **Categories**
  - [x] `GET /{baseSiteId}/categories/{categoryId}/products`
- **Products**
  - [x] `GET /{baseSiteId}/products/search`
  - [x] `GET /{baseSiteId}/products/{productCode}`
  - [x] `GET /{baseSiteId}/products/{productCode}/stock`
  - [x] `HEAD /{baseSiteId}/products/{productCode}/stock`
- **Carts**
  - [x] `GET /{baseSiteId}/users/{userId}/carts`
  - [x] `POST /{baseSiteId}/users/{userId}/carts`
  - [x] `GET /{baseSiteId}/users/{userId}/carts/{cartId}`
  - [x] `DELETE /{baseSiteId}/users/{userId}/carts/{cartId}`
  - [x] `POST /{baseSiteId}/users/{userId}/carts/{cartId}/addresses/delivery`
  - [x] `PUT /{baseSiteId}/users/{userId}/carts/{cartId}/addresses/delivery`
  - [x] `DELETE /{baseSiteId}/users/{userId}/carts/{cartId}/addresses/delivery`
  - [x] `GET /{baseSiteId}/users/{userId}/carts/{cartId}/deliverymodes`
  - [x] `PUT /{baseSiteId}/users/{userId}/carts/{cartId}/deliverymode`
  - [x] `PUT /{baseSiteId}/users/{userId}/carts/{cartId}/email`
  - [x] `POST /{baseSiteId}/users/{userId}/carts/{cartId}/paymentdetails`
  - [x] `PUT /{baseSiteId}/users/{userId}/carts/{cartId}/paymentdetails`
  - [x] `PUT /{baseSiteId}/users/{userId}/carts/{cartId}/paymenttype`
  - [x] `POST /{baseSiteId}/users/{userId}/carts/{cartId}/validate`
- **Cart Entries**
  - [x] `GET /{baseSiteId}/users/{userId}/carts/{cartId}/entries`
  - [x] `POST /{baseSiteId}/users/{userId}/carts/{cartId}/entries`
  - [x] `GET /{baseSiteId}/users/{userId}/carts/{cartId}/entries/{entryNumber}`
  - [x] `PUT /{baseSiteId}/users/{userId}/carts/{cartId}/entries/{entryNumber}`
  - [x] `PATCH /{baseSiteId}/users/{userId}/carts/{cartId}/entries/{entryNumber}`
  - [x] `DELETE /{baseSiteId}/users/{userId}/carts/{cartId}/entries/{entryNumber}`
- **Orders**
  - [x] `POST /{baseSiteId}/users/{userId}/orders`
- **ASM**
  - [x] `POST /{baseSiteId}/users/{userId}/customer360`
  - [x] `POST /customers`
  - [x] `POST /customers/search`
  - [x] `POST /customers/suggestions/search`
  - [x] `POST /assistedservicewebservices/bind-cart`
