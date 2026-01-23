---
phase: 04-cleanup
plan: 01
subsystem: testing
tags: pytest, smoke-test, cart-tools

# Dependency graph
requires:
  - phase: 03-convenience-tools
    provides: 8 new semantic cart.* tools (cart.get, cart.create, cart.add_item, cart.update_item, cart.delete, cart.find_or_create, cart.set_quantity, cart.clear)
provides:
  - Smoke test updated to validate new semantic cart.* tool API
  - Test expectations aligned with convenience tool implementation
affects: phase-04-plan-02 (removes old tools now that smoke test validates new ones)

# Tech tracking
tech-stack:
  added: []
  patterns:
    - Smoke test validates tool registration via mcp.get_tools()
    - Expected tool set ensures all domain tools are properly registered

key-files:
  created: []
  modified:
    - tests/test_smoke.py

key-decisions:
  - "Smoke test updated before removing old tools - prevents test failures during cleanup"
  - "Expected set uses semantic tool names (cart.*) matching new convenience API"

patterns-established:
  - "Pattern: Update test expectations first, then remove deprecated code"
  - "Pattern: Smoke test validates tool registration via FastMCP's get_tools() method"

# Metrics
duration: 0m 52s
completed: 2026-01-23
---

# Phase 4 Plan 1: Smoke Test Expectations Summary

**Smoke test updated to expect 8 new semantic cart.* tools instead of 10 old CRUD tools (carts.*, cartEntries.*)**

## Performance

- **Duration:** 52 seconds
- **Started:** 2026-01-23T10:46:05Z
- **Completed:** 2026-01-23T10:46:57Z
- **Tasks:** 1
- **Files modified:** 1

## Accomplishments

- Smoke test `test_tools_registered()` now expects new semantic cart.* tool names
- Removed 10 old tool names from expected set (carts.*, cartEntries.* CRUD tools)
- Added 8 new semantic tool names (cart.get, cart.create, cart.add_item, cart.update_item, cart.delete, cart.find_or_create, cart.set_quantity, cart.clear)
- Smoke test passes, validating that all new semantic tools are properly registered

## Task Commits

Each task was committed atomically:

1. **Task 1: Update smoke test to expect new cart.* tools** - `28bab5c` (test)

**Plan metadata:** (to be added after STATE.md update)

## Files Created/Modified

- `tests/test_smoke.py` - Updated `expected` set in `test_tools_registered()` to validate 8 new semantic cart.* tools instead of 10 old CRUD tools

## Decisions Made

- Update smoke test expectations before removing old tools (prevents test failures during cleanup)
- Maintain all non-cart tool expectations unchanged (basesites.*, catalogs.*, categories.*, stores.*, products.*, asm.*)

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None - task completed as expected. Note: two other tests in test_smoke.py failed (test_docs_path_exists, test_live_basesites_request) but these are pre-existing environment issues unrelated to this task.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Smoke test now validates new semantic cart.* tools
- Ready for Plan 02: Remove old cart.* and cartEntries.* tool implementations
- After Plan 02, smoke test should pass without "Missing tool registrations" errors

---
*Phase: 04-cleanup*
*Completed: 2026-01-23*
