# Phase 3: Convenience Tools - Research

**Researched:** 2026-01-23
**Domain:** FastMCP Tool Composition Patterns
**Confidence:** HIGH

## Summary

This phase implements 3 convenience tools (`cart.find_or_create`, `cart.set_quantity`, `cart.clear`) that wrap existing tools to provide higher-level operations for AI agents. These are "workflow reducers" - they combine multiple steps into single calls to simplify agent interaction.

The implementation approach is **direct tool wrapping**:
- `cart.find_or_create` calls `occ_client.get_cart()` then `occ_client.create_cart()` on 404
- `cart.set_quantity` is a semantic alias that wraps the existing `cart.update_item` logic
- `cart.clear` iterates entries calling `occ_client.delete_cart_entry()` for each

All three tools follow the same patterns established in Phase 2: tool registration in `app/tools/carts.py`, error handling via `handle_occ_error()`, and smart defaults from `settings`.

**Primary recommendation:** Implement all 3 tools as new `@server.tool()` decorated functions in the existing `app/tools/carts.py` register() function, using the OCC client directly for API calls (not wrapping other tools).

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| fastmcp | >=0.2.0 | MCP server framework | Project framework; provides `@server.tool()` decorator |
| httpx | >=0.27.0 | Async HTTP client (via occ_client) | Already used by OCC client layer |
| pydantic | v2 | Field validation and annotations | Used for all tool parameter definitions |

### Existing Code Patterns (Verified from codebase)

**Tool registration pattern:**
```python
# Source: app/tools/carts.py
def register(server: FastMCP) -> None:
    """Register cart-related tools with the FastMCP server."""

    @server.tool("cart.find_or_create", description="...")
    async def cart_find_or_create(
        ctx: Context,
        base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
        user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
    ) -> JsonObject:
        # implementation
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
| `occ_client.get_cart()` | `cart.find_or_create` | Check for existing cart |
| `occ_client.create_cart()` | `cart.find_or_create` | Create cart if not found |
| `occ_client.get_cart()` | `cart.set_quantity` | Fetch cart to find entry by product code |
| `occ_client.update_cart_entry()` | `cart.set_quantity` | Update entry quantity |
| `occ_client.delete_cart_entry()` | `cart.set_quantity` (when qty=0), `cart.clear` | Remove entry |
| `occ_client.get_cart()` | `cart.clear` | Fetch current cart entries |

## Architecture Patterns

### Tool Wrapping Pattern: Call OCC Client Directly

**What:** Convenience tools call `occ_client` methods directly, not other tools.

**When to use:** When the wrapper needs full control over error handling and response processing.

**Why:**
- Tools are MCP protocol boundaries - they shouldn't call other tools
- Direct OCC client access avoids unnecessary overhead
- Error handling can be tailored to the specific use case
- Progress reporting can be more granular

**Example:**
```python
# CORRECT: Direct OCC client call
@server.tool("cart.find_or_create", description="Get existing cart or create new one.")
async def cart_find_or_create(
    ctx: Context,
    base_site_id: Annotated[str, Field(...)] = settings.default_base_site_id,
    user_id: Annotated[str, Field(...)] = settings.default_user_id,
) -> JsonObject:
    try:
        return await occ_client.get_cart(base_site_id, user_id, "current")
    except OccApiError as error:
        if error.status_code == 404:
            return await occ_client.create_cart(base_site_id, user_id)
        await handle_occ_error(ctx, "cart.find_or_create", error)

# WRONG: Calling another tool (not possible in FastMCP architecture)
@server.tool("cart.find_or_create", ...)
async def cart_find_or_create(...):
    # Tools cannot call other tools - they're not functions, they're protocol endpoints
