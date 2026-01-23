---
phase: 03-convenience-tools
plan: 01
subsystem: convenience-tools
tags: [convenience-tools, cart-workflow-reducers, find-or-create, set-quantity, clear, mcp-tools]

requires:
  - phase: 02-new-core-tools
    provides: "Semantic cart.* tools and smart defaults infrastructure"
provides:
  - "3 new convenience cart.* tools (find_or_create, set_quantity, clear)"
  - "Workflow reducers that combine multiple OCC API calls into semantic operations"
affects:
  - "Phase 04: Agent workflows using simplified cart operations"

tech-stack:
  added: []
  patterns:
    - "Convenience tools as workflow reducers - multi-step to single-call"
    - "404 fallback to create pattern for idempotent cart operations"
    - "Product code lookup via cart entries iteration"
    - "Batch operations with partial failure tolerance"

key-files:
  created: []
  modified:
    - path: "app/tools/carts.py"
      changes: "Added 3 new convenience cart.* tools (131 new lines)"

key-decisions:
  - "cart.find_or_create always returns a valid cart - creates if 404 on 'current'"
  - "cart.set_quantity operates on product codes, not entry numbers - more intuitive for AI agents"
  - "cart.set_quantity updates first matching entry only - documented limitation for v1"
  - "cart.clear continues on individual entry deletion failures - partial clear acceptable"
  - "All convenience tools call occ_client directly - not other tools (FastMCP limitation)"

deviations:
  auto_fixed: []

authentication_gates: []

metrics:
  duration: 153 seconds
  completed: 2026-01-23

success_criteria:
  - "All 3 convenience tools registered in MCP server"
  - "cart.find_or_create returns existing cart or creates new one"
  - "cart.set_quantity sets exact quantity by product code"
  - "cart.clear removes all entries while keeping cart"
  - "Tools follow existing patterns (progress reporting, error handling, smart defaults)"
---

# Phase 3 Plan 1: Convenience Cart Tools Summary

**3 convenience cart.* tools (find_or_create, set_quantity, clear) that reduce multi-step workflows to single calls for AI agents**

## Performance

- **Duration:** 153 seconds (2.5 minutes)
- **Started:** 2026-01-23T10:32:25Z
- **Completed:** 2026-01-23T10:35:18Z
- **Tasks:** 3
- **Files modified:** 1

## Accomplishments

- Implemented 3 new convenience tools that provide "workflow reducer" operations for AI agents
- cart.find_or_create eliminates check-then-create pattern for cart initialization
- cart.set_quantity operates on product codes (not entry numbers) for more intuitive AI interaction
- cart.clear empties all items while preserving the cart itself
- All tools use smart defaults from Phase 01 (base_site_id, user_id)
- All tools follow existing patterns for progress reporting and error handling

## Task Commits

Each task was committed atomically:

1. **Task 1: Add cart.find_or_create tool** - `62c84d7` (feat)
2. **Task 2: Add cart.set_quantity tool** - `681e9e8` (feat)
3. **Task 3: Add cart.clear tool** - `9c2156a` (feat)

## Files Created/Modified

- `app/tools/carts.py` - Added 3 new convenience cart.* tools (131 new lines)

## Tool Specifications

### cart.find_or_create
- **Purpose:** Get existing cart or create a new one
- **Parameters:** All optional (base_site_id, user_id)
- **Behavior:** Returns existing cart if present, creates new cart on 404
- **Returns:** JsonObject with cart response

### cart.set_quantity
- **Purpose:** Set exact quantity for a product in cart
- **Parameters:** product_code (required), quantity=1 (ge=0), base_site_id, cart_id="current", user_id
- **Behavior:**
  - Updates existing entry if product found
  - Adds new entry if product not found and quantity > 0
  - Removes entry if quantity = 0
  - Auto-creates cart on 404 for "current" cart when quantity > 0
  - Idempotent: qty=0 on non-existent product returns cart unchanged
- **Limitation:** Updates first matching entry only (documented for v1)
- **Returns:** JsonObject with updated cart

### cart.clear
- **Purpose:** Remove all items from cart while keeping the cart
- **Parameters:** All optional (base_site_id, cart_id="current", user_id)
- **Behavior:**
  - Creates empty cart if 404 on "current" cart
  - Returns cart unchanged if already empty
  - Continues on individual entry deletion failures (partial clear acceptable)
  - Returns final cart state after all deletion attempts
- **Returns:** JsonObject with cleared cart

## Decisions Made

1. **404 fallback to create pattern** - cart.find_or_create and cart.set_quantity auto-create cart on 404 for "current" cart, simplifying AI workflows
2. **Product code lookup in cart.set_quantity** - Operates on product codes (more intuitive) rather than entry numbers (technical detail)
3. **First-match update for cart.set_quantity** - Updates only first matching entry for v1; duplicates are an edge case worth documenting
4. **Partial failure tolerance in cart.clear** - Continues on individual entry deletion failures; final cart state reveals if clear was incomplete
5. **Direct occ_client calls** - Convenience tools call OCC client directly, not other tools (FastMCP limitation)

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None - implementation was straightforward following established patterns.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

All 3 convenience cart.* tools are implemented and ready for:
- Agent workflows that benefit from simplified cart operations
- Phase 04: Further convenience tools or product search integration

Requirements delivered:
- **TOOL-06:** cart.find_or_create tool with no required parameters
- **TOOL-07:** cart.set_quantity with only product_code required
- **TOOL-08:** cart.clear tool with no required parameters

---
*Phase: 03-convenience-tools*
*Completed: 2026-01-23*
