"""Tool registration helpers for the FastMCP server."""

from __future__ import annotations

from fastmcp import FastMCP

from .asm import register as register_asm_tools
from .basesites import register as register_basesite_tools
from .carts import register as register_cart_tools
from .catalogs import register as register_catalog_tools
from .categories import register as register_category_tools
from .checkout import register as register_checkout_tools
from .products import register as register_product_tools
from .session import register as register_session_tools
from .stores import register as register_store_tools


def register_all(server: FastMCP) -> None:
    """Register all tool collections on the provided server instance."""
    register_basesite_tools(server)
    register_catalog_tools(server)
    register_category_tools(server)
    register_product_tools(server)
    register_store_tools(server)
    register_asm_tools(server)
    register_cart_tools(server)
    register_checkout_tools(server)
    register_session_tools(server)
