# Phase 2: New Core Tools - Research

**Researched:** 2026-01-23
**Domain:** FastMCP Tool Design + SAP Commerce OCC Cart API
**Confidence:** HIGH

## Summary

This phase implements 5 new "semantic" cart tools (`cart.get`, `cart.create`, `cart.add_item`, `cart.update_item`, `cart.delete`) that provide a simplified interface for AI agents. Unlike the existing CRUD tools (`carts.*`, `cartEntries.*`), these new tools are designed for conversational AI use cases with:

1. **Simplified parameters** - All optional except business-critical ones (e.g., product code)
2. **Auto-create behavior** - `cart.add_item` creates a cart if "current" doesn't exist
3. **Semantic operations** - `cart.update_item` handles both update and removal (qty=0)
4. **Consistent namespace** - All tools use `cart.*` prefix for discoverability

The implementation reuses existing OCC client methods from `app/occ_client/carts.py` without modifications. New tools are added to `app/tools/carts.py` in the same `register()` function.

**Primary recommendation:** Implement all 5 tools in `app/tools/carts.py` using the existing OCC client methods, with `cart.add_item` catching "cart not found" errors and auto-creating a cart before retrying.

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| fastmcp | >=0.2.0 | MCP server framework and tool registration | Project framework; provides `@server.tool()` decorator |
| httpx | >=0.27.0 | Async HTTP client (via occ_client) | Already used by OCC client layer |
| pydantic | v2 | Field validation and annotations | Used for all tool parameter definitions |

### Existing Code Patterns (Verified from codebase)

**Tool registration pattern:**
```python
# Source: app/tools/carts.py
def register(server: FastMCP) -> None:
    """Register cart-related tools with the FastMCP server."""

    @server.tool("carts.get", description="Fetch a cart by ID.")
    async def carts_get(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        cart_id: Annotated[str, Field(description="Cart identifier.")] = "current",
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
        fields: Annotated[str | None, Field(description="Fields selector.")] = None,
    ) -> JsonObject:
        await ctx.report_progress(0, total=1, message="Fetching cart")
        try:
            payload = await occ_client.get_cart(
                base_site_id,
                user_id,
                cart_id,
                fields=fields,
            )
        except OccApiError as error:
            await handle_occ_error(ctx, "carts.get", error)
        await ctx.report_progress(1, total=1, message="Cart retrieved")
        return payload
```

**Error handling pattern:**
```python
# Source: app/tools/common.py
async def handle_occ_error(ctx: Context, tool_name: str, error: OccApiError) -> NoReturn:
    """Log OCC API errors and re-raise as ToolError."""
    await ctx.error(f"{tool_name} failed: {error}", extra=error.to_dict())
    raise ToolError(str(error)) from error
```

### OCC Client Methods to Reuse

| Existing Method | Used By New Tool | Purpose |
|-----------------|------------------|---------|
| `occ_client.get_cart()` | `cart.get` | Fetch cart by ID |
| `occ_client.create_cart()` | `cart.create`, `cart.add_item` (fallback) | Create new cart |
| `occ_client.add_cart_entry()` | `cart.add_item` | Add product to cart |
| `occ_client.update_cart_entry()` | `cart.update_item` | Update entry quantity |
| `occ_client.delete_cart_entry()` | `cart.update_item` (when qty=0) | Remove entry |
| `occ_client.delete_cart()` | `cart.delete` | Delete entire cart |

## Architecture Patterns

### Tool File Organization

**What:** All cart tools (existing `carts.*`/`cartEntries.*` and new `cart.*`) live in `app/tools/carts.py`.

**Structure:**
```python
# app/tools/carts.py
def register(server: FastMCP) -> None:
    """Register cart-related tools with the FastMCP server."""

    # Existing CRUD tools (carts.*, cartEntries.*) - already present

    # NEW: Semantic cart tools (cart.*)
    @server.tool("cart.get", ...)
    async def cart_get(...): ...

    @server.tool("cart.create", ...)
    async def cart_create(...): ...

    @server.tool("cart.add_item", ...)
    async def cart_add_item(...): ...

    @server.tool("cart.update_item", ...)
    async def cart_update_item(...): ...

    @server.tool("cart.delete", ...)
    async def cart_delete(...): ...
```

**Why:** Single `register()` function per domain is the established pattern. Adding new tools to the same file keeps related functionality together and requires no changes to `app/tools/__init__.py`.

### Parameter Ordering Pattern

**What:** Required parameters precede optional parameters in tool signatures.

