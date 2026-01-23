# Phase 4: Cleanup - Research

**Researched:** 2026-01-23
**Domain:** Codebase cleanup, tool removal, test updates
**Confidence:** HIGH

## Summary

This phase focuses on removing the legacy cart tools (`carts.*` and `cartEntries.*`) that have been replaced by the new semantic `cart.*` tools implemented in phases 2-3. The codebase currently contains both old and new tools in the same file (`app/tools/carts.py`), and tests reference the old tool names.

The cleanup is straightforward because:
1. All old tools are in a single contiguous block at the top of `app/tools/carts.py` (lines 21-247)
2. All new tools are in a separate contiguous block (lines 249-505)
3. Only two test files reference the old tools: `test_smoke.py` and `test_integration_cart_flow.py`
4. No production code outside of tests references these tool names

**Primary recommendation:** Update tests first to use new tools, then remove old tool functions from `app/tools/carts.py`. This ensures tests stay green throughout the cleanup.

## Standard Stack

No new libraries are needed for this phase. The cleanup uses existing tooling:

| Tool | Purpose | Why Used |
|------|---------|----------|
| pytest | Test runner | Verify new tests work before removing old tools |
| ruff | Linter | Ensure clean code after removal |

**Installation:** None required (already in project dependencies)

## Architecture Patterns

### File Structure

```
app/tools/carts.py
├── Lines 21-47:    carts.list (OLD - remove)
├── Lines 48-73:    carts.create (OLD - remove)
├── Lines 75-94:    carts.get (OLD - remove)
├── Lines 96-109:   carts.delete (OLD - remove)
├── Lines 111-130:  cartEntries.list (OLD - remove)
├── Lines 132-153:  cartEntries.add (OLD - remove)
├── Lines 155-176:  cartEntries.get (OLD - remove)
├── Lines 178-201:  cartEntries.update (OLD - remove)
├── Lines 203-226:  cartEntries.patch (OLD - remove)
├── Lines 228-247:  cartEntries.delete (OLD - remove)
├── Lines 249-266:  cart.get (NEW - keep)
├── Lines 268-283:  cart.create (NEW - keep)
├── Lines 285-323:  cart.add_item (NEW - keep)
├── Lines 325-358:  cart.update_item (NEW - keep)
├── Lines 360-374:  cart.delete (NEW - keep)
├── Lines 376-395:  cart.find_or_create (NEW - keep)
├── Lines 397-462:  cart.set_quantity (NEW - keep)
└── Lines 464-505:  cart.clear (NEW - keep)
```

### Removal Pattern

**Pattern:** Delete entire function definitions including `@server.tool()` decorator

```python
# OLD - Remove this entire block
@server.tool("carts.list", description="List carts for a user (defaults to anonymous).")
async def carts_list(
    ctx: Context,
    base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
    # ... rest of function
) -> JsonObject:
    # ... implementation

# NEW - Keep this
@server.tool("cart.get", description="Get the current cart with entries and totals.")
async def cart_get(
    # ... implementation
) -> JsonObject:
    # ... implementation
```

### Test Update Pattern

Replace old tool calls with new semantic equivalents:

| Old Tool Call | New Tool Call | Notes |
|--------------|---------------|-------|
| `carts.create` | `cart.create` | Direct replacement |
| `carts.get` | `cart.get` | Direct replacement |
| `carts.delete` | `cart.delete` | Direct replacement |
| `cartEntries.add` | `cart.add_item` | New signature: `product_code`, `quantity` |
| `cartEntries.update` | `cart.update_item` | New signature: `entry_number`, `quantity` |
| `cartEntries.delete` | `cart.update_item(..., quantity=0)` | Semantic replacement |
| `cartEntries.list` | `cart.get` | Entries are in `entries` key |
| `cartEntries.get` | `cart.get` | Entry in `entries` array |
| `cartEntries.patch` | `cart.update_item` | PUT handles same use cases |

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Commenting out code | `# @server.tool(...)` | Delete entirely | Dead code confuses future readers |
| Migration scripts | Manual search/replace | Direct test rewrites | Only 2 test files, manual is clearer |
| Tool aliases | Keep old names calling new | Remove old names | Defeats purpose of semantic API |

**Key insight:** The new tools are functionally complete replacements. Keeping old tools "just in case" creates API bloat and confusion for AI agents.

## Common Pitfalls

### Pitfall 1: Removing Tools Before Updating Tests

**What goes wrong:** Tests fail because they still reference deleted tools
**Why it happens:** Removal happens before test migration
**How to avoid:** Update tests first, verify they pass, then remove tools
**Warning signs:** pytest reports "Missing tool registrations" or "Tool not found"

### Pitfall 2: Forgetting Error Handler References

**What goes wrong:** Old tool names still referenced in `handle_occ_error()` calls
**Why it happens:** Error handlers use tool name strings for context
**How to avoid:** Remove the entire function definition including error handler calls
**Warning signs:** N/A - these are in the deleted functions

### Pitfall 3: Missing Test Updates in `test_smoke.py`

**What goes wrong:** Smoke test `test_tools_registered()` expects old tool names
**Why it happens:** Expected set is hardcoded
**How to avoid:** Replace old tool names with new 8 cart.* tools in expected set
**Warning signs:** Smoke test fails with "Missing tool registrations"

### Pitfall 4: Incomplete Test Rewrite in `test_integration_cart_flow.py`

**What goes wrong:** Integration tests partially updated, still call old tools
**Why it happens:** Multiple tool calls spread across large test function
**How to avoid:** Systematically replace each old tool call with new equivalent
**Warning signs:** Integration tests fail with "Tool not found" or wrong parameters

## Code Examples

### Tool Removal (What to Delete)

