# SAP Commerce MCP Server

## What This Is

A FastMCP server that wraps SAP Commerce OCC (Omni Commerce Connect) REST APIs, providing AI agents with semantic, task-oriented tools for e-commerce operations. Currently focused on product discovery, cart management, and customer service (ASM) capabilities.

## Core Value

AI agents can perform e-commerce tasks (browse products, manage carts, assist customers) through simple, high-level tool calls without needing to understand OCC API internals.

## Requirements

### Validated

- ✓ Base site discovery (list available commerce sites) — existing
- ✓ Catalog browsing (list catalogs, get catalog details, catalog versions) — existing
- ✓ Product discovery (get product details, stock levels, stock counts) — existing
- ✓ Category product search (list products in category with pagination) — existing
- ✓ Store locator (list stores, get store details) — existing
- ✓ ASM customer operations (customer 360, search, create, suggest) — existing
- ✓ Cart CRUD operations (10 tools: create, get, delete, list entries, add/update/delete entries) — existing
- ✓ OAuth2 client credentials authentication — existing
- ✓ Retry logic with exponential backoff — existing
- ✓ stdio and SSE transport modes — existing

### Active

- [ ] Refactor 10 cart tools into 8 semantic, task-oriented tools
- [ ] Remove redundant CRUD tools (cartEntries.list, cartEntries.get, cartEntries.update)
- [ ] Add smart defaults (base_site_id, user_id from settings)
- [ ] Implement cart.get with optional cart_id (defaults to "current")
- [ ] Implement cart.create for starting new carts
- [ ] Implement cart.add_item with auto-create cart behavior
- [ ] Implement cart.update_item for quantity changes (including removal via qty=0)
- [ ] Implement cart.delete for removing entire cart
- [ ] Implement cart.find_or_create for get-or-create pattern
- [ ] Implement cart.set_quantity as alias for update_item
- [ ] Implement cart.clear to remove all items from cart
- [ ] Update tests to cover new semantic tools

### Out of Scope

- Checkout/payment tools — separate milestone, complex OCC integration
- Order management tools — separate milestone
- Wishlist tools — lower priority, not core shopping flow
- Promotion/coupon tools — requires additional OCC endpoints
- Backward compatibility with old tool names — clean break, remove completely

## Context

**Technical environment:**
- Python 3.13+ with FastMCP framework
- Mixin-based OCC client architecture (`app/occ_client/`)
- Tools layer with Pydantic validation (`app/tools/`)
- Existing cart tests in `tests/test_integration_cart_flow.py`

**Current cart tool issues:**
- 10 tools is too many for AI agents to reason about
- CRUD-oriented naming doesn't match user intent
- Redundant tools (cartEntries.list duplicates carts.get data)
- Every call requires explicit base_site_id, user_id, cart_id
- No auto-create cart behavior

**Target state:**
- 8 semantic tools focused on shopping tasks
- Smart defaults reduce required parameters
- Higher-level operations (find_or_create, set_quantity, clear)
- Single tool namespace: `cart.*` instead of `carts.*` + `cartEntries.*`

## Constraints

- **Stack**: Must use existing FastMCP + httpx + Pydantic stack
- **API**: Must work with standard SAP Commerce OCC endpoints (no custom extensions)
- **Compatibility**: Must work with anonymous users (no auth required for cart operations)
- **Testing**: Must maintain integration test coverage

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Remove old tools completely | Clean break, simpler codebase, no confusion | — Pending |
| 8 tools (5 core + 3 convenience) | Balance between simplicity and functionality | — Pending |
| Single `cart.*` namespace | Cleaner than `carts.*` + `cartEntries.*` | — Pending |
| Smart defaults from settings | Reduce parameter noise for common cases | — Pending |
| Auto-create cart in add_item | Matches user expectation ("add to cart" just works) | — Pending |

---
*Last updated: 2026-01-23 after initialization*
