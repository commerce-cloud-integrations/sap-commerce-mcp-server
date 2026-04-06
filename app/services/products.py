"""Product service for high-level product operations."""

from __future__ import annotations

from app.models import JsonObject
from app.utils import OccApiError

from .base import BaseService


class ProductService(BaseService):
    """High-level service for product operations.

    Provides simplified product search and retrieval, hiding OCC complexity.
    """

    async def search_products(
        self,
        query: str,
        *,
        base_site_id: str | None = None,
        page_size: int | None = None,
        current_page: int | None = None,
    ) -> JsonObject:
        """Search for products by keyword.

        Args:
            query: Search query string (keywords or product codes).
            base_site_id: Optional base site ID. Uses session default if not provided.
            page_size: Optional maximum number of results per page.
            current_page: Optional page number (0-indexed).

        Returns:
            Search results containing products list and pagination metadata.

        Raises:
            OccApiError: If the search request fails.
        """
        site_id = self._resolve_base_site(base_site_id)

        try:
            return await self.client.search_products(
                base_site_id=site_id,
                query=query,
                page_size=page_size,
                current_page=current_page,
            )
        except OccApiError as error:
            await self._handle_occ_error("search_products", error)

    async def get_product(
        self,
        product_code: str,
        *,
        base_site_id: str | None = None,
    ) -> JsonObject:
        """Get detailed information about a specific product.

        Args:
            product_code: The product code identifier.
            base_site_id: Optional base site ID. Uses session default if not provided.

        Returns:
            Product details including name, description, price, stock, etc.

        Raises:
            OccApiError: If the product cannot be retrieved.
        """
        site_id = self._resolve_base_site(base_site_id)

        try:
            return await self.client.get_product(
                base_site_id=site_id,
                product_code=product_code,
            )
        except OccApiError as error:
            await self._handle_occ_error("get_product", error)

    async def get_product_stock(
        self,
        product_code: str,
        *,
        base_site_id: str | None = None,
        location: str | None = None,
        latitude: float | None = None,
        longitude: float | None = None,
    ) -> JsonObject:
        """Get stock information for a product.

        Args:
            product_code: The product code identifier.
            base_site_id: Optional base site ID. Uses session default if not provided.
            location: Optional location filter.
            latitude: Optional latitude for geo-based stock search.
            longitude: Optional longitude for geo-based stock search.

        Returns:
            Stock information for the product.

        Raises:
            OccApiError: If stock information cannot be retrieved.
        """
        site_id = self._resolve_base_site(base_site_id)

        try:
            return await self.client.get_product_stock(
                base_site_id=site_id,
                product_code=product_code,
                location=location,
                latitude=latitude,
                longitude=longitude,
            )
        except OccApiError as error:
            await self._handle_occ_error("get_product_stock", error)