```python
# Lines 21-47: DELETE THIS
@server.tool("carts.list", description="List carts for a user (defaults to anonymous).")
async def carts_list(
    ctx: Context,
    base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
    user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
    current_page: Annotated[int | None, Field(ge=0)] = None,
    page_size: Annotated[int | None, Field(ge=1)] = None,
    sort: Annotated[str | None, Field(description="Optional sort key." )] = None,
    saved_carts_only: Annotated[bool | None, Field(description="Return only saved carts.")] = None,
    fields: Annotated[str | None, Field(description="Fields selector.")] = None,
) -> JsonObject:
    await ctx.report_progress(0, total=1, message="Fetching carts")
    try:
        payload = await occ_client.get_carts(
            base_site_id,
            user_id,
            current_page=current_page,
            page_size=page_size,
            sort=sort,
            saved_carts_only=saved_carts_only,
            fields=fields,
        )
    except OccApiError as error:
        await handle_occ_error(ctx, "carts.list", error)
    await ctx.report_progress(1, total=1, message="Retrieved carts")
    return payload
```

### Test Update: Expected Tools Set

```python
# OLD (test_smoke.py lines 37-46):
expected = {
    # ... other tools ...
    "carts.list",
    "carts.create",
    "carts.get",
    "carts.delete",
    "cartEntries.list",
    "cartEntries.add",
    "cartEntries.get",
    "cartEntries.update",
    "cartEntries.patch",
    "cartEntries.delete",
}

# NEW:
expected = {
    # ... other tools ...
    "cart.get",
    "cart.create",
    "cart.add_item",
    "cart.update_item",
    "cart.delete",
    "cart.find_or_create",
    "cart.set_quantity",
    "cart.clear",
}
```

### Test Update: Tool Call Replacement

```python
# OLD (test_integration_cart_flow.py):
cart_result = await client.call_tool(
    "carts.create",
    {"base_site_id": base_site_id, "user_id": "anonymous"},
)

# NEW:
cart_result = await client.call_tool(
    "cart.create",
    {"base_site_id": base_site_id, "user_id": "anonymous"},
)
```

```python
# OLD:
entry_result = await client.call_tool(
    "cartEntries.add",
    {
        "base_site_id": base_site_id,
        "user_id": "anonymous",
        "cart_id": cart_guid,
        "entry": {"product": {"code": product_code}, "quantity": 1},
    },
)

# NEW:
entry_result = await client.call_tool(
    "cart.add_item",
    {
        "base_site_id": base_site_id,
        "user_id": "anonymous",
        "cart_id": cart_guid,
        "product_code": product_code,
        "quantity": 1,
    },
)
```

```python
# OLD:
update_result = await client.call_tool(
    "cartEntries.update",
    {
        "base_site_id": base_site_id,
        "user_id": "anonymous",
        "cart_id": cart_guid,
        "entry_number": entry_number_str,
        "entry": {"product": {"code": product_code}, "quantity": 3},
    },
)

# NEW:
update_result = await client.call_tool(
    "cart.update_item",
    {
        "base_site_id": base_site_id,
        "user_id": "anonymous",
        "cart_id": cart_guid,
        "entry_number": int(entry_number_str),
        "quantity": 3,
    },
)
```

```python
# OLD:
delete_entry_meta = await client.call_tool(
    "cartEntries.delete",
    {
        "base_site_id": base_site_id,
        "user_id": "anonymous",
        "cart_id": cart_guid,
        "entry_number": second_entry_number_str,
    },
)

# NEW:
delete_entry_meta = await client.call_tool(
    "cart.update_item",
    {
        "base_site_id": base_site_id,
        "user_id": "anonymous",
        "cart_id": cart_guid,
        "entry_number": int(second_entry_number_str),
        "quantity": 0,
    },
)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Low-level CRUD tools (carts.*, cartEntries.*) | Semantic tools (cart.*) | Phase 2-3 | Simpler API for AI agents |
| Manual cart lifecycle management | Auto-create in add_item/find_or_create | Phase 2 | Fewer API calls, better UX |
| Entry-level operations | Cart-level operations | Phase 3 | More intuitive for shopping metaphors |

**Deprecated/outdated:**
- `carts.list`: No replacement needed (rarely used, entries in cart.get)
- `carts.create`: Replaced by `cart.create`
- `carts.get`: Replaced by `cart.get`
- `carts.delete`: Replaced by `cart.delete`
- `cartEntries.list`: Data available in `cart.get`
- `cartEntries.add`: Replaced by `cart.add_item`
- `cartEntries.get`: Data available in `cart.get`
- `cartEntries.update`: Replaced by `cart.update_item`
- `cartEntries.patch`: Replaced by `cart.update_item`
- `cartEntries.delete`: Use `cart.update_item(..., quantity=0)`

## Open Questions

None. The cleanup scope is well-defined and all affected files have been identified.

## Sources

### Primary (HIGH confidence)

- **`app/tools/carts.py`** - Verified exact line numbers for old tools (21-247) and new tools (249-505)
- **`tests/test_smoke.py`** - Verified expected tools set (lines 22-47)
- **`tests/test_integration_cart_flow.py`** - Verified all old tool call sites

### Secondary (MEDIUM confidence)

- Phase 2-3 planning documents - Confirmed new tool implementations are complete

### Tertiary (LOW confidence)

- None - all findings from direct code inspection

## Metadata

**Confidence breakdown:**
- Tool locations: HIGH - Directly verified in source code
- Test references: HIGH - Directly verified in test files
- Removal strategy: HIGH - Standard practice for deprecation
- Test migration: HIGH - Direct mapping from old to new tools

**Research date:** 2026-01-23
**Valid until:** 2026-02-23 (stable phase, unlikely to change)
