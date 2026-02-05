"""Session-aware OCC client manager for FastMCP contexts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from fastmcp import Context

from . import OccClient


@dataclass
class _ClientEntry:
    client: OccClient
    last_used: datetime


class OccClientManager:
    """Provide per-context OCC clients to avoid cross-session leakage."""

    def __init__(self) -> None:
        self._clients: dict[str, _ClientEntry] = {}

    def get(self, ctx: Context) -> OccClient:
        """Return a session-scoped OCC client for the given context."""
        state_client = self._get_state_client(ctx)
        if state_client is not None:
            self._touch_state_client(state_client)
            return state_client

        key = self._derive_key(ctx)
        entry = self._clients.get(key)
        if entry is None:
            client = OccClient()
            entry = _ClientEntry(client=client, last_used=self._now())
            self._clients[key] = entry
        else:
            entry.last_used = self._now()

        self._set_state_client(ctx, entry.client)
        return entry.client

    async def aclose(self) -> None:
        """Close all tracked OCC clients."""
        clients = [entry.client for entry in self._clients.values()]
        self._clients.clear()
        for client in clients:
            await client.aclose()

    def _now(self) -> datetime:
        return datetime.now(UTC)

    def _get_state_client(self, ctx: Context) -> OccClient | None:
        state = getattr(ctx, "state", None)
        if state is None:
            return None
        if isinstance(state, dict):
            client = state.get("occ_client")
            return client if isinstance(client, OccClient) else None
        client = getattr(state, "occ_client", None)
        return client if isinstance(client, OccClient) else None

    def _set_state_client(self, ctx: Context, client: OccClient) -> None:
        state = getattr(ctx, "state", None)
        if state is None:
            return
        try:
            if isinstance(state, dict):
                state["occ_client"] = client
            else:
                setattr(state, "occ_client", client)
        except Exception:
            # Best-effort; context state may be immutable
            return

    def _touch_state_client(self, client: OccClient) -> None:
        for entry in self._clients.values():
            if entry.client is client:
                entry.last_used = self._now()
                return

    def _derive_key(self, ctx: Context) -> str:
        candidates = (
            ctx,
            getattr(ctx, "request", None),
            getattr(ctx, "client", None),
            getattr(ctx, "session", None),
        )
        for obj in candidates:
            if obj is None:
                continue
            value = self._first_attr(
                obj,
                (
                    "session_id",
                    "client_id",
                    "connection_id",
                    "conversation_id",
                    "request_id",
                    "id",
                ),
            )
            if value:
                return value
        return f"context-{id(ctx)}"

    def _first_attr(self, obj: Any, names: tuple[str, ...]) -> str | None:
        for name in names:
            value = getattr(obj, name, None)
            if value:
                return str(value)
        return None


occ_client_manager = OccClientManager()

__all__ = ["OccClientManager", "occ_client_manager"]