```

### Product Code Lookup Pattern

**What:** `cart.set_quantity` needs to find the entry number for a given product code.

**When to use:** When a convenience tool operates on product codes rather than entry numbers.

**Implementation:**
```python
@server.tool("cart.set_quantity", description="Set exact quantity for a product in cart.")
async def cart_set_quantity(
    ctx: Context,
    product_code: Annotated[str, Field(description="Product code to update.")],
    quantity: Annotated[int, Field(description="New quantity (0 to remove).", ge=0)] = 1,
    base_site_id: Annotated[str, Field(...)] = settings.default_base_site_id,
    cart_id: Annotated[str, Field(...)] = "current",
    user_id: Annotated[str, Field(...)] = settings.default_user_id,
) -> JsonObject:
    """Set product quantity in cart. Adds product if not present, removes if qty=0."""
    await ctx.report_progress(0, total=3, message="Finding cart entry")

    # 1. Get cart to find entry
    try:
        cart = await occ_client.get_cart(base_site_id, user_id, cart_id)
    except OccApiError as error:
        if error.status_code == 404:
            # No cart - create and add item
            await ctx.report_progress(1, total=3, message="No cart found, creating")
            new_cart = await occ_client.create_cart(base_site_id, user_id)
            new_cart_id = new_cart.get("guid") or new_cart.get("code")
            if quantity > 0:
                await ctx.report_progress(2, total=3, message="Adding product to new cart")
                return await occ_client.add_cart_entry(
                    base_site_id, user_id, new_cart_id,
                    payload={"product": {"code": product_code}, "quantity": quantity}
                )
            return new_cart
        await handle_occ_error(ctx, "cart.set_quantity", error)

    await ctx.report_progress(1, total=3, message="Searching for product entry")

    # 2. Find entry by product code
    entries = cart.get("entries", [])
    target_entry = None
    for entry in entries:
        entry_product = entry.get("product", {})
        if entry_product.get("code") == product_code:
            target_entry = entry
            break

    await ctx.report_progress(2, total=3, message="Updating quantity")

    # 3. Update, add, or remove
    if target_entry:
        entry_number = str(target_entry.get("entryNumber"))
        if quantity == 0:
            await occ_client.delete_cart_entry(base_site_id, user_id, cart_id, entry_number)
            return await occ_client.get_cart(base_site_id, user_id, cart_id)
        else:
            return await occ_client.update_cart_entry(
                base_site_id, user_id, cart_id, entry_number,
                payload={"quantity": quantity}
            )
    else:
        if quantity == 0:
            return cart  # Nothing to do
        return await occ_client.add_cart_entry(
            base_site_id, user_id, cart_id,
            payload={"product": {"code": product_code}, "quantity": quantity}
        )
```

### Batch Operations Pattern

**What:** `cart.clear` removes all entries from a cart.

**When to use:** When a convenience tool needs to operate on multiple items.

**Implementation:**
```python
@server.tool("cart.clear", description="Remove all items from cart while keeping the cart.")
async def cart_clear(
    ctx: Context,
    base_site_id: Annotated[str, Field(...)] = settings.default_base_site_id,
    cart_id: Annotated[str, Field(...)] = "current",
    user_id: Annotated[str, Field(...)] = settings.default_user_id,
) -> JsonObject:
    """Clear all items from the cart, leaving an empty cart."""
    await ctx.report_progress(0, total=2, message="Fetching cart")

    try:
        cart = await occ_client.get_cart(base_site_id, user_id, cart_id)
    except OccApiError as error:
        if error.status_code == 404:
            # No cart means no items to clear - return empty cart state
            await ctx.report_progress(1, total=2, message="No cart found, creating empty cart")
            return await occ_client.create_cart(base_site_id, user_id)
        await handle_occ_error(ctx, "cart.clear", error)

    entries = cart.get("entries", [])
    if not entries:
        await ctx.report_progress(1, total=2, message="Cart already empty")
        return cart

    await ctx.report_progress(1, total=2, message=f"Removing {len(entries)} item(s)")

    # Delete each entry - collect failures to report
    entry_numbers = [str(e.get("entryNumber")) for e in entries if "entryNumber" in e]
    for entry_number in entry_numbers:
        try:
            await occ_client.delete_cart_entry(base_site_id, user_id, cart_id, entry_number)
        except OccApiError:
            # Continue - partial clear is better than failure
            pass

    await ctx.report_progress(2, total=2, message="Cart cleared")

    # Return updated cart state
    return await occ_client.get_cart(base_site_id, user_id, cart_id)