**Example:**
```python
# Correct - required before optional
async def cart_add_item(
    ctx: Context,
    product_code: Annotated[str, Field(...)],  # Required - business critical
    quantity: Annotated[int, Field(...)] = 1,  # Optional - has default
    base_site_id: Annotated[str, Field(...)] = settings.default_base_site_id,  # Optional
    cart_id: Annotated[str, Field(...)] = "current",  # Optional
    user_id: Annotated[str, Field(...)] = settings.default_user_id,  # Optional
) -> JsonObject:
```

**Why:** Python's syntax requires parameters with defaults to follow parameters without defaults. This is already the established pattern in the codebase.

### Auto-Create Pattern for cart.add_item

**What:** `cart.add_item` catches "cart not found" errors and auto-creates a cart before retrying.

**Implementation:**
```python
@server.tool("cart.add_item", description="Add a product to the current cart, creating a cart if needed.")
async def cart_add_item(
    ctx: Context,
    product_code: Annotated[str, Field(description="Product code to add.")],
    quantity: Annotated[int, Field(description="Quantity to add.", ge=1)] = 1,
    base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
    cart_id: Annotated[str, Field(description="Cart identifier (defaults to 'current').")] = "current",
    user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
) -> JsonObject:
    await ctx.report_progress(0, total=2, message="Adding item to cart")
    try:
        payload = await occ_client.add_cart_entry(
            base_site_id,
            user_id,
            cart_id,
            payload={"product": {"code": product_code}, "quantity": quantity},
        )
    except OccApiError as error:
        # Auto-create cart if "current" doesn't exist
        if error.status_code == 404 and cart_id == "current":
            await ctx.report_progress(1, total=2, message="Cart not found, creating new cart")
            new_cart = await occ_client.create_cart(base_site_id, user_id)
            new_cart_id = new_cart.get("guid") or new_cart.get("code")
            payload = await occ_client.add_cart_entry(
                base_site_id,
                user_id,
                new_cart_id,
                payload={"product": {"code": product_code}, "quantity": quantity},
            )
        else:
            await handle_occ_error(ctx, "cart.add_item", error)
    await ctx.report_progress(2, total=2, message="Item added")
    return payload
```

**Why:** AI agents expect "add to cart" to just work. Requiring the agent to first call `cart.create` creates unnecessary friction.

### Anti-Patterns to Avoid

- **Creating new OCC client methods:** Don't add new methods to `app/occ_client/carts.py`. The existing methods are sufficient.

- **Wrapping OCC responses:** Don't transform the OCC response structure. Return the raw OCC JSON so clients get full data.

- **Separate register function:** Don't create a `register_cart_semantic_tools()` function. Add new tools to the existing `register()` in `app/tools/carts.py`.

- **Hardcoding defaults:** Always use `settings.default_base_site_id` and `settings.default_user_id` for defaults, not string literals.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Cart auto-create detection | Custom cart existence checking | Try add, catch 404, create, retry | 404 on add is authoritative; avoids extra GET request |
| Entry removal by quantity | Special "remove" parameter | Use qty=0 in update, fall back to delete | Matches requirement; consistent with e-commerce UX |
| Response transformation | Custom cart summary models | Return raw OCC JSON | Full data available to clients; no data loss |

**Key insight:** The OCC API already returns complete cart data. Transforming it creates maintenance burden and loses data that might be useful to AI agents.

## Common Pitfalls

### Pitfall 1: Auto-Create Race Condition

**What goes wrong:** Multiple concurrent `cart.add_item` calls each detect "no cart" and create multiple carts.

**Why it happens:** If two agents add items simultaneously, both may get 404 and both create carts.

**How to avoid:** For v1 scope, accept this edge case. The "current" cart will be the last modified cart, so subsequent operations will converge. In production, a cart lock or session token would be needed (out of scope for this phase).

**Warning signs:** Tests creating multiple carts for the same user when run in parallel.

### Pitfall 2: Conflicting Tool Names

**What goes wrong:** New `cart.get` conflicts with existing `carts.get` in MCP clients that don't distinguish namespace separators.

**Why it happens:** Some MCP clients may treat `.` as a flat namespace character rather than a hierarchical separator.

**How to avoid:** The tool names are distinct: `carts.get` (plural) vs `cart.get` (singular). This is intentional and follows the requirement specification.

**Warning signs:** MCP client tool listing showing duplicate or ambiguous tool names.

### Pitfall 3: Entry Number vs Product Code Lookup

**What goes wrong:** `cart.update_item` needs `entry_number` but AI agents may try to use `product_code`.

**Why it happens:** OCC uses `entryNumber` (integer position) for updates, not product codes. Multiple entries for the same product have different entry numbers.

