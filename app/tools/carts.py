"""Cart tool registration helpers."""

from __future__ import annotations

from fastmcp import FastMCP

from .carts_high_level import register as register_cart_high_level_tools
from .carts_low_level import register as register_cart_low_level_tools


def register(server: FastMCP) -> None:
    """Register all cart-related tools on the server."""
    register_cart_high_level_tools(server)
    register_cart_low_level_tools(server)
