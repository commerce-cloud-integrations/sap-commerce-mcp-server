"""Tools related to OCC base site discovery."""

from __future__ import annotations

from typing import Annotated

from fastmcp import Context, FastMCP
from pydantic import Field

from app.models import JsonObject
from app.occ_client.manager import occ_client_manager
from app.utils import OccApiError
from .common import handle_occ_error


def register(server: FastMCP) -> None:
    """Register base site tools with the FastMCP server."""

    @server.resource(
        "resource://occ/basesites",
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
        client = occ_client_manager.get(ctx)
        return await client.get_basesites(fields)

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
        await ctx.report_progress(0, total=1, message="Fetching base sites")
        client = occ_client_manager.get(ctx)
        try:
            payload = await client.get_basesites(fields)
        except OccApiError as error:
            await handle_occ_error(ctx, "basesites.list", error)
        await ctx.report_progress(1, total=1, message="Retrieved base sites")
        return payload
