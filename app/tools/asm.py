"""FastMCP tools for Assisted Service Module (ASM) endpoints."""

from __future__ import annotations

from typing import Annotated, Any

from fastmcp import Context, FastMCP
from fastmcp.exceptions import ToolError
from pydantic import Field

from app.models import JsonObject
from app.occ_client.manager import occ_client_manager
from app.settings import settings
from app.utils import OccApiError

from .common import audit_event, handle_occ_error, require_auth


def register(server: FastMCP) -> None:
    """Register ASM-related tools on the server."""

    def _get_state_value(ctx: Context, key: str) -> Any | None:
        state = getattr(ctx, "state", None)
        if state is None:
            return None
        if isinstance(state, dict):
            return state.get(key)
        return getattr(state, key, None)

    def _set_state_value(ctx: Context, key: str, value: Any) -> None:
        state = getattr(ctx, "state", None)
        if state is None:
            return
        try:
            if isinstance(state, dict):
                state[key] = value
            else:
                setattr(state, key, value)
        except Exception:
            return

    def _cart_key(base_site_id: str, user_id: str) -> str:
        return f"{base_site_id}:{user_id}"

    def _get_cart_ids(ctx: Context) -> dict[str, str]:
        cart_ids = _get_state_value(ctx, "cart_ids")
        if isinstance(cart_ids, dict):
            return cart_ids
        return {}

    def _store_cart_id(ctx: Context, base_site_id: str, user_id: str, cart_id: str) -> None:
        cart_ids = _get_cart_ids(ctx)
        cart_ids[_cart_key(base_site_id, user_id)] = cart_id
        _set_state_value(ctx, "cart_ids", cart_ids)

    def _lookup_cart_id(ctx: Context, base_site_id: str, user_id: str) -> str | None:
        cart_ids = _get_state_value(ctx, "cart_ids")
        if isinstance(cart_ids, dict):
            return cart_ids.get(_cart_key(base_site_id, user_id))
        return None

    @server.tool(
        "asm.customer360",
        description="Retrieve Customer 360 data for a specific user.",
    )
    async def asm_customer360(
        ctx: Context,
        base_site_id: Annotated[
            str,
            Field(description="OCC base site identifier.", min_length=1, examples=["powertools-spa"]),
        ],
        user_id: Annotated[
            str,
            Field(description="User identifier for which to fetch Customer 360 data."),
        ],
        query: Annotated[
            dict[str, Any],
            Field(description="Customer 360 request payload (see ASM schema)."),
        ],
    ) -> JsonObject:
        await require_auth(ctx, "asm.customer360")
        await ctx.report_progress(0, total=1, message="Requesting Customer 360 data")
        client = occ_client_manager.get(ctx)
        try:
            payload = await client.get_customer360(base_site_id, user_id, query)
        except OccApiError as error:
            await handle_occ_error(ctx, "asm.customer360", error)
        await ctx.report_progress(1, total=1, message="Retrieved Customer 360 data")
        await audit_event(ctx, "asm.customer360", {"base_site_id": base_site_id, "user_id": user_id})
        return payload

    @server.tool(
        "asm.customers.create",
        description="Create a customer account via ASM.",
    )
    async def asm_customers_create(
        ctx: Context,
        base_site: Annotated[
            str,
            Field(description="Base site identifier used for the new customer."),
        ],
        customer: Annotated[
            dict[str, Any],
            Field(description="Customer registration payload."),
        ],
    ) -> JsonObject:
        await require_auth(ctx, "asm.customers.create")
        await ctx.report_progress(0, total=1, message="Creating ASM customer")
        client = occ_client_manager.get(ctx)
        try:
            payload = await client.create_customer(base_site, customer)
        except OccApiError as error:
            await handle_occ_error(ctx, "asm.customers.create", error)
        await ctx.report_progress(1, total=1, message="Customer created")
        await audit_event(ctx, "asm.customers.create", {"base_site": base_site})
        return payload

    @server.tool(
        "asm.customers.search",
        description="Search for customers with pagination support.",
    )
    async def asm_customers_search(
        ctx: Context,
        base_site: Annotated[
            str,
            Field(description="Base site identifier used for the search."),
        ],
        page: Annotated[
            int | None,
            Field(description="Optional page number (0-indexed).", ge=0),
        ] = None,
        page_size: Annotated[
            int | None,
            Field(description="Optional page size."),
        ] = None,
        sort: Annotated[
            str | None,
            Field(description="Optional sort code supported by ASM."),
        ] = None,
        filters: Annotated[
            dict[str, Any] | None,
            Field(description="Optional search payload (CustomerSearchInput)."),
        ] = None,
    ) -> JsonObject:
        await require_auth(ctx, "asm.customers.search")
        await ctx.report_progress(0, total=1, message="Searching ASM customers")
        client = occ_client_manager.get(ctx)
        try:
            payload = await client.search_customers(
                base_site,
                page=page,
                page_size=page_size,
                sort=sort,
                payload=filters,
            )
        except OccApiError as error:
            await handle_occ_error(ctx, "asm.customers.search", error)
        await ctx.report_progress(1, total=1, message="Retrieved ASM customers")
        await audit_event(ctx, "asm.customers.search", {"base_site": base_site})
        return payload

    @server.tool(
        "asm.customers.suggest",
        description="Retrieve autocomplete customer suggestions.",
    )
    async def asm_customers_suggest(
        ctx: Context,
        base_site: Annotated[
            str,
            Field(description="Base site identifier used for suggestions."),
        ],
        query: Annotated[
            dict[str, Any],
            Field(description="Suggestion request payload (CustomerSuggestionsInput)."),
        ],
    ) -> JsonObject:
        await require_auth(ctx, "asm.customers.suggest")
        await ctx.report_progress(0, total=1, message="Fetching ASM customer suggestions")
        client = occ_client_manager.get(ctx)
        try:
            payload = await client.suggest_customers(base_site, query)
        except OccApiError as error:
            await handle_occ_error(ctx, "asm.customers.suggest", error)
        await ctx.report_progress(1, total=1, message="Retrieved ASM suggestions")
        await audit_event(ctx, "asm.customers.suggest", {"base_site": base_site})
        return payload

    @server.tool(
        "asm.cart.bind",
        description="Bind an anonymous cart to a customer via ASM.",
    )
    async def asm_cart_bind(
        ctx: Context,
        base_site_id: Annotated[
            str,
            Field(description="Base site identifier used for the cart binding."),
        ],
        customer_id: Annotated[
            str,
            Field(description="Customer identifier to bind the cart to."),
        ],
        cart_id: Annotated[
            str | None,
            Field(description="Cart GUID to bind (defaults to current anonymous cart)."),
        ] = None,
        user_id: Annotated[
            str,
            Field(description="User identifier associated with the cart (defaults to anonymous)."),
        ] = settings.default_user_id,
    ) -> JsonObject:
        await require_auth(ctx, "asm.cart.bind")
        await ctx.report_progress(0, total=1, message="Binding cart to customer")
        client = occ_client_manager.get(ctx)
        resolved_cart_id = cart_id or _lookup_cart_id(ctx, base_site_id, user_id)
        if not resolved_cart_id:
            raise ToolError("No cart id available to bind; create a cart first or pass cart_id.")
        try:
            payload = await client.bind_cart(base_site_id, resolved_cart_id, customer_id)
        except OccApiError as error:
            await handle_occ_error(ctx, "asm.cart.bind", error)
        _set_state_value(ctx, "impersonated_customer_id", customer_id)
        _set_state_value(ctx, "impersonated_cart_id", resolved_cart_id)
        _set_state_value(ctx, "impersonated_base_site_id", base_site_id)
        _store_cart_id(ctx, base_site_id, customer_id, resolved_cart_id)
        await ctx.report_progress(1, total=1, message="Cart bound to customer")
        await audit_event(
            ctx,
            "asm.cart.bind",
            {"base_site_id": base_site_id, "customer_id": customer_id, "cart_id": resolved_cart_id},
        )
        return payload

    @server.tool(
        "asm.session.end",
        description="Clear the current ASM impersonation session for this MCP context.",
    )
    async def asm_session_end(
        ctx: Context,
    ) -> JsonObject:
        await require_auth(ctx, "asm.session.end")
        await ctx.report_progress(0, total=1, message="Ending ASM session")
        customer_id = _get_state_value(ctx, "impersonated_customer_id")
        cart_id = _get_state_value(ctx, "impersonated_cart_id")
        base_site_id = _get_state_value(ctx, "impersonated_base_site_id")
        if customer_id:
            _set_state_value(ctx, "impersonated_customer_id", None)
        if cart_id:
            _set_state_value(ctx, "impersonated_cart_id", None)
        if base_site_id:
            _set_state_value(ctx, "impersonated_base_site_id", None)
        await ctx.report_progress(1, total=1, message="ASM session ended")
        await audit_event(
            ctx,
            "asm.session.end",
            {"customer_id": customer_id, "cart_id": cart_id, "base_site_id": base_site_id},
        )
        return {
            "ended": bool(customer_id or cart_id),
            "customer_id": customer_id,
            "cart_id": cart_id,
            "base_site_id": base_site_id,
        }
