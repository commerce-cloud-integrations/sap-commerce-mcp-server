# Phase 1: Smart Defaults - Research

**Researched:** 2026-01-23
**Domain:** Pydantic Settings + SAP Commerce OCC API
**Confidence:** HIGH

## Summary

This phase involves adding sensible defaults to the MCP server's settings layer to reduce the number of required parameters for cart operations. The research confirms:

1. **Pydantic BaseSettings pattern** - The existing `app/settings.py` uses `pydantic-settings>=2.2.1` with a well-established pattern using `Field(alias="ENV_VAR_NAME")` and `validation_alias` for environment variable mapping. Adding new settings fields follows this exact pattern.

2. **SAP Commerce OCC "current" cart** - SAP Commerce OCC API supports a special `current` cart identifier that represents the last modified cart for a user. According to official SAP documentation, the cart identifier can be:
   - `${code}` - Code of the non-anonymous cart (registered users only)
   - `${guid}` - Globally Unique Identifier for anonymous carts
   - `current` - Represents the last modified cart of the specified user

3. **Scope of changes** - The changes are localized to:
   - `app/settings.py` - Add two new fields
   - `app/tools/carts.py` - Update tool parameter defaults
   - `.env.example` - Document the new environment variable

**Primary recommendation:** Add `DEFAULT_BASE_SITE_ID` and `DEFAULT_USER_ID` to settings following the existing Pydantic BaseSettings pattern, then update cart tools to use these defaults where appropriate. For `cart_id`, default to `"current"` which is a valid OCC endpoint identifier.

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pydantic-settings | >=2.2.1 | Settings management from environment variables | Official Pydantic settings library with BaseSettings pattern |
| pydantic | >=2.6.0 | Data validation and Field definitions | Core validation library used throughout project |

### Existing Pattern (from `app/settings.py`)

```python
# The established pattern for adding settings with env var support:
occ_base_url: AnyHttpUrl = Field(
    DEFAULT_OCC_BASE_URL,
    alias="OCC_BASE_URL",
    validation_alias="OCC_BASE_URL",
)
occ_timeout_seconds: int = Field(30, alias="OCC_TIMEOUT_SECONDS", ge=1)
```

**Key observations:**
- Uses `Field(default, alias="ENV_VAR")` pattern
- For string fields, uses both `alias` and `validation_alias` (redundant but established)
- For new fields, follow this exact pattern for consistency

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Field(default, alias=...) | Field(default, validation_alias=...) | Both work; existing code uses both - follow pattern |

## Architecture Patterns

### Settings Pattern

**What:** Pydantic BaseSettings with environment variable loading via dotenv
**When to use:** All configuration values that can be overridden via environment

**Example (existing pattern):**
```python
# Source: app/settings.py
from pydantic import AnyHttpUrl, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    occ_base_url: AnyHttpUrl = Field(
        DEFAULT_OCC_BASE_URL,
        alias="OCC_BASE_URL",
        validation_alias="OCC_BASE_URL",
    )
    occ_timeout_seconds: int = Field(30, alias="OCC_TIMEOUT_SECONDS", ge=1)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.model_validate({})

settings = get_settings()
```

### Tool Parameter Default Pattern

**What:** FastMCP tool functions use Pydantic Field annotations with Annotated types

**Example (current cart tools):**
```python
# Source: app/tools/carts.py
from typing import Annotated
from pydantic import Field

@server.tool("carts.get", description="Fetch a cart by ID.")
async def carts_get(
    ctx: Context,
    base_site_id: Annotated[str, Field(description="Base site identifier.")],
    cart_id: Annotated[str, Field(description="Cart identifier.")],
    user_id: Annotated[str, Field(description="User identifier.")] = "anonymous",
    fields: Annotated[str | None, Field(description="Fields selector.")] = None,
) -> JsonObject:
    ...
```

**Pattern for adding defaults:**
```python
# After changes - base_site_id and cart_id will have defaults
base_site_id: Annotated[str, Field(description="Base site identifier.")] = ...  # from settings
cart_id: Annotated[str, Field(description="Cart identifier.")] = "current"
```

### Anti-Patterns to Avoid

- **Hardcoding defaults in tools instead of settings:** Don't put `"apparel-uk"` directly as a default value in tool functions. Use the settings layer so it's configurable via environment.

- **Using validation_alias without alias:** The existing code uses both. For consistency with the codebase, continue using both `alias` and `validation_alias` even though they may be redundant.

- **Forgetting to update .env.example:** Always document new environment variables in `.env.example` for users.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Settings from environment | Custom os.getenv() calls | Pydantic BaseSettings | Handles type validation, dotenv loading, defaults, empty string handling |
| Parameter defaults at tool level only | Scattered defaults | Centralized settings | Single source of truth, configurable per environment |

## Common Pitfalls

### Pitfall 1: Empty String Environment Variables

**What goes wrong:** If `DEFAULT_BASE_SITE_ID=""` is set in .env, Pydantic by default uses the empty string instead of the default value.

**Why it happens:** Pydantic BaseSettings parses environment variables verbatim, including empty values.

**How to avoid:**
```python
# Option 1: Add field validator for empty strings (like existing OAuth fields)
@field_validator("default_base_site_id", mode="before")
@classmethod
def _empty_string_to_none(cls, value: Any) -> Any:
    if isinstance(value, str) and not value.strip():
        return None  # or return the default
    return value

# Option 2: Set env_ignore_empty in model_config
model_config = SettingsConfigDict(
    env_file=".env",
    env_file_encoding="utf-8",
    extra="ignore",
    env_ignore_empty=True  # <- Add this
)
```

**Warning signs:** Tools using defaults fail with "empty string not allowed" errors.