**How to avoid:** `cart.update_item` should accept `entry_number` as the primary identifier. For v1, document that agents must first call `cart.get` to retrieve entry numbers before updating.

**Warning signs:** Tests failing because `cart.update_item` can't find the product by code.

### Pitfall 4: qty=0 Removal Does Not Update Entry

**What goes wrong:** Setting `quantity=0` in `update_cart_entry` might not remove the entry in all OCC configurations.

**Why it happens:** Some SAP Commerce configurations require explicit entry deletion rather than zero-quantity updates.

**How to avoid:** In `cart.update_item`, if `quantity == 0`, call `delete_cart_entry()` instead of `update_cart_entry()`. This ensures consistent removal behavior.

**Warning signs:** `cart.update_item` with `qty=0` returns a cart with the entry still present at quantity 0.

### Pitfall 5: Test Pollution with "current" Cart

**What goes wrong:** Tests using `cart_id="current"` interfere with each other by sharing the same cart.

**Why it happens:** The "current" cart is per-user and persists across test calls.

**How to avoid:** Tests should create a named cart (not "current") for isolated testing, or clean up carts after each test. The existing `test_integration_cart_flow.py` shows this pattern by creating and deleting explicit carts.

**Warning signs:** Tests passing in isolation but failing when run together.

## Code Examples

### TOOL-01: cart.get

```python
@server.tool("cart.get", description="Get the current cart with entries and totals.")
async def cart_get(
    ctx: Context,
    base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
    cart_id: Annotated[str, Field(description="Cart identifier (defaults to 'current').")] = "current",
    user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
) -> JsonObject:
    """Get cart contents with all entries and calculated totals."""
    await ctx.report_progress(0, total=1, message="Fetching cart")
    try:
        payload = await occ_client.get_cart(
            base_site_id,
            user_id,
            cart_id,
        )
    except OccApiError as error:
        await handle_occ_error(ctx, "cart.get", error)
    await ctx.report_progress(1, total=1, message="Cart retrieved")
    return payload
```

### TOOL-02: cart.create

```python
@server.tool("cart.create", description="Create a new empty cart.")
async def cart_create(
    ctx: Context,
    base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
    user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
) -> JsonObject:
    """Create a new empty cart for the user."""
    await ctx.report_progress(0, total=1, message="Creating cart")
    try:
        payload = await occ_client.create_cart(
            base_site_id,
            user_id,
        )
    except OccApiError as error:
        await handle_occ_error(ctx, "cart.create", error)
    await ctx.report_progress(1, total=1, message="Cart created")
    return payload
```

### TOOL-03: cart.add_item (with auto-create)

```python
@server.tool("cart.add_item", description="Add a product to the current cart, creating a cart if needed.")
async def cart_add_item(
    ctx: Context,
    product_code: Annotated[str, Field(description="Product code to add to cart.")],
    quantity: Annotated[int, Field(description="Quantity to add.", ge=1)] = 1,
    base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
    cart_id: Annotated[str, Field(description="Cart identifier (defaults to 'current').")] = "current",
    user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
) -> JsonObject:
    """Add a product to cart. If no current cart exists, create one first."""
    await ctx.report_progress(0, total=2, message="Adding item to cart")
    try:
        payload = await occ_client.add_cart_entry(
            base_site_id,
            user_id,
            cart_id,
            payload={"product": {"code": product_code}, "quantity": quantity},
        )
    except OccApiError as error:
        # Auto-create cart if "current" doesn't exist
        if error.status_code == 404 and cart_id == "current":
            await ctx.report_progress(1, total=2, message="Cart not found, creating new cart")
            new_cart = await occ_client.create_cart(base_site_id, user_id)
            new_cart_id = new_cart.get("guid") or new_cart.get("code")
            if not new_cart_id:
                await handle_occ_error(ctx, "cart.add_item", error)
            payload = await occ_client.add_cart_entry(
                base_site_id,
                user_id,
                new_cart_id,
                payload={"product": {"code": product_code}, "quantity": quantity},
            )
        else:
            await handle_occ_error(ctx, "cart.add_item", error)
    await ctx.report_progress(2, total=2, message="Item added to cart")
    return payload
```

### TOOL-04: cart.update_item (with qty=0 removal)

