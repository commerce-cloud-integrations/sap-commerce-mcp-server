"""Product-related FastMCP tools."""

from __future__ import annotations

from typing import Annotated

from fastmcp import Context, FastMCP
from pydantic import Field

from app.models import JsonObject
from app.occ_client.manager import occ_client_manager
from app.utils import OccApiError

from .common import handle_occ_error


def register(server: FastMCP) -> None:
    """Register product tools on the FastMCP server."""

    @server.resource("resource://occ/products/search", name="occ/products/search", description="Search products by keyword.")
    async def products_search_resource(
        ctx: Context,
        base_site_id: Annotated[
            str,
            Field(description="OCC base site identifier.", min_length=1, examples=["powertools-spa"]),
        ],
        query: Annotated[
            str,
            Field(description="Search query string.", min_length=1, examples=["bag"]),
        ],
        current_page: Annotated[
            int,
            Field(description="Zero-based page index.", ge=0, examples=[0]),
        ] = 0,
        page_size: Annotated[
            int,
            Field(description="Number of products per page (1-100).", ge=1, le=100, examples=[20]),
        ] = 20,
        sort: Annotated[
            str | None,
            Field(description="Optional sort expression supported by OCC.", examples=["name:asc"]),
        ] = None,
        fields: Annotated[
            str | None,
            Field(description="Override the fields query parameter (defaults to OCC_DEFAULT_FIELDS)."),
        ] = None,
    ) -> JsonObject:
        client = occ_client_manager.get(ctx)
        return await client.search_products(
            base_site_id=base_site_id,
            query=query,
            current_page=current_page,
            page_size=page_size,
            sort=sort,
            fields=fields,
        )

    @server.tool("products.search", description="Search products by keyword.")
    async def products_search(
        ctx: Context,
        base_site_id: Annotated[
            str,
            Field(description="OCC base site identifier.", min_length=1, examples=["powertools-spa"]),
        ],
        query: Annotated[
            str,
            Field(description="Search query string.", min_length=1, examples=["bag"]),
        ],
        current_page: Annotated[
            int,
            Field(description="Zero-based page index.", ge=0, examples=[0]),
        ] = 0,
        page_size: Annotated[
            int,
            Field(description="Number of products per page (1-100).", ge=1, le=100, examples=[20]),
        ] = 20,
        sort: Annotated[
            str | None,
            Field(description="Optional sort expression supported by OCC.", examples=["name:asc"]),
        ] = None,
        fields: Annotated[
            str | None,
            Field(description="Override the fields query parameter (defaults to OCC_DEFAULT_FIELDS)."),
        ] = None,
    ) -> JsonObject:
        await ctx.report_progress(0, total=2, message="Searching products")
        client = occ_client_manager.get(ctx)
        try:
            payload = await client.search_products(
                base_site_id=base_site_id,
                query=query,
                current_page=current_page,
                page_size=page_size,
                sort=sort,
                fields=fields,
            )
        except OccApiError as error:
            await handle_occ_error(ctx, "products.search", error)
        await ctx.report_progress(2, total=2, message="Retrieved product search results")
        return payload

    @server.resource("resource://occ/products/get", name="occ/products/get", description="Retrieve product details by code.")
    async def products_get_resource(
        ctx: Context,
        base_site_id: Annotated[
            str,
            Field(description="OCC base site identifier.", min_length=1, examples=["powertools-spa"]),
        ],
        product_code: Annotated[
            str,
            Field(description="Product code identifier.", min_length=1, examples=["872912"]),
        ],
        fields: Annotated[
            str | None,
            Field(description="Override the fields query parameter (defaults to OCC_DEFAULT_FIELDS)."),
        ] = None,
    ) -> JsonObject:
        client = occ_client_manager.get(ctx)
        return await client.get_product(
            base_site_id=base_site_id,
            product_code=product_code,
            fields=fields,
        )

    @server.tool("products.get", description="Retrieve product details by code.")
    async def products_get(
        ctx: Context,
        base_site_id: Annotated[
            str,
            Field(description="OCC base site identifier.", min_length=1, examples=["powertools-spa"]),
        ],
        product_code: Annotated[
            str,
            Field(description="Product code identifier.", min_length=1, examples=["872912"]),
        ],
        fields: Annotated[
            str | None,
            Field(description="Override the fields query parameter (defaults to OCC_DEFAULT_FIELDS)."),
        ] = None,
    ) -> JsonObject:
        await ctx.report_progress(0, total=1, message=f"Fetching product '{product_code}'")
        client = occ_client_manager.get(ctx)
        try:
            payload = await client.get_product(
                base_site_id=base_site_id,
                product_code=product_code,
                fields=fields,
            )
        except OccApiError as error:
            await handle_occ_error(ctx, "products.get", error)
        await ctx.report_progress(1, total=1, message="Retrieved product")
        return payload

    @server.resource("resource://occ/products/stock", name="occ/products/stock", description="Retrieve stock information for a product.")
    async def products_stock_resource(
        ctx: Context,
        base_site_id: Annotated[
            str,
            Field(description="OCC base site identifier.", min_length=1, examples=["powertools-spa"]),
        ],
        product_code: Annotated[
            str,
            Field(description="Product code identifier.", min_length=1, examples=["872912"]),
        ],
        location: Annotated[
            str | None,
            Field(description="Optional free-text location filter."),
        ] = None,
        latitude: Annotated[
            float | None,
            Field(description="Optional latitude coordinate for geo-based stock search."),
        ] = None,
        longitude: Annotated[
            float | None,
            Field(description="Optional longitude coordinate for geo-based stock search."),
        ] = None,
    ) -> JsonObject:
        client = occ_client_manager.get(ctx)
        return await client.get_product_stock(
            base_site_id=base_site_id,
            product_code=product_code,
            location=location,
            latitude=latitude,
            longitude=longitude,
        )

    @server.tool("products.stock", description="Retrieve stock information for a product.")
    async def products_stock(
        ctx: Context,
        base_site_id: Annotated[
            str,
            Field(description="OCC base site identifier.", min_length=1, examples=["powertools-spa"]),
        ],
        product_code: Annotated[
            str,
            Field(description="Product code identifier.", min_length=1, examples=["872912"]),
        ],
        location: Annotated[
            str | None,
            Field(description="Optional free-text location filter."),
        ] = None,
        latitude: Annotated[
            float | None,
            Field(description="Optional latitude coordinate for geo-based stock search."),
        ] = None,
        longitude: Annotated[
            float | None,
            Field(description="Optional longitude coordinate for geo-based stock search."),
        ] = None,
    ) -> JsonObject:
        await ctx.report_progress(0, total=1, message="Fetching product stock")
        client = occ_client_manager.get(ctx)
        try:
            payload = await client.get_product_stock(
                base_site_id=base_site_id,
                product_code=product_code,
                location=location,
                latitude=latitude,
                longitude=longitude,
            )
        except OccApiError as error:
            await handle_occ_error(ctx, "products.stock", error)
        await ctx.report_progress(1, total=1, message="Retrieved product stock")
        return payload

    @server.resource(
        "resource://occ/products/stockCount",
        name="occ/products/stockCount",
        description="Retrieve aggregate stock level metadata for a product (HEAD request).",
    )
    async def products_stock_count_resource(
        ctx: Context,
        base_site_id: Annotated[
            str,
            Field(description="OCC base site identifier.", min_length=1, examples=["powertools-spa"]),
        ],
        product_code: Annotated[
            str,
            Field(description="Product code identifier.", min_length=1, examples=["872912"]),
        ],
        location: Annotated[
            str | None,
            Field(description="Optional free-text location filter."),
        ] = None,
        latitude: Annotated[
            float | None,
            Field(description="Optional latitude coordinate for geo-based stock search."),
        ] = None,
        longitude: Annotated[
            float | None,
            Field(description="Optional longitude coordinate for geo-based stock search."),
        ] = None,
    ) -> JsonObject:
        client = occ_client_manager.get(ctx)
        return await client.head_product_stock(
            base_site_id=base_site_id,
            product_code=product_code,
            location=location,
            latitude=latitude,
            longitude=longitude,
        )

    @server.tool(
        "products.stockCount",
        description="Retrieve aggregate stock level metadata for a product (HEAD request).",
    )
    async def products_stock_count(
        ctx: Context,
        base_site_id: Annotated[
            str,
            Field(description="OCC base site identifier.", min_length=1, examples=["powertools-spa"]),
        ],
        product_code: Annotated[
            str,
            Field(description="Product code identifier.", min_length=1, examples=["872912"]),
        ],
        location: Annotated[
            str | None,
            Field(description="Optional free-text location filter."),
        ] = None,
        latitude: Annotated[
            float | None,
            Field(description="Optional latitude coordinate for geo-based stock search."),
        ] = None,
        longitude: Annotated[
            float | None,
            Field(description="Optional longitude coordinate for geo-based stock search."),
        ] = None,
    ) -> JsonObject:
        await ctx.report_progress(0, total=1, message="Fetching stock count metadata")
        client = occ_client_manager.get(ctx)
        try:
            metadata = await client.head_product_stock(
                base_site_id=base_site_id,
                product_code=product_code,
                location=location,
                latitude=latitude,
                longitude=longitude,
            )
        except OccApiError as error:
            await handle_occ_error(ctx, "products.stockCount", error)
        await ctx.report_progress(1, total=1, message="Retrieved stock count metadata")
        return metadata
