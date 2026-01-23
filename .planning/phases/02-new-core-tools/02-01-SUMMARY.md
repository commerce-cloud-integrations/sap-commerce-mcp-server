---
phase: 02-new-core-tools
plan: 01
subsystem: cart-tools
tags: [semantic-tools, cart-management, smart-defaults, auto-create, mcp-tools]

requires:
  - phase: 01-smart-defaults
    provides: "Settings infrastructure for default_base_site_id and default_user_id"
provides:
  - "5 new semantic cart.* tools (get, create, add_item, update_item, delete)"
  - "Auto-create cart workflow in cart.add_item"
  - "Unified cart entry removal via quantity=0"
affects:
  - "Phase 03: Product search integration with cart operations"
  - "Phase 04: Checkout and order placement"

tech-stack:
  added: []
  patterns:
    - "Semantic tool namespace (cart.*) for task-oriented operations"
    - "Auto-create workflow on 404 with conditional retry"
    - "Quantity=0 as removal pattern for single-tool updates"
    - "Required parameters precede optional parameters with defaults"

key-files:
  created: []
  modified:
    - path: "app/tools/carts.py"
      changes: "Added 5 new semantic cart.* tools with smart defaults"

key-decisions:
  - "cart.add_item auto-creates cart on 404 for 'current' cart - simplifies AI agent workflows"
  - "cart.update_item uses quantity=0 for removal - single tool for update and delete operations"
  - "All cart.* tools use smart defaults from Phase 01 - no required parameters for get/create/delete"

deviations:
  auto_fixed: []

authentication_gates: []

metrics:
  duration: 5 minutes
  completed: 2026-01-23

success_criteria:
  - "All 5 cart.* tools registered in MCP server"
  - "cart.get accepts no required parameters (all have defaults)"
  - "cart.create accepts no required parameters (all have defaults)"
  - "cart.add_item requires only product_code (others have defaults)"
  - "cart.update_item requires only entry_number (others have defaults)"
  - "cart.add_item auto-creates cart on 404 for 'current' cart"
  - "cart.update_item uses delete_cart_entry when quantity == 0"
  - "Code follows existing patterns (progress reporting, error handling)"
---

# Phase 2 Plan 1: Semantic Cart Tools Summary

**5 semantic cart.* tools (get, create, add_item, update_item, delete) with smart defaults, auto-create workflow, and unified update/remove via quantity=0**

## Performance

- **Duration:** 5 minutes
- **Started:** 2026-01-23T10:09:06Z
- **Completed:** 2026-01-23T10:14:00Z
- **Tasks:** 4
- **Files modified:** 1

## Accomplishments

- Implemented 5 new semantic cart tools that provide AI-agent-friendly interface for cart management
- cart.get and cart.create can be called with no parameters (all defaults)
- cart.add_item auto-creates cart when adding to non-existent "current" cart
- cart.update_item handles both quantity updates and item removal (quantity=0)
- cart.delete removes entire cart with default "current" cart_id
- All tools use smart defaults from Phase 01 (base_site_id, user_id)

## Task Commits

Each task was committed atomically:

1. **Task 1: Add cart.get and cart.create tools** - `e74be0a` (feat)
2. **Task 2: Add cart.add_item tool with auto-create** - `0b9147e` (feat)
3. **Task 3: Add cart.update_item tool with qty=0 removal** - `e3ce96c` (feat)
4. **Task 4: Add cart.delete tool** - `c398193` (feat)

## Files Created/Modified

- `app/tools/carts.py` - Added 5 new semantic cart.* tools (127 new lines)

## Tool Specifications

### cart.get
- **Purpose:** Get current cart with entries and totals
- **Parameters:** All optional (base_site_id, cart_id="current", user_id)
- **Returns:** JsonObject with full cart response

### cart.create
- **Purpose:** Create new empty cart
- **Parameters:** All optional (base_site_id, user_id)
- **Returns:** JsonObject with created cart (contains guid/code)

### cart.add_item
- **Purpose:** Add product to cart, auto-create if needed
- **Parameters:** product_code (required), quantity=1, base_site_id, cart_id="current", user_id
- **Auto-create:** On 404 with cart_id="current", creates new cart and retries add

### cart.update_item
- **Purpose:** Update entry quantity or remove item
- **Parameters:** entry_number (required), quantity=1, base_site_id, cart_id="current", user_id
- **Removal:** quantity=0 calls delete_cart_entry and fetches updated cart

### cart.delete
- **Purpose:** Delete entire cart
- **Parameters:** All optional (base_site_id, cart_id="current", user_id)
- **Returns:** dict[str, Any] with status_code

## Decisions Made

1. **cart.add_item auto-create on 404** - Simplifies AI workflows by eliminating need to check if cart exists before adding items
2. **quantity=0 for removal in cart.update_item** - Single tool handles both update and remove operations, reducing cognitive load
3. **Required parameters precede optional** - Follows Python syntax requirements and Phase 01 pattern

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

All 5 semantic cart.* tools are implemented and ready for:
- Phase 02-02: Product search tools that can feed into cart.add_item
- Phase 02-03: Checkout/order tools using cart.get for totals
- Integration testing with live OCC endpoints

Requirements delivered:
- **TOOL-01:** cart.get tool with no required parameters
- **TOOL-02:** cart.create tool with no required parameters
- **TOOL-03:** cart.add_item with only product_code required
- **TOOL-04:** cart.update_item with only entry_number required
- **TOOL-05:** cart.delete tool with no required parameters

---
*Phase: 02-new-core-tools*
*Completed: 2026-01-23*