```

### Anti-Patterns to Avoid

- **Calling tools from tools:** FastMCP tools are protocol endpoints, not composable functions. Always call `occ_client` directly.

- **Silent failures:** In `cart.clear`, if some entries fail to delete, continue but document the limitation.

- **Creating unnecessary OCC client methods:** Don't add `clear_cart()` to `app/occ_client/carts.py`. The iteration logic belongs in the tool layer.

- **Returning before progress completion:** Always report final progress state before returning.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Product-to-entry lookup | Custom cart indexing | Iterate `cart.get("entries", [])` and match `product.code` | Handles duplicate entries; simple enough for tool layer |
| Batch delete API | Custom OCC endpoint | Loop calling `delete_cart_entry()` | OCC doesn't provide bulk delete; iteration is explicit and clear |
| Cart existence check | Separate "exists" check | Try-get with 404 handling | Single network call; 404 is authoritative |

**Key insight:** Convenience tools add value through workflow simplification, not through new OCC API capabilities. The complexity is in the logic flow, not the HTTP operations.

## Common Pitfalls

### Pitfall 1: Tools Cannot Call Other Tools

**What goes wrong:** Attempting to call `cart.get` or `cart.update_item` from within `cart.set_quantity`.

**Why it happens:** FastMCP tools are decorated functions registered as protocol endpoints. They're not designed to call each other - there's no internal dispatch mechanism for tool-to-tool calls.

**How to avoid:** Always call `occ_client` methods directly. The OCC client is the shared layer that both tools can use.

**Warning signs:** Attempting to import and call another tool's function; getting "tool not found" errors.

### Pitfall 2: Duplicate Entry Handling in cart.set_quantity

**What goes wrong:** When a cart has multiple entries for the same product (different variations), `cart.set_quantity` may update only the first entry.

**Why it happens:** Product code lookup stops at the first match. E-commerce systems allow multiple entries for the same base product with different configurations.

**How to avoid:** For v1, update only the first matching entry. Document this behavior. Future enhancement could aggregate quantities or prompt for disambiguation.

**Warning signs:** Tests showing partial quantity updates when duplicate entries exist.

### Pitfall 3: Cart Clear Race Conditions

**What goes wrong:** `cart.clear` iterates entries but another process adds items during iteration.

**Why it happens:** Cart state can change between the initial GET and the delete calls.

**How to avoid:** Fetch final cart state after all deletes and return that. The final state will include any items added during the clear operation - acceptable for v1.

**Warning signs:** `cart.clear` returning a cart with unexpected items.

### Pitfall 4: cart.set_quantity with qty=0 on Non-existent Product

**What goes wrong:** Calling `cart.set_quantity(product_code="XYZ", quantity=0)` when product isn't in cart.

**Why it happens:** The tool should be idempotent - "set quantity to 0" means "ensure product is not in cart."

**How to avoid:** If product not found and quantity is 0, return current cart state unchanged. This is correct behavior (product already absent).

**Warning signs:** Errors when calling set_quantity(qty=0) on non-existent products.

### Pitfall 5: Progress Reporting Granularity

**What goes wrong:** Progress reports not reflecting actual work (e.g., reporting 100% before operations complete).

**Why it happens:** Placing `report_progress` calls in wrong sequence or using incorrect total values.

**How to avoid:** Structure progress to reflect actual phases:
- `0/total`: Starting operation
- `1/total`: Mid-operation (e.g., after lookup, before update)
- `total/total`: Complete

**Warning signs:** Progress bars showing completion before network calls finish.

## Code Examples

### TOOL-06: cart.find_or_create

```python
@server.tool("cart.find_or_create", description="Get existing cart or create a new one.")
async def cart_find_or_create(
    ctx: Context,
    base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
    user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
) -> JsonObject:
    """Return the current cart if it exists, otherwise create a new cart."""
    await ctx.report_progress(0, total=2, message="Checking for existing cart")
    try:
        payload = await occ_client.get_cart(base_site_id, user_id, "current")
        await ctx.report_progress(2, total=2, message="Using existing cart")
        return payload
    except OccApiError as error:
        if error.status_code == 404:
            await ctx.report_progress(1, total=2, message="Creating new cart")
            new_cart = await occ_client.create_cart(base_site_id, user_id)
            await ctx.report_progress(2, total=2, message="Cart created")
            return new_cart
        await handle_occ_error(ctx, "cart.find_or_create", error)
