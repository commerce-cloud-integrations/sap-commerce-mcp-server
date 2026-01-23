# Codebase Structure

**Analysis Date:** 2025-01-23

## Directory Layout

```
sap-commerce-mcp-server/
├── app/                    # Main application package
│   ├── __init__.py         # Package marker
│   ├── server.py           # FastMCP server entry point
│   ├── settings.py         # Pydantic settings configuration
│   ├── models.py           # Shared type aliases
│   ├── utils.py            # Helper functions and OccApiError
│   ├── occ_client/         # OCC API HTTP client
│   │   ├── __init__.py     # Composite client + singleton
│   │   ├── base.py         # Base HTTP client with retry/auth
│   │   ├── asm.py          # ASM endpoint mixin
│   │   ├── basesites.py    # Base sites mixin
│   │   ├── carts.py        # Cart operations mixin
│   │   ├── catalogs.py     # Catalog endpoints mixin
│   │   ├── categories.py   # Category search mixin
│   │   ├── products.py     # Product endpoints mixin
│   │   └── stores.py       # Store locator mixin
│   └── tools/              # MCP tool definitions
│       ├── __init__.py     # register_all() aggregator
│       ├── common.py       # Shared tool helpers
│       ├── asm.py          # ASM tools
│       ├── basesites.py    # Base sites tools
│       ├── carts.py        # Cart and entry tools
│       ├── catalogs.py     # Catalog tools
│       ├── categories.py   # Category tools
│       ├── products.py     # Product tools
│       └── stores.py       # Store tools
├── tests/                  # Test suite
│   ├── __init__.py         # Package marker
│   ├── integration_utils.py # Shared test helpers
│   ├── test_smoke.py       # Basic smoke tests
│   ├── test_integration_live.py      # Discovery flow tests
│   └── test_integration_cart_flow.py # Cart lifecycle tests
├── docs/                   # Documentation (expected)
│   └── api-docs.json       # OCC OpenAPI spec (referenced)
├── .env.example            # Environment variable template
├── pyproject.toml          # Project metadata and deps
├── uv.lock                 # Dependency lockfile
├── Dockerfile              # Container build
├── docker-compose.yml      # Container orchestration
├── README.md               # Project overview
├── CLAUDE.md               # Claude Code instructions
├── AGENTS.md               # Agent-specific docs
└── DESIGN.md               # Design documentation
```

## Directory Purposes

**`app/`:**
- Purpose: Main application code
- Contains: Server, settings, client, tools
- Key files: `server.py` (entry), `settings.py` (config)

**`app/occ_client/`:**
- Purpose: HTTP client for SAP Commerce OCC APIs
- Contains: Base client class and domain-specific mixins
- Key files: `base.py` (HTTP logic), `__init__.py` (composite client)

**`app/tools/`:**
- Purpose: MCP tool implementations
- Contains: Tool functions organized by OCC domain
- Key files: `__init__.py` (registration), `common.py` (shared helpers)

**`tests/`:**
- Purpose: Automated test suite
- Contains: Smoke tests and integration tests
- Key files: `integration_utils.py` (test helpers)

## Key File Locations

**Entry Points:**
- `app/server.py`: MCP server initialization and transports
- `app/__main__.py`: Not present (use `python -m app.server`)

**Configuration:**
- `app/settings.py`: Pydantic Settings class with env var loading
- `.env.example`: Template for required environment variables
- `pyproject.toml`: Dependencies, Python version, project metadata

**Core Logic:**
- `app/occ_client/base.py`: HTTP client, retry, OAuth token management
- `app/occ_client/__init__.py`: OccClient composite class and singleton
- `app/tools/common.py`: Shared error handling for all tools

**Testing:**
- `tests/test_smoke.py`: Registration and basic health tests
- `tests/test_integration_live.py`: End-to-end discovery flows
- `tests/test_integration_cart_flow.py`: Cart CRUD lifecycle tests
- `tests/integration_utils.py`: `structured()` helper, context gatherer

**Shared Types:**
- `app/models.py`: `JsonObject` and `JsonValue` type aliases
- `app/utils.py`: `OccApiError`, `clean_params()`, `coalesce_fields()`

## Naming Conventions

**Files:**
- `snake_case.py` for all Python modules
- Domain-based naming: `products.py`, `carts.py`, `catalogs.py`
- Parallel structure: `app/occ_client/{domain}.py` mirrors `app/tools/{domain}.py`

**Directories:**
- `snake_case` for Python packages
- `occ_client` (underscore) not `occ-client` (dash)

**Classes:**
- `PascalCase`: `OccClient`, `OccClientBase`, `ProductsMixin`
- Suffix pattern: `{Domain}Mixin` for client mixins

**Functions:**
- `snake_case` for all functions
- Tool names: `domain.action` (e.g., `products.get`, `carts.create`)
- Client methods: `get_{resource}`, `create_{resource}`, `delete_{resource}`

**Variables:**
- `snake_case` for variables and parameters
- Module-level singletons: `settings`, `occ_client`, `mcp`

## Where to Add New Code

**New OCC Domain (e.g., orders, payments):**
1. Create mixin: `app/occ_client/{domain}.py`
   - Class `{Domain}Mixin` with async methods
   - Use `self: SupportsOccHttp` type hint
2. Add to composite: `app/occ_client/__init__.py`
   - Import mixin
   - Add to `OccClient` inheritance list
3. Create tools: `app/tools/{domain}.py`
   - `register(server: FastMCP)` function
   - Tool functions with `@server.tool()` decorator
4. Register tools: `app/tools/__init__.py`
   - Import and call `register_{domain}_tools(server)`
5. Add tests: `tests/test_integration_{domain}.py`

**New Tool for Existing Domain:**
1. Add client method in `app/occ_client/{domain}.py`
2. Add tool function inside `register()` in `app/tools/{domain}.py`
3. Update expected tools in `tests/test_smoke.py` if needed
4. Add integration test case

**New Utility Function:**
- Shared across tools: `app/utils.py`
- OCC client specific: `app/occ_client/base.py`
- Test specific: `tests/integration_utils.py`

**New Configuration Option:**
1. Add field to `Settings` class in `app/settings.py`
2. Add env var alias via `Field(alias="ENV_VAR_NAME")`
3. Update `.env.example` with example value
4. Document in `README.md` or `CLAUDE.md`

## Special Directories

**`.planning/`:**
- Purpose: GSD planning and codebase analysis documents
- Generated: By GSD commands
- Committed: Yes (planning artifacts)

**`.claude/`:**
- Purpose: Claude Code configuration
- Generated: By Claude Code
- Committed: Yes

**`docs/`:**
- Purpose: API documentation and specs
- Generated: No (maintained manually or from external source)
- Committed: Yes
- Note: `api-docs.json` referenced by server but directory not present in current snapshot

**`__pycache__/`:**
- Purpose: Python bytecode cache
- Generated: Yes (by Python)
- Committed: No (in .gitignore)

**`.venv/`:**
- Purpose: Virtual environment
- Generated: Yes (by uv/pip)
- Committed: No

---

*Structure analysis: 2025-01-23*
