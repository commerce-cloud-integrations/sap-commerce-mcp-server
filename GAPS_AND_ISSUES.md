# Implementation Gaps and Issues

Date: 2026-02-05

This document captures a comprehensive review of the current implementation, highlighting functional gaps, architectural risks, and mismatches with the intended design. It is intended to guide remediation and prioritization.

**Scope**
FastMCP server implementation under `app/`, supporting tools in `app/tools/` and OCC client mixins in `app/occ_client/`, with validation against `README.md`, `DESIGN.md`, and `LOCAL_TESTING_SUMMARY.md`.

## Executive Summary
The core discovery and cart tooling is implemented, but there were critical gaps around documentation assets, session isolation, and the “current cart” flow for anonymous users. Product search and ASM cart binding are now implemented; checkout flow and payment remain unimplemented. Several tool behaviors are inconsistent or brittle, which will impact client integrations.

## Critical (P0)
1. **Missing OCC docs asset breaks server resource and tests** `[COMPLETED]`
`app/server.py` references `docs/api-docs.json`, but the `docs/` folder and spec file are not present in the repo. `tests/test_smoke.py` fails because it asserts this file exists. `resource://occ/docs` is also invalid.
Files: `app/server.py`, `tests/test_smoke.py`.

2. **No session isolation despite session-dependent flows** `[COMPLETED]`
The global `occ_client` instance is shared across all clients and requests. OCC sessions (e.g., “current” cart, ASM impersonation) are not scoped per client, so one user’s cart or ASM context can bleed into another’s session. This contradicts the intended design.
Files: `app/server.py`, `app/occ_client/__init__.py`.

## High (P1)
3. **Anonymous “current cart” is unreliable by default** `[COMPLETED]`
Tools default to `cart_id="current"` and `user_id="anonymous"`, but local testing shows “current” carts return 401 for anonymous usage. `cart.find_or_create` only handles 404, so it fails in the scenario it is meant to solve.
Files: `app/tools/carts.py`, `LOCAL_TESTING_SUMMARY.md`.

4. **Inconsistent tool responses for cart operations** `[COMPLETED]`
Some cart tools return a full cart, others return a cart modification, and others return metadata. For example, `cart.update_item` returns cart data on delete but modification data on update. `cart.set_quantity` can return cart, modification, or add response. This is brittle for clients.
Files: `app/tools/carts.py`.

5. **Potential `UnboundLocalError` in `cart.add_item`** `[COMPLETED]`
If the fallback cart creation returns neither `guid` nor `code`, `payload` is never assigned and the tool returns an undefined variable.
Files: `app/tools/carts.py`.

6. **OAuth error handling is incomplete** `[COMPLETED]`
Token fetch does not guard against transport errors or invalid JSON. Failures can escape as raw exceptions instead of `OccApiError`, bypassing `handle_occ_error`.
Files: `app/occ_client/base.py`.

7. **No persistent cart context** `[COMPLETED]`
Tools attempt to use “current” carts but do not store or update cart IDs per client. The design expects internal cart state, but the implementation is stateless beyond the `current` default.
Files: `app/tools/carts.py`, `DESIGN.md`.

8. **Product search endpoint not implemented** `[COMPLETED]`
`DESIGN.md` calls for product search (`/products/search?query=...`), but there is no OCC mixin method or MCP tool for it.
Files: `app/occ_client/products.py`, `app/tools/products.py`, `DESIGN.md`.

9. **ASM impersonation/bind-cart flow not implemented** `[COMPLETED]`
The design calls for impersonation and cart binding, but there are no tools or OCC client methods for this flow.
Files: `app/occ_client/asm.py`, `app/tools/asm.py`, `DESIGN.md`.

## Medium (P2)
10. **Server instructions are misleading** `[COMPLETED]`
`app/server.py` declares “discovery endpoints” only, but the server includes carts and ASM tools. This reduces tool discoverability and prompt alignment.
Files: `app/server.py`.

11. **Integration test expectation mismatch** `[COMPLETED]`
`tests/test_integration_cart_flow.py` expects `cart.update_item` (with qty=0) to return metadata status, but the tool returns a cart payload. This test will fail or be brittle.
Files: `tests/test_integration_cart_flow.py`, `app/tools/carts.py`.

12. **`reset_occ_client()` in tests is ineffective** `[COMPLETED]`
Tools import `occ_client` at module import time. Reassigning `app.occ_client.occ_client` in tests does not update these references, so the reset does not affect the tools.
Files: `tests/integration_utils.py`, `app/tools/*.py`.

13. **Read-only endpoints exposed as tools rather than resources** `[COMPLETED]`
All endpoints are MCP tools. This works but differs from the design intent of exposing read-only data via resources.
Files: `app/tools/*.py`, `DESIGN.md`.

14. **Configuration defaults are inconsistent** `[COMPLETED]`
`Settings` defaults `OCC_BASE_URL` to localhost, while `.env.example` leaves it blank and `README.md` implies a public tenant default. Users can end up in a misconfigured state after copying `.env.example`.
Files: `app/settings.py`, `.env.example`, `README.md`.

## Not Implemented (Design vs. Current Code)
1. Checkout flow tools for delivery address, delivery mode, guest email, and place order. `[TODO]`
2. Payment integration (Stripe or SAP PaymentDetails workflow). `[TODO]`
3. ASM impersonation lifecycle (bind cart, end session). `[COMPLETED]`
4. MCP‑level authentication/authorization and audit controls. `[COMPLETED]`
5. Client‑scoped session management for carts and ASM context. `[COMPLETED]`

## Recommendations (High Level)
1. Fix critical documentation asset and update smoke test expectations.
2. Implement per‑client session state and cart ID tracking, or remove “current” defaults for anonymous usage.
3. Normalize cart tool responses to a consistent shape.
4. Add missing endpoints: product search and ASM impersonation/bind cart.
5. Align instructions and config defaults with actual behavior.
