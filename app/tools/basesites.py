"""Tools related to OCC base site discovery."""

from __future__ import annotations

from typing import Annotated

from fastmcp import Context, FastMCP
from pydantic import Field

from app.models import JsonObject
from app.occ_client.manager import occ_client_manager
from app.utils import OccApiError
from .common import audit_event, handle_occ_error, require_auth


def register(server: FastMCP) -> None:
    """Register base site tools with the FastMCP server."""

    @server.resource(
        "resource://occ/basesites/{fields}",
        name="occ/basesites",
        description="List OCC base sites using the configured base URL.",
    )
    async def basesites_resource(
        ctx: Context,
        fields: Annotated[
            str | None,
            Field(
                description="Override the fields query parameter (defaults to OCC_DEFAULT_FIELDS).",
                examples=["DEFAULT"],
            ),
        ] = None,
    ) -> JsonObject:
        await require_auth(ctx, "basesites.list")
        client = occ_client_manager.get(ctx)
        payload = await client.get_basesites(fields)
        await audit_event(ctx, "basesites.list")
        return payload

    @server.tool("basesites.list", description="List OCC base sites using the configured base URL.")
    async def basesites_list(
        ctx: Context,
        fields: Annotated[
            str | None,
            Field(
                description="Override the fields query parameter (defaults to OCC_DEFAULT_FIELDS).",
                examples=["DEFAULT"],
            ),
        ] = None,
    ) -> JsonObject:
        await require_auth(ctx, "basesites.list")
        await ctx.report_progress(0, total=1, message="Fetching base sites")
        client = occ_client_manager.get(ctx)
        try:
            payload = await client.get_basesites(fields)
        except OccApiError as error:
            await handle_occ_error(ctx, "basesites.list", error)
        await ctx.report_progress(1, total=1, message="Retrieved base sites")
        await audit_event(ctx, "basesites.list")
        return payload
