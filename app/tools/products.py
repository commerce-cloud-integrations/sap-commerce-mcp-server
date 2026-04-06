"""Product-related FastMCP tools."""

from __future__ import annotations

from typing import Annotated

from fastmcp import Context, FastMCP
from pydantic import Field

from app.models import JsonObject
from app.occ_client import occ_client
from app.services.products import ProductService

from .common import execute_tool_operation


def register(server: FastMCP) -> None:
    """Register product tools on the FastMCP server."""

    # ===== High-Level Tools (Simplified API) =====

    @server.tool("search_products", description="Search for products by keyword.")
    async def search_products(
        ctx: Context,
        query: Annotated[
            str,
            Field(description="Search query (keywords or product code).", min_length=1),
        ],
        base_site_id: Annotated[
            str | None,
            Field(description="Base site identifier (optional, uses session default)."),
        ] = None,
        page_size: Annotated[
            int | None,
            Field(description="Maximum results per page.", ge=1, le=100),
        ] = None,
        current_page: Annotated[
            int | None,
            Field(description="Page number (0-indexed).", ge=0),
        ] = None,
    ) -> JsonObject:
        service = ProductService()
        return await execute_tool_operation(
            ctx,
            tool_name="search_products",
            start_message=f"Searching for products: {query}",
            success_message="Search complete",
            operation=service.search_products(
                query=query,
                base_site_id=base_site_id,
                page_size=page_size,
                current_page=current_page,
            ),
            bind_session=True,
            base_site_id=base_site_id,
        )

    @server.tool("get_product", description="Get detailed information about a specific product.")
    async def get_product_simple(
        ctx: Context,
        product_code: Annotated[
            str,
            Field(description="Product code identifier.", min_length=1, examples=["872912"]),
        ],
        base_site_id: Annotated[
            str | None,
            Field(description="Base site identifier (optional, uses session default)."),
        ] = None,
    ) -> JsonObject:
        service = ProductService()
        return await execute_tool_operation(
            ctx,
            tool_name="get_product",
            start_message=f"Fetching product '{product_code}'",
            success_message="Product retrieved",
            operation=service.get_product(
                product_code=product_code,
                base_site_id=base_site_id,
            ),
            bind_session=True,
            base_site_id=base_site_id,
        )

    # ===== Low-Level Tools (Direct OCC API) =====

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
        return await execute_tool_operation(
            ctx,
            tool_name="products.get",
            start_message=f"Fetching product '{product_code}'",
            success_message="Retrieved product",
            operation=occ_client.get_product(
                base_site_id=base_site_id,
                product_code=product_code,
                fields=fields,
            ),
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
        return await execute_tool_operation(
            ctx,
            tool_name="products.stock",
            start_message="Fetching product stock",
            success_message="Retrieved product stock",
            operation=occ_client.get_product_stock(
                base_site_id=base_site_id,
                product_code=product_code,
                location=location,
                latitude=latitude,
                longitude=longitude,
            ),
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
        return await execute_tool_operation(
            ctx,
            tool_name="products.stockCount",
            start_message="Fetching stock count metadata",
            success_message="Retrieved stock count metadata",
            operation=occ_client.head_product_stock(
                base_site_id=base_site_id,
                product_code=product_code,
                location=location,
                latitude=latitude,
                longitude=longitude,
            ),
        )
