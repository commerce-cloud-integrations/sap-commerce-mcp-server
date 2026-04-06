"""ASM tool registration helpers."""

from __future__ import annotations

from fastmcp import FastMCP

from .asm_high_level import register as register_asm_high_level_tools
from .asm_low_level import register as register_asm_low_level_tools


def register(server: FastMCP) -> None:
    """Register all ASM-related tools on the server."""
    register_asm_high_level_tools(server)
    register_asm_low_level_tools(server)
