---
phase: 01-smart-defaults
plan: 01
title: Smart Defaults for Settings and Cart Tools
one_liner: Add DEFAULT_BASE_SITE_ID and DEFAULT_USER_ID to settings layer, update cart tools with sensible defaults
subsystem: settings, cart-tools
tags: [settings, defaults, environment-variables, cart-tools, smart-defaults]

requires: []
provides:
  - "Smart defaults infrastructure for base_site_id and user_id"
  - "Cart tools with reduced parameter requirements"

affects:
  - "Phase 02: New core tools will use these defaults"
  - "Phase 03: Convenience tools will inherit these defaults"

tech-stack:
  added: []
  patterns:
    - "Settings singleton pattern for centralized defaults"
    - "Environment variable override pattern with aliases"
    - "Field validator for empty string handling"

key-files:
  created: []
  modified:
    - path: "app/settings.py"
      changes: "Added DEFAULT_BASE_SITE_ID, DEFAULT_USER_ID constants and fields"
    - path: ".env.example"
      changes: "Added DEFAULT_BASE_SITE_ID, DEFAULT_USER_ID documentation"
    - path: "app/tools/carts.py"
      changes: "Added smart defaults to all cart tool parameters"

decisions: []

deviations:
  auto_fixed:
    - |
      **[Rule 1 - Bug] Fixed Python parameter ordering**

      - **Found during:** Task 2 verification
      - **Issue:** Parameters with defaults followed by parameters without defaults causes SyntaxError
      - **Fix:** Reordered function parameters so required parameters (entry, entry_number) come before optional parameters with defaults
      - **Files modified:** app/tools/carts.py
      - **Commit:** 154188c
      - **Rationale:** Python requires all non-default parameters to precede default parameters in function signatures

authentication_gates: []

metrics:
  duration: 461 seconds (7.7 minutes)
  completed: 2026-01-23

success_criteria:
  - "Settings exposes default_base_site_id and default_user_id attributes"
  - "Environment variables DEFAULT_BASE_SITE_ID and DEFAULT_USER_ID override defaults"
  - "Cart tools can be called with fewer parameters (base_site_id, user_id, cart_id have defaults)"
  - "cart_id defaults to 'current' for tools operating on specific carts"
  - ".env.example documents new environment variables"
---

# Phase 1 Plan 1: Smart Defaults Summary

## Overview

This plan implemented the smart defaults infrastructure for the SAP Commerce MCP server. By adding centralized default values for `base_site_id` and `user_id`, we significantly reduce the number of required parameters for cart tool operations, making the API more AI-agent-friendly.

## What Was Built

### 1. Settings Layer Extensions

Added two new settings fields to `app/settings.py`:

- `DEFAULT_BASE_SITE_ID = "apparel-uk"` - Default SAP Commerce base site
- `DEFAULT_USER_ID = "anonymous"` - Default user for cart operations

Both settings:
- Support environment variable override via `DEFAULT_BASE_SITE_ID` and `DEFAULT_USER_ID`
- Include empty string validation (convert empty strings to None)
- Are accessible via the `settings` singleton: `settings.default_base_site_id`, `settings.default_user_id`

### 2. Cart Tool Defaults

Updated all 10 cart tools in `app/tools/carts.py` with sensible defaults:

**Tools with `base_site_id` default:**
- `carts.list`, `carts.create`, `carts.get`, `carts.delete`
- `cartEntries.list`, `cartEntries.add`, `cartEntries.get`, `cartEntries.update`, `cartEntries.patch`, `cartEntries.delete`

**Tools with `cart_id="current"` default:**
- `carts.get`, `carts.delete`
- `cartEntries.list`, `cartEntries.add`, `cartEntries.get`, `cartEntries.update`, `cartEntries.patch`, `cartEntries.delete`

**Tools with `user_id` default:**
- All cart tools now use `settings.default_user_id` instead of hardcoded `"anonymous"`

## Changes Summary

| File | Lines Changed | Description |
|------|--------------|-------------|
| `app/settings.py` | +20 | Added two new settings fields with validation |
| `.env.example` | +2 | Documented new environment variables |
| `app/tools/carts.py` | +29/-28 | Added defaults to 28 parameters across 10 tools |

## Commits

1. **ad480f9** - `feat(01-01): add DEFAULT_BASE_SITE_ID and DEFAULT_USER_ID settings`
   - Added module constants for defaults
   - Added Settings class fields with aliases and validation
   - Updated field_validator to include new fields
   - Updated .env.example

2. **154188c** - `feat(01-01): update cart tools to use settings defaults`
   - Added settings import
   - Applied defaults to all cart tool parameters
   - Fixed parameter ordering for Python syntax compliance

## Deviations from Plan

### Auto-Fixed Issues

1. **[Rule 1 - Bug] Fixed Python parameter ordering**
   - **Issue:** After applying defaults, some functions had required parameters after optional ones, causing SyntaxError
   - **Fix:** Reordered parameters so required parameters (like `entry` and `entry_number`) come first
   - **Impact:** Function signatures changed slightly, but this is a bug fix for correct Python syntax

## Next Phase Readiness

This plan delivers all three requirements for Phase 1 (Smart Defaults):
- **DFLT-01:** `DEFAULT_BASE_SITE_ID` environment variable support
- **DFLT-02:** `DEFAULT_USER_ID` environment variable support
- **DFLT-03:** `cart_id` parameter defaults to "current" in cart tools

Phase 2 (New Core Tools) can now proceed with the confidence that smart defaults are available for reducing parameter requirements in the new semantic cart tools.
