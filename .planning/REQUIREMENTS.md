# Requirements: SAP Commerce MCP Server - Cart Tool Refactor

**Defined:** 2026-01-23
**Core Value:** AI agents can perform e-commerce tasks through simple, high-level tool calls

## v1 Requirements

### Tool Removal

- [x] **REMV-01**: Remove `carts.list` tool
- [x] **REMV-02**: Remove `carts.create` tool (replaced by `cart.create`)
- [x] **REMV-03**: Remove `carts.get` tool (replaced by `cart.get`)
- [x] **REMV-04**: Remove `carts.delete` tool (replaced by `cart.delete`)
- [x] **REMV-05**: Remove `cartEntries.list` tool
- [x] **REMV-06**: Remove `cartEntries.add` tool (replaced by `cart.add_item`)
- [x] **REMV-07**: Remove `cartEntries.get` tool
- [x] **REMV-08**: Remove `cartEntries.update` tool
- [x] **REMV-09**: Remove `cartEntries.patch` tool (replaced by `cart.update_item`)
- [x] **REMV-10**: Remove `cartEntries.delete` tool (handled by `cart.update_item` with qty=0)

### New Core Tools

- [x] **TOOL-01**: Implement `cart.get` - get current cart with entries and totals
- [x] **TOOL-02**: Implement `cart.create` - create new empty cart
- [x] **TOOL-03**: Implement `cart.add_item` - add product to cart (auto-creates cart if needed)
- [x] **TOOL-04**: Implement `cart.update_item` - update quantity or remove item (qty=0)
- [x] **TOOL-05**: Implement `cart.delete` - delete entire cart

### New Convenience Tools

- [x] **TOOL-06**: Implement `cart.find_or_create` - get existing cart or create new one
- [x] **TOOL-07**: Implement `cart.set_quantity` - set item quantity (alias/wrapper)
- [x] **TOOL-08**: Implement `cart.clear` - remove all items from cart

### Smart Defaults

- [x] **DFLT-01**: Add `DEFAULT_BASE_SITE_ID` to settings with env var support
- [x] **DFLT-02**: Add `DEFAULT_USER_ID` to settings (default: "anonymous")
- [x] **DFLT-03**: Make `cart_id` parameter default to "current" in all cart tools

### Testing

- [x] **TEST-01**: Update integration tests for new semantic tools
- [x] **TEST-02**: Remove tests for deleted tools

## v2 Requirements

(None - this is a focused refactor)

## Out of Scope

| Feature | Reason |
|---------|--------|
| Checkout/payment tools | Separate milestone, complex OCC integration |
| Order management tools | Separate milestone |
| Wishlist tools | Lower priority, not core shopping flow |
| Promotion/coupon tools | Requires additional OCC endpoints |
| Backward compatibility | Clean break, remove old tools completely |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| DFLT-01 | Phase 1 | Complete |
| DFLT-02 | Phase 1 | Complete |
| DFLT-03 | Phase 1 | Complete |
| TOOL-01 | Phase 2 | Complete |
| TOOL-02 | Phase 2 | Complete |
| TOOL-03 | Phase 2 | Complete |
| TOOL-04 | Phase 2 | Complete |
| TOOL-05 | Phase 2 | Complete |
| TOOL-06 | Phase 3 | Complete |
| TOOL-07 | Phase 3 | Complete |
| TOOL-08 | Phase 3 | Complete |
| REMV-01 | Phase 4 | Complete |
| REMV-02 | Phase 4 | Complete |
| REMV-03 | Phase 4 | Complete |
| REMV-04 | Phase 4 | Complete |
| REMV-05 | Phase 4 | Complete |
| REMV-06 | Phase 4 | Complete |
| REMV-07 | Phase 4 | Complete |
| REMV-08 | Phase 4 | Complete |
| REMV-09 | Phase 4 | Complete |
| REMV-10 | Phase 4 | Complete |
| TEST-01 | Phase 4 | Complete |
| TEST-02 | Phase 4 | Complete |

**Coverage:**
- v1 requirements: 23 total
- Mapped to phases: 23
- Unmapped: 0

---
*Requirements defined: 2026-01-23*
*Last updated: 2026-01-23 (Phase 4 complete - all 23 requirements delivered)*
