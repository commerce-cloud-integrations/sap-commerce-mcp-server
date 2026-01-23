# Roadmap: Cart Tool Refactor

**Created:** 2026-01-23
**Depth:** Quick (3-5 phases)
**Core Value:** AI agents can perform e-commerce tasks through simple, high-level tool calls

## Overview

Refactor 10 CRUD-oriented cart tools into 8 semantic, task-oriented tools. Phase 1 establishes smart defaults (foundation), Phase 2 implements core tools, Phase 3 adds convenience wrappers, and Phase 4 removes old tools and updates tests for a clean break.

## Phases

### Phase 1: Smart Defaults

**Goal:** Settings layer provides sensible defaults so cart tools require fewer parameters.

**Dependencies:** None (foundation phase)

**Requirements:**
- DFLT-01: Add `DEFAULT_BASE_SITE_ID` to settings with env var support
- DFLT-02: Add `DEFAULT_USER_ID` to settings (default: "anonymous")
- DFLT-03: Make `cart_id` parameter default to "current" in all cart tools

**Success Criteria:**
1. Developer can configure default base site via `DEFAULT_BASE_SITE_ID` environment variable
2. Settings class exposes `default_base_site_id` and `default_user_id` attributes
3. Tools can import and use defaults from settings singleton

**Plans:**
- [x] 01-01-PLAN.md — Add default settings and update cart tool parameters

**Completed:** 2026-01-23

---

### Phase 2: New Core Tools

**Goal:** AI agents can manage shopping carts through 5 semantic core tools.

**Dependencies:** Phase 1 (uses smart defaults)

**Requirements:**
- TOOL-01: Implement `cart.get` - get current cart with entries and totals
- TOOL-02: Implement `cart.create` - create new empty cart
- TOOL-03: Implement `cart.add_item` - add product to cart (auto-creates cart if needed)
- TOOL-04: Implement `cart.update_item` - update quantity or remove item (qty=0)
- TOOL-05: Implement `cart.delete` - delete entire cart

**Success Criteria:**
1. User can get cart contents with `cart.get` using default parameters (no base_site_id, user_id, or cart_id required)
2. User can add item to cart with `cart.add_item` and cart is auto-created if it does not exist
3. User can update item quantity with `cart.update_item`, including removal by setting qty=0
4. User can create empty cart with `cart.create` and delete cart with `cart.delete`

**Plans:**
- [x] 02-01-PLAN.md — Implement 5 semantic cart.* tools (get, create, add_item, update_item, delete)

**Completed:** 2026-01-23

---

### Phase 3: Convenience Tools

**Goal:** AI agents have higher-level operations that reduce multi-step workflows to single calls.

**Dependencies:** Phase 2 (wraps core tools)

**Requirements:**
- TOOL-06: Implement `cart.find_or_create` - get existing cart or create new one
- TOOL-07: Implement `cart.set_quantity` - set item quantity (alias/wrapper)
- TOOL-08: Implement `cart.clear` - remove all items from cart

**Success Criteria:**
1. User can call `cart.find_or_create` and always receive a valid cart (existing or newly created)
2. User can call `cart.set_quantity` to set exact quantity for a product in cart
3. User can call `cart.clear` to empty all items from cart while keeping the cart itself

**Plans:**
- [x] 03-01-PLAN.md — Implement 3 convenience cart.* tools (find_or_create, set_quantity, clear)

**Completed:** 2026-01-23

---

### Phase 4: Cleanup

**Goal:** Codebase contains only the new semantic tools, with tests validating the new API.

**Dependencies:** Phase 2, Phase 3 (new tools must exist before removing old)

**Requirements:**
- REMV-01: Remove `carts.list` tool
- REMV-02: Remove `carts.create` tool (replaced by `cart.create`)
- REMV-03: Remove `carts.get` tool (replaced by `cart.get`)
- REMV-04: Remove `carts.delete` tool (replaced by `cart.delete`)
- REMV-05: Remove `cartEntries.list` tool
- REMV-06: Remove `cartEntries.add` tool (replaced by `cart.add_item`)
- REMV-07: Remove `cartEntries.get` tool
- REMV-08: Remove `cartEntries.update` tool
- REMV-09: Remove `cartEntries.patch` tool (replaced by `cart.update_item`)
- REMV-10: Remove `cartEntries.delete` tool (handled by `cart.update_item` with qty=0)
- TEST-01: Update integration tests for new semantic tools
- TEST-02: Remove tests for deleted tools

**Success Criteria:**
1. MCP server exposes exactly 8 cart tools in `cart.*` namespace (no `carts.*` or `cartEntries.*`)
2. Smoke tests pass with updated tool expectations
3. Integration tests cover new semantic tool behaviors (add, update, get, delete, find_or_create, set_quantity, clear)
4. No references to old tool names remain in codebase

**Plans:**
- [x] 04-01-PLAN.md — Update smoke test to expect new cart.* tools
- [x] 04-02-PLAN.md — Update integration tests to use new cart.* tools
- [x] 04-03-PLAN.md — Remove 10 legacy cart tool functions

**Completed:** 2026-01-23

---

## Progress

| Phase | Name | Status | Plans | Requirements | Progress |
|-------|------|--------|-------|--------------|----------|
| 1 | Smart Defaults | Complete | 1/1 | DFLT-01, DFLT-02, DFLT-03 | 3/3 |
| 2 | New Core Tools | Complete | 1/1 | TOOL-01 to TOOL-05 | 5/5 |
| 3 | Convenience Tools | Complete | 1/1 | TOOL-06 to TOOL-08 | 3/3 |
| 4 | Cleanup | Complete | 3/3 | REMV-01 to REMV-10, TEST-01, TEST-02 | 12/12 |

**Total:** 23/23 requirements complete

---

*Roadmap created: 2026-01-23*
*Last updated: 2026-01-23 (Phase 4 complete - All 4 phases finished)*
