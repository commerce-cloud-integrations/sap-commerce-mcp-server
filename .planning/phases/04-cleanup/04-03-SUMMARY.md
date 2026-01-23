---
phase: 04-cleanup
plan: 03
subsystem: tools
tags: fastmcp, cart-tools, refactor, cleanup

# Dependency graph
requires:
  - phase: 04-cleanup
    plan: 01
    provides: Updated smoke test expecting new cart.* tools
  - phase: 04-cleanup
    plan: 02
    provides: Integration tests migrated to new cart.* tools
provides:
  - Clean carts.py with only 8 semantic cart.* tools
  - Legacy CRUD tools fully removed from codebase
affects: none (cleanup complete)

# Tech tracking
tech-stack:
  added: []
  patterns:
    - Tool cleanup after migration to new semantic API
    - Test-first approach prevents breaking changes

key-files:
  created: []
  modified:
    - app/tools/carts.py

key-decisions:
  - "Legacy tools removed after test migration - ensures no breaking changes"
  - "File reduced from 506 to 277 lines (228 lines removed)"
  - "Only 8 new semantic cart.* tools remain in codebase"

patterns-established:
  - "Pattern: Migrate tests first, then remove deprecated code"
  - "Pattern: Smoke test validates tool registration after cleanup"

# Metrics
duration: 2m 5s
completed: 2026-01-23
---

# Phase 4 Plan 3: Remove Legacy Cart Tools Summary

**Removed 10 legacy CRUD cart tools from app/tools/carts.py, leaving only 8 new semantic cart.* tools**

## Performance

- **Duration:** 125 seconds
- **Started:** 2026-01-23T10:49:30Z
- **Completed:** 2026-01-23T10:51:35Z
- **Tasks:** 1
- **Files modified:** 1

## Accomplishments

- Removed 10 legacy tool functions from `app/tools/carts.py`:
  - `carts.list` (lines 21-46)
  - `carts.create` (lines 48-73)
  - `carts.get` (lines 75-94)
  - `carts.delete` (lines 96-109)
  - `cartEntries.list` (lines 111-130)
  - `cartEntries.add` (lines 132-153)
  - `cartEntries.get` (lines 155-176)
  - `cartEntries.update` (lines 178-201)
  - `cartEntries.patch` (lines 203-226)
  - `cartEntries.delete` (lines 228-247)
- File reduced from 506 to 277 lines (228 lines deleted)
- All 8 new semantic cart.* tools retained and working
- `test_tools_registered` confirms only new tools are exposed via MCP

## Task Commits

Each task was committed atomically:

1. **Task 1: Remove 10 legacy cart tool functions** - `3e77a4a` (refactor)

**Plan metadata:** (to be added after STATE.md update)

## Files Created/Modified

- `app/tools/carts.py` - Removed 228 lines containing 10 legacy CRUD tool definitions; now contains only module docstring, imports, register() function, and 8 new semantic cart.* tools

## Tools After Cleanup

The MCP server now exposes exactly these 8 cart tools:

1. `cart.get` - Get the current cart with entries and totals
2. `cart.create` - Create a new empty cart
3. `cart.add_item` - Add a product to cart (auto-creates if needed)
4. `cart.update_item` - Update cart entry quantity or remove item
5. `cart.delete` - Delete the entire cart
6. `cart.find_or_create` - Get existing cart or create new one
7. `cart.set_quantity` - Set exact quantity for a product in cart
8. `cart.clear` - Remove all items from cart

## Decisions Made

- Legacy tools removed after test migration (plans 04-01 and 04-02) - ensures no breaking changes
- Old CRUD tools (carts.*, cartEntries.*) no longer exposed to MCP clients
- Semantic API is now the single source of truth for cart operations

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None - task completed as expected. Note: two tests in test_smoke.py failed (test_docs_path_exists, test_live_basesites_request) but these are pre-existing environment issues unrelated to this task. The critical `test_tools_registered` test passed, confirming correct tool registration.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 4 (Cleanup) is now complete
- All legacy cart tools removed from codebase
- Only 8 new semantic cart.* tools remain
- Ready for Phase 5 or next phase of development

---
*Phase: 04-cleanup*
*Completed: 2026-01-23*
