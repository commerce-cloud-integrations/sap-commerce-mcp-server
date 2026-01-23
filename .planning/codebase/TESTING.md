# Testing Patterns

**Analysis Date:** 2026-01-23

## Test Framework

**Runner:**
- pytest (>=8.1.0)
- pytest-asyncio (>=0.23.0)
- No explicit config file detected (uses pytest defaults)

**Assertion Library:**
- Built-in pytest assertions with `assert` statements

**Run Commands:**
```bash
pytest -q                                    # Full suite (unit + smoke + integration)
pytest tests/test_smoke.py -s                # Smoke tests only
pytest tests/test_integration_live.py -s     # Discovery flow integration tests
pytest tests/test_integration_cart_flow.py -s # Cart lifecycle integration tests
```

## Test File Organization

**Location:**
- Separate `tests/` directory at project root
- Not co-located with source code

**Naming:**
- `test_*.py` prefix for test modules
- Descriptive suffixes: `test_smoke.py`, `test_integration_live.py`, `test_integration_cart_flow.py`

**Structure:**
```
tests/
├── __init__.py
├── integration_utils.py       # Shared test helpers
├── test_smoke.py              # Quick validation tests
├── test_integration_live.py   # Discovery endpoint tests
└── test_integration_cart_flow.py  # Cart lifecycle tests
```

## Test Structure

**Suite Organization:**
```python
"""Live integration test covering discovery and product flows."""

from __future__ import annotations

import pytest
from fastmcp.client import Client

from app.server import mcp
from .integration_utils import (
    TARGET_BASE_SITE,
    gather_product_context,
    reset_occ_client,
    structured,
)


@pytest.mark.asyncio
async def test_mcp_live_discovery_flow() -> None:
    """Exercise the discovery endpoints against the live OCC service."""

    reset_occ_client()
    client = Client(mcp)

    try:
        async with client:
            # Test logic here
            ...
    finally:
        await client.close()
```

**Patterns:**
- Module-level docstring describing test purpose
- Future annotations import at top
- Explicit imports from test utilities
- Function-level docstrings for each test
- try/finally for resource cleanup

## Async Testing

**Decorator required:**
```python
@pytest.mark.asyncio
async def test_cart_lifecycle_flow() -> None:
    ...
```

**Client lifecycle pattern:**
```python
reset_occ_client()
client = Client(mcp)

try:
    async with client:
        result = await client.call_tool("products.get", {...})
        ...
finally:
    await client.close()
```

## Smoke Tests

**Location:** `tests/test_smoke.py`

**Purpose:** Quick validation that basic setup is correct

**Patterns:**
```python
def test_docs_path_exists() -> None:
    """Ensure the OCC OpenAPI specification file is present."""
    assert DOCS_PATH.exists(), f"Expected OCC spec at {DOCS_PATH}"


def test_tools_registered() -> None:
    """Validate that required tools are registered on the FastMCP server."""
    tool_names = set(asyncio.run(mcp.get_tools()).keys())
    expected = {
        "basesites.list",
        "catalogs.list",
        "products.get",
        # ...full list
    }
    missing = expected - tool_names
    assert not missing, f"Missing tool registrations: {sorted(missing)}"
```

**Live endpoint smoke test:**
```python
@pytest.mark.asyncio
@pytest.mark.skipif(not settings.accepts_json, reason="Smoke test expects JSON responses")
async def test_live_basesites_request() -> None:
    """Hit the live OCC endpoint and ensure base sites are returned."""
    client = OccClient()
    try:
        payload = await client.get_basesites(fields=None)
    finally:
        await client.aclose()
    assert isinstance(payload, dict), "Expected OCC payload to be a JSON object"
    assert "baseSites" in payload, "OCC response missing 'baseSites'"
```

## Integration Tests

**Location:** `tests/test_integration_live.py`, `tests/test_integration_cart_flow.py`

**Characteristics:**
- Require network access to live OCC endpoints
- Use FastMCP Client to call tools
- Test real API responses
- Print progress for debugging with `-s` flag

**Discovery flow test pattern:**
```python
@pytest.mark.asyncio
async def test_mcp_live_discovery_flow() -> None:
    reset_occ_client()
    client = Client(mcp)

    try:
        async with client:
            context = await gather_product_context(client, TARGET_BASE_SITE)

            # Verify base site
            base_site = context["base_site"]
            base_site_id = base_site["uid"]
            print(f"Selected base site: {base_site_id}")

            # Call tools and verify responses
            product_detail = await client.call_tool(
                "products.get",
                {"base_site_id": base_site_id, "product_code": product_code},
            )
            product_payload = structured(product_detail)
            assert product_payload.get("code") == product_code
    finally:
        await client.close()
```