### Pitfall 2: "current" Cart Not Working for Anonymous Users

**What goes wrong:** The `/users/anonymous/carts/current` endpoint may return 404 or error if no current cart exists.

**Why it happens:** The `current` cart identifier returns the last modified cart. If no cart exists for the anonymous user, the endpoint may fail.

**How to avoid:** Document that `cart_id="current"` is a convenience default. Users should call `carts.create` first to establish a cart.

**Warning signs:** Tool errors like "Cart not found" when using default cart_id.

### Pitfall 3: Settings Cache Not Refreshing

**What goes wrong:** After adding new settings fields, tests or runtime may not see new values.

**Why it happens:** The `get_settings()` function uses `@lru_cache(maxsize=1)` which caches the first settings instance.

**How to avoid:** The cache is per-process. When testing or developing, be aware that changing environment variables won't affect already-loaded settings. For most cases this is fine (settings load once at startup).

**Warning signs:** Tests failing because they see old default values.

## Code Examples

### Adding New Settings Fields

```python
# Source: Based on app/settings.py pattern
from pydantic import Field

# Add at module level (with other constants)
DEFAULT_BASE_SITE_ID = "apparel-uk"
DEFAULT_USER_ID = "anonymous"

# Add to Settings class
class Settings(BaseSettings):
    # ... existing fields ...

    default_base_site_id: str = Field(
        DEFAULT_BASE_SITE_ID,
        alias="DEFAULT_BASE_SITE_ID",
        validation_alias="DEFAULT_BASE_SITE_ID",
        min_length=1,
        description="Default base site ID for OCC operations.",
    )
    default_user_id: str = Field(
        DEFAULT_USER_ID,
        alias="DEFAULT_USER_ID",
        validation_alias="DEFAULT_USER_ID",
        min_length=1,
        description="Default user ID for OCC operations.",
    )

    # Update model_config if using env_ignore_empty
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        env_ignore_empty=True,  # Consider adding this
    )
```

### Using Settings Defaults in Tools

```python
# Source: Pattern for app/tools/carts.py
from app.settings import settings

@server.tool("carts.get", description="Fetch a cart by ID.")
async def carts_get(
    ctx: Context,
    base_site_id: Annotated[str, Field(description="Base site identifier.")] = settings.default_base_site_id,
    cart_id: Annotated[str, Field(description="Cart identifier.")] = "current",
    fields: Annotated[str | None, Field(description="Fields selector.")] = None,
    user_id: Annotated[str, Field(description="User identifier.")] = settings.default_user_id,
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

### Environment Variable Documentation

```bash
# Source: .env.example pattern
# Add to .env.example
DEFAULT_BASE_SITE_ID=apparel-uk
DEFAULT_USER_ID=anonymous
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Hardcoded defaults in tool functions | Centralized settings with env var override | This project follows this from start | Single source of truth for configuration |

**Pydantic v2 Settings (current):**
- Uses `BaseSettings` from `pydantic-settings` package
- `validation_alias` for environment variable names
- `SettingsConfigDict` for configuration
- Built-in dotenv support via `python-dotenv`

**Deprecated/outdated:**
- `pydantic.BaseSettings` (v1): Moved to separate `pydantic-settings` package in v2

## Open Questions

1. **Should env_ignore_empty be enabled?**
   - What we know: Existing settings don't use `env_ignore_empty`
   - What's unclear: Whether empty env vars should fall back to defaults
   - Recommendation: Keep current behavior (no `env_ignore_empty`) for consistency, add field validators for new settings if needed

2. **Should all cart tools default cart_id to "current"?**
   - What we know: OCC API supports `current` as a cart identifier
   - What's unclear: Whether `carts.list`, `carts.create`, etc. should use this default
   - Recommendation: Only tools that operate on a specific cart (get, delete, entries.*) should default to `"current"`. Tools like `carts.list` and `carts.create` don't need cart_id defaults.

## Sources

### Primary (HIGH confidence)
- [Pydantic Settings Management Documentation](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) - Official documentation for BaseSettings patterns, Field aliases, env_ignore_empty
- [SAP Commerce OCC API Calls Reference](https://help.sap.com/docs/SAP_COMMERCE_CLOUD_PUBLIC_CLOUD/3476714bba0b4cb9b3eb58c270e44439/8b718fba8669101486bb9b02be7b9a7e.html) - Documents cart identifier options including `current`
- [OCC API Calls for Anonymous Users](https://help.sap.com/docs/SAP_COMMERCE_CLOUD_PUBLIC_CLOUD/8684f95315e24f52a22f3d9d16ef3af3/69fd037d06e34149863667df79d8ce8e.html) - Anonymous user cart behavior

### Secondary (MEDIUM confidence)
- [SAP Community: Cart OCC URL](https://community.sap.com/t5/crm-and-cx-q-a/cart-occ-url/qaq-p/12079017) - Community discussion confirming GUID usage for anonymous carts
- [SAP Community: OCC V2 Cart Creation](https://community.sap.com/t5/crm-and-cx-q-a/occ-v2-cart-creation-adding-products-then-navigate-to-cart/qaq-p/11981322) - Workflow examples

### Tertiary (LOW confidence)
- WebSearch results mentioning `current` cart endpoint - Multiple sources agree but official documentation is primary

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - Pydantic Settings is well-documented and project already uses it
- Architecture: HIGH - Existing codebase patterns are clear and consistent
- OCC "current" cart: HIGH - Official SAP documentation confirms this is a valid cart identifier
- Pitfalls: MEDIUM - env_ignore_empty behavior verified, but anonymous "current" cart edge cases may need runtime testing

**Research date:** 2026-01-23
**Valid until:** 90 days (Pydantic Settings is stable; SAP OCC API is stable)