```python
@server.tool("cart.update_item", description="Update cart entry quantity or remove item (set quantity to 0).")
async def cart_update_item(
    ctx: Context,
    entry_number: Annotated[int, Field(description="Entry number in cart (from cart.get).")],
    quantity: Annotated[int, Field(description="New quantity (0 to remove item).", ge=0)] = 1,
    base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
    cart_id: Annotated[str, Field(description="Cart identifier (defaults to 'current').")] = "current",
    user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
) -> JsonObject:
    """Update an entry's quantity or remove it entirely."""
    await ctx.report_progress(0, total=1, message="Updating cart entry")
    try:
        # Use DELETE for removal (qty=0), PUT for quantity update
        if quantity == 0:
            metadata = await occ_client.delete_cart_entry(
                base_site_id,
                user_id,
                cart_id,
                str(entry_number),
            )
            # Fetch updated cart after deletion
            payload = await occ_client.get_cart(base_site_id, user_id, cart_id)
        else:
            payload = await occ_client.update_cart_entry(
                base_site_id,
                user_id,
                cart_id,
                str(entry_number),
                payload={"quantity": quantity},
            )
    except OccApiError as error:
        await handle_occ_error(ctx, "cart.update_item", error)
    await ctx.report_progress(1, total=1, message="Entry updated")
    return payload
```

### TOOL-05: cart.delete

```python
@server.tool("cart.delete", description="Delete the entire cart.")
async def cart_delete(
    ctx: Context,
    base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
    cart_id: Annotated[str, Field(description="Cart identifier (defaults to 'current').")] = "current",
    user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
) -> dict[str, Any]:
    """Delete the specified cart entirely."""
    await ctx.report_progress(0, total=1, message="Deleting cart")
    try:
        metadata = await occ_client.delete_cart(base_site_id, user_id, cart_id)
    except OccApiError as error:
        await handle_occ_error(ctx, "cart.delete", error)
    await ctx.report_progress(1, total=1, message="Cart deleted")
    return metadata
```

## State of the Art

| Old Approach (Existing CRUD Tools) | New Approach (Semantic Tools) | When Changed | Impact |
|-------------------------------------|------------------------------|--------------|--------|
| `carts.get(cart_id=..., user_id=..., base_site_id=...)` | `cart.get()` (all optional) | This phase | AI agents can call without knowing IDs |
| `cartEntries.add(entry={...}, cart_id=..., user_id=..., base_site_id=...)` | `cart.add_item(product_code, qty=1)` | This phase | Simplified API for common operations |
| Manual cart creation before adding items | Auto-create on first add | This phase | Better UX for conversational AI |

**No changes to:**
- OCC client layer (`app/occ_client/carts.py`)
- Error handling patterns (`app/tools/common.py`)
- Settings (`app/settings.py`)
- Tool registration architecture

## Open Questions

1. **Should `cart.update_item` support product_code lookup instead of entry_number?**
   - What we know: OCC API requires `entryNumber` for updates
   - What's unclear: Whether agents should abstract this or require explicit entry numbers
   - Recommendation: Require `entry_number` for v1. Document that agents call `cart.get` first to get entry numbers. Product code lookup would require iterating entries to find matches, which is error-prone with duplicate entries.

2. **What should `cart.delete` return when cart is already deleted?**
   - What we know: OCC returns 404 if cart doesn't exist
   - What's unclear: Whether to surface this as an error or return success
   - Recommendation: Let OCC errors propagate via `handle_occ_error`. Idempotent delete is "nice to have" but not required for v1.

3. **Should we add integration tests for the new `cart.*` tools?**
   - What we know: Existing `test_integration_cart_flow.py` tests the CRUD tools
   - What's unclear: Whether to add new tests or extend existing ones
   - Recommendation: Add a new test function `test_cart_semantic_tools_flow()` in `test_integration_cart_flow.py` that exercises the new `cart.*` tools specifically.

## Sources

### Primary (HIGH confidence)
- **Existing codebase patterns** - All tool patterns verified from:
  - `app/tools/carts.py` - Existing cart CRUD tools
  - `app/tools/common.py` - Error handling pattern
  - `app/occ_client/carts.py` - OCC client methods to reuse
  - `app/settings.py` - Settings defaults
  - `tests/test_integration_cart_flow.py` - Test patterns
- **FastMCP documentation** - Tool registration with `@server.tool()` decorator
- **Pydantic v2 documentation** - Field annotation patterns with `Annotated`

### Secondary (MEDIUM confidence)
- **SAP Commerce OCC Cart API documentation** - Confirms cart entry update/delete behavior
- **Project CLAUDE.md** - Architecture patterns and mixin design

### Tertiary (LOW confidence)
- None - All findings verified from codebase or official documentation

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - All patterns verified from existing codebase
- Architecture: HIGH - Following established project patterns
- Pitfalls: MEDIUM - Auto-create edge cases identified; will need runtime validation
- Code examples: HIGH - Based on verified codebase patterns

**Research date:** 2026-01-23
**Valid until:** 60 days (FastMCP and project patterns are stable; OCC API is stable)