**Cart lifecycle test pattern:**
```python
@pytest.mark.asyncio
async def test_cart_lifecycle_flow() -> None:
    reset_occ_client()
    client = Client(mcp)

    try:
        async with client:
            # Find working base site
            for site_uid in candidate_sites:
                try:
                    context = await gather_product_context(client, site_uid)
                    # Probe cart creation
                    ...
                except Exception:
                    continue

            if context is None:
                pytest.skip("No base site allowed cart modifications")

            # Full cart lifecycle: create -> add entries -> update -> delete
            cart_result = await client.call_tool("carts.create", {...})
            ...
    finally:
        await client.close()
```

## Test Utilities

**Location:** `tests/integration_utils.py`

**Key helpers:**

```python
TARGET_BASE_SITE = "apparel-uk"


def structured(result: CallToolResult) -> Dict[str, Any]:
    """Return the structured content from a tool result, defaulting to an empty dict."""
    if result.structured_content is not None:
        return result.structured_content
    return {}


def reset_occ_client() -> None:
    """Reinitialize the global OCC client to ensure a fresh HTTP session."""
    occ_module.occ_client = OccClient()


async def gather_product_context(
    client,
    base_site_id: str = TARGET_BASE_SITE,
    *,
    store_query: str = "New York",
    product_page_size: int = 5,
) -> Dict[str, Any]:
    """Collect commonly used data for discovery/cart flows."""
    # Returns dict with base_site, catalog_entry, products, etc.
    ...


async def list_base_site_ids(client) -> List[str]:
    """Return all base site identifiers available from the OCC endpoint."""
    ...
```

## Assertions

**Use descriptive failure messages:**
```python
assert not missing, f"Missing tool registrations: {sorted(missing)}"
assert "baseSites" in payload, "OCC response missing 'baseSites'"
assert product_payload.get("code") == product_code, "Product detail call should echo product code"
```

**Type checking in assertions:**
```python
assert isinstance(payload, dict), "Expected OCC payload to be a JSON object"
```

**Status code assertions:**
```python
assert status_code in {200, 204}, "Expected successful deletion of entry"
```

## Skip Conditions

**Conditional skips:**
```python
@pytest.mark.skipif(not settings.accepts_json, reason="Smoke test expects JSON responses")
async def test_live_basesites_request() -> None:
    ...
```

**Runtime skips:**
```python
if context is None or base_site_id is None:
    pytest.skip("No base site allowed cart modifications for anonymous user")

try:
    entry_result = await client.call_tool("cartEntries.add", {...})
except ToolError as exc:
    pytest.skip(f"Cart entry operations not permitted in this environment: {exc}")
```

## Error Testing

**Pattern for expected errors:**
```python
from fastmcp.exceptions import ToolError

try:
    await client.call_tool("cartEntries.add", {...})
except ToolError:
    continue  # Try next site
```

**Cleanup in finally blocks:**
```python
try:
    cart_probe = await client.call_tool("carts.create", {...})
    ...
except ToolError:
    continue
finally:
    if "probe_cart_guid" in locals():
        try:
            await client.call_tool("carts.delete", {...})
        except Exception:
            pass
```

## Coverage

**Requirements:** None enforced

**View Coverage:**
```bash
pytest --cov=app --cov-report=term-missing  # If pytest-cov is installed
```

Note: pytest-cov is not in current dependencies.

## Test Types

**Smoke Tests (`tests/test_smoke.py`):**
- Quick validation tests
- Check file existence, tool registration
- Minimal live API calls
- Run with: `pytest tests/test_smoke.py`

**Integration Tests (`tests/test_integration_*.py`):**
- Full end-to-end flows
- Require network access
- Test against live OCC endpoints
- Run with: `pytest tests/test_integration_live.py -s`

**Unit Tests:**
- Not present in current codebase
- Mocking not currently used

**E2E Tests:**
- Integration tests serve as E2E tests
- Use FastMCP Client to simulate MCP client behavior

## Debug Output

**Print statements for test progress:**
```python
print(f"Selected base site: {base_site_id} ({base_site.get('name')})")
print(f"Created cart: code={cart_code}, guid={cart_guid}")
print(f"Final cart items: {total_items}")
```

**Run with `-s` flag to see output:**
```bash
pytest tests/test_integration_cart_flow.py -s
```

## Common Test Patterns

**Tool invocation:**
```python
result = await client.call_tool(
    "products.get",
    {
        "base_site_id": base_site_id,
        "product_code": product_code,
    },
)
payload = structured(result)
```

**Chained assertions:**
```python
assert cart_guid, "Expected cart GUID in create response"
assert entry_number is not None, "Expected entry number from add response"
```

**Defensive integer parsing:**
```python
total_items = final_cart_data.get("totalItems")
if total_items is not None:
    try:
        total_items = int(total_items)
    except (TypeError, ValueError):
        pass
```

---

*Testing analysis: 2026-01-23*
