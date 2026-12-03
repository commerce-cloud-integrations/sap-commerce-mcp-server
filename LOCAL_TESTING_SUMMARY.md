# Local SAP Commerce Testing Summary

**Date:** 2026-01-23
**SAP Commerce Server:** https://localhost:9002
**Base Site:** apparel-uk

## Configuration

### Environment Variables (.env)
```bash
OCC_BASE_URL=https://localhost:9002/occ/v2
OCC_DEFAULT_FIELDS=DEFAULT
OCC_ACCEPT=application/json
OCC_TIMEOUT_SECONDS=30
OCC_RETRY_ATTEMPTS=3
OCC_RETRY_BACKOFF_MAX_SECONDS=10
DEFAULT_BASE_SITE_ID=apparel-uk
DEFAULT_USER_ID=anonymous
OCC_VERIFY_SSL=false
```

### ASM Agent Credentials
- Username: `asagent-all`
- Password: `123`

### OAuth Client
- Client ID: `asm_client`
- Client Secret: `123`
- Token URL: `https://localhost:9002/authorizationserver/oauth/token`

---

## Test Results

### What Works ✓

| Operation | Method | Endpoint | Status |
|-----------|--------|----------|--------|
| Get base sites | GET | `/occ/v2/basesites` | 200 |
| Product search | GET | `/occ/v2/apparel-uk/products/search?query=bag` | 200 |
| Create cart | POST | `/occ/v2/apparel-uk/users/anonymous/carts` | 201 |
| Get cart by GUID | GET | `/occ/v2/apparel-uk/users/anonymous/carts/{guid}` | 200 |
| Add item | POST | `/occ/v2/apparel-uk/users/anonymous/carts/{guid}/entries` | 200 |
| Update quantity | PATCH | `/occ/v2/apparel-uk/users/anonymous/carts/{guid}/entries/{n}` | 200 |
| Delete entry | DELETE | `/occ/v2/apparel-uk/users/anonymous/carts/{guid}/entries/{n}` | 200 |
| Delete cart | DELETE | `/occ/v2/apparel-uk/users/anonymous/carts/{guid}` | 200 |

### What Doesn't Work ✗

| Operation | Issue | Error |
|-----------|-------|-------|
| Get "current" cart | Requires authentication | 401 - "Full authentication is required" |
| Add to "current" cart | Requires authentication | 401 |
| Update "current" cart | Requires authentication | 401 |
| OAuth client_credentials | Unauthorized grant type | 401 - "invalid_client" |
| OAuth password grant | Unauthorized grant type | 401 - "invalid_client" |
| Basic auth | Not accepted | 401 |
| Remove via qty=0 | Validation error | 400 - "quantity must be greater than 0" |

---

## Key Findings

### 1. Use Cart GUID Instead of "current"

The SAP Commerce server requires authentication for operations using "current" cart.
**Solution:** Use the GUID returned from `cart.create` for all operations.

```python
# Create cart and get GUID
cart = await occ_client.create_cart("apparel-uk", "anonymous")
guid = cart['guid']

# Use GUID for all subsequent operations
await occ_client.get_cart("apparel-uk", "anonymous", guid)
await occ_client.add_cart_entry("apparel-uk", "anonymous", guid, payload={...})
await occ_client.update_cart_entry("apparel-uk", "anonymous", guid, "0", payload={...})
await occ_client.delete_cart_entry("apparel-uk", "anonymous", guid, "0")
await occ_client.delete_cart("apparel-uk", "anonymous", guid)
```

### 2. OAuth Client Configuration

The OAuth client `asm_client` is not configured with authorized grant types.
**To fix** in SAP Commerce Admin Console:
1. Navigate to OAuth → Clients
2. Find/Edit `asm_client`
3. Add authorized grant types: `client_credentials`, `password`
4. Add required scopes: `basic`

### 3. Delete Items via DELETE Method

Removing items by setting `quantity=0` fails with validation error.
**Solution:** Use the DELETE method on the entry endpoint.

```python
# WRONG - This fails
await occ_client.update_cart_entry(..., payload={"quantity": 0})

# CORRECT - Use DELETE
await occ_client.delete_cart_entry(..., entry_number="0")
```

### 4. Valid Product Code for Testing

The product `300947879` doesn't exist in the apparel-uk catalog.
**Valid product found:** `300618507` - "Airline Bag white Uni" (GBP 40.46)

---

## Test Scripts Created

The following test scripts were created during testing (added to .gitignore):

1. `test_local_cart.py` - Initial OCC API testing
2. `test_mcp_cart_tools.py` - MCP cart tools testing
3. `test_local_cart_basic_auth.py` - Basic auth testing
4. `test_oauth_variants.py` - OAuth grant type testing
5. `test_guest_endpoints.py` - Guest/anonymous endpoint testing
6. `test_full_cart_flow.py` - Complete cart flow with valid product
7. `test_delete_entry.py` - DELETE entry endpoint testing
8. `test_mcp_guid_flow.py` - MCP tools with GUID workaround

---

## Code Changes Made

### app/settings.py
Added `occ_verify_ssl` field to disable SSL verification for local development:

```python
occ_verify_ssl: bool = Field(True, alias="OCC_VERIFY_SSL")
```

### app/occ_client/base.py
Updated `_create_async_client` to use the setting:

```python
def _create_async_client(self) -> httpx.AsyncClient:
    timeout = httpx.Timeout(settings.occ_timeout_seconds)
    return httpx.AsyncClient(
        base_url=str(settings.occ_base_url),
        timeout=timeout,
        headers={"Accept": settings.occ_accept},
        verify=settings.occ_verify_ssl,  # NEW
    )
```

### .env.example
Added documentation for `OCC_VERIFY_SSL` setting.

---

## MCP Tools Status

All 8 cart tools work correctly when using cart GUID:

| Tool | Works with GUID |
|------|-----------------|
| `cart.get` | ✓ |
| `cart.create` | ✓ |
| `cart.add_item` | ✓ |
| `cart.update_item` | ✓ |
| `cart.delete` | ✓ |
| `cart.find_or_create` | ✓ |
| `cart.set_quantity` | ✓ |
| `cart.clear` | ✓ |

---

## Recommendations

1. **For local development:** Set `OCC_VERIFY_SSL=false` in `.env`
2. **For production:** Keep `OCC_VERIFY_SSL=true` (default)
3. **To use "current" cart:** Configure OAuth client properly or enable anonymous access in SAP Commerce
4. **For testing:** Use product code `300618507` (Airline Bag) in apparel-uk catalog

---

*Generated: 2026-01-23*