```

### TOOL-07: cart.set_quantity

```python
@server.tool("cart.set_quantity", description="Set exact quantity for a product in cart.")
async def cart_set_quantity(
    ctx: Context,
    product_code: Annotated[str, Field(description="Product code to update.")],
    quantity: Annotated[int, Field(description="New quantity (0 to remove from cart).", ge=0)] = 1,
    base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
    cart_id: Annotated[str, Field(description="Cart identifier.")] = "current",
    user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
) -> JsonObject:
    """Set product to exact quantity. Adds product if missing, removes if qty=0."""
    await ctx.report_progress(0, total=3, message="Finding cart and product entry")

    # Get cart
    try:
        cart = await occ_client.get_cart(base_site_id, user_id, cart_id)
    except OccApiError as error:
        if error.status_code == 404 and cart_id == "current":
            # No cart - create and add product if quantity > 0
            await ctx.report_progress(1, total=3, message="Creating new cart")
            new_cart = await occ_client.create_cart(base_site_id, user_id)
            if quantity > 0:
                await ctx.report_progress(2, total=3, message="Adding product")
                new_cart_id = new_cart.get("guid") or new_cart.get("code")
                return await occ_client.add_cart_entry(
                    base_site_id, user_id, new_cart_id,
                    payload={"product": {"code": product_code}, "quantity": quantity}
                )
            await ctx.report_progress(3, total=3, message="Done")
            return new_cart
        await handle_occ_error(ctx, "cart.set_quantity", error)

    await ctx.report_progress(1, total=3, message="Finding product entry")

    # Find entry by product code
    entries = cart.get("entries", [])
    target_entry = None
    for entry in entries:
        entry_product = entry.get("product", {})
        if entry_product.get("code") == product_code:
            target_entry = entry
            break

    await ctx.report_progress(2, total=3, message="Updating cart")

    if target_entry:
        entry_number = str(target_entry.get("entryNumber"))
        if quantity == 0:
            await occ_client.delete_cart_entry(base_site_id, user_id, cart_id, entry_number)
            result = await occ_client.get_cart(base_site_id, user_id, cart_id)
        else:
            result = await occ_client.update_cart_entry(
                base_site_id, user_id, cart_id, entry_number,
                payload={"quantity": quantity}
            )
    else:
        if quantity == 0:
            result = cart  # Product not in cart, nothing to do
        else:
            result = await occ_client.add_cart_entry(
                base_site_id, user_id, cart_id,
                payload={"product": {"code": product_code}, "quantity": quantity}
            )

    await ctx.report_progress(3, total=3, message="Quantity updated")
    return result
