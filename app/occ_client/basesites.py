"""Base site endpoints for the OCC client."""

from __future__ import annotations

from app.models import JsonObject
from app.settings import settings
from app.utils import coalesce_fields
from ._types import SupportsOccHttp


class BaseSitesMixin:
    async def get_basesites(
        self: SupportsOccHttp, fields: str | None = None
    ) -> JsonObject:
        """List available base sites."""
        params = {"fields": coalesce_fields(fields, settings.occ_default_fields)}
        return await self.get_json("/basesites", params=params, authenticated=False)
