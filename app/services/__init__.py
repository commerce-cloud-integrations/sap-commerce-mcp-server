"""High-level service layer for orchestrating OCC operations.

This package provides task-oriented services that combine multiple OCC API calls,
manage session state, and hide complexity from MCP tool consumers.
"""

from __future__ import annotations

from .base import BaseService

__all__ = ["BaseService"]