```

### TOOL-08: cart.clear

```python
@server.tool("cart.clear", description="Remove all items from cart while keeping the cart.")
async def cart_clear(
    ctx: Context,
    base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
    cart_id: Annotated[str, Field(description="Cart identifier.")] = "current",
    user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
) -> JsonObject:
    """Remove all entries from the cart, leaving an empty cart."""
    await ctx.report_progress(0, total=2, message="Fetching cart")

    try:
        cart = await occ_client.get_cart(base_site_id, user_id, cart_id)
    except OccApiError as error:
        if error.status_code == 404 and cart_id == "current":
            # No cart - create empty one
            await ctx.report_progress(1, total=2, message="Creating empty cart")
            new_cart = await occ_client.create_cart(base_site_id, user_id)
            await ctx.report_progress(2, total=2, message="Done")
            return new_cart
        await handle_occ_error(ctx, "cart.clear", error)

    entries = cart.get("entries", [])
    if not entries:
        await ctx.report_progress(2, total=2, message="Cart already empty")
        return cart

    await ctx.report_progress(1, total=2, message=f"Clearing {len(entries)} item(s)")

    # Delete each entry
    entry_numbers = [str(e.get("entryNumber")) for e in entries if "entryNumber" in e]
    for entry_number in entry_numbers:
        try:
            await occ_client.delete_cart_entry(base_site_id, user_id, cart_id, entry_number)
        except OccApiError:
            # Continue on error - partial clear acceptable
            pass

    # Return final cart state
    result = await occ_client.get_cart(base_site_id, user_id, cart_id)
    await ctx.report_progress(2, total=2, message="Cart cleared")
    return result
```

## State of the Art

| Approach | Use Case | Tradeoff |
|----------|----------|----------|
| Call existing tools | When tools have no internal logic dependencies | Not possible - tools aren't composable functions |
| Call occ_client directly | When wrapper needs control over flow/error handling | Recommended for this phase |
| Add new occ_client methods | When new API endpoints exist | Not needed here - using existing endpoints |

**No changes to:**
- OCC client layer (`app/occ_client/carts.py`) - no new methods needed
- Error handling patterns (`app/tools/common.py`) - reuse existing
- Settings (`app/settings.py`) - no new settings needed
- Tool registration architecture - add to existing `register()` function

## Open Questions

1. **Should `cart.set_quantity` aggregate quantities across duplicate entries?**
   - What we know: OCC allows multiple entries for same product code
   - What's unclear: Whether to sum quantities or update first match only
   - Recommendation: Update first match only for v1. Document this limitation. Aggregation would require removing all matching entries and adding a new aggregated one - complex behavior that may surprise users.

2. **Should `cart.clear` fail if any entry deletion fails?**
   - What we know: Individual entry deletes can fail independently
   - What's unclear: Whether partial clear is acceptable or should be atomic
   - Recommendation: Continue on error, return final cart state. Let caller detect if clear was incomplete by checking entry count. This is more robust than full rollback.

3. **Should `cart.find_or_create` use `cart_id="current"` or support named carts?**
   - What we know: `cart.get` supports explicit cart_id
   - What's unclear: Whether convenience tools should work with named carts
   - Recommendation: Support named carts via `cart_id` parameter (default "current"). This provides flexibility without complexity.

## Sources

### Primary (HIGH confidence)
- **Existing codebase patterns** - All tool patterns verified from:
  - `app/tools/carts.py` - Existing cart CRUD and semantic tools (Phase 2)
  - `app/tools/common.py` - Error handling pattern
  - `app/occ_client/carts.py` - OCC client methods to reuse
  - `app/utils.py` - `OccApiError` structure
  - `tests/test_integration_cart_flow.py` - Test patterns
- **FastMCP documentation** - Tool registration with `@server.tool()` decorator

### Secondary (MEDIUM confidence)
- **Project CLAUDE.md** - Architecture patterns and mixin design
- **Phase 2 research** - Confirmed patterns from `02-RESEARCH.md`

### Tertiary (LOW confidence)
- None - All findings verified from codebase

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - All patterns verified from existing codebase
- Architecture: HIGH - Following established project patterns from Phase 2
- Pitfalls: HIGH - Tool composition limitations verified from FastMCP architecture
- Code examples: HIGH - Based on verified codebase patterns

**Research date:** 2026-01-23
**Valid until:** 60 days (FastMCP and project patterns are stable)
