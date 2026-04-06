"""Live coverage for the supported low-level ASM and cart tool surface."""

from __future__ import annotations

import time

import pytest
from fastmcp.client import Client

from app.server import mcp
from .integration_utils import configure_asm_agent


@pytest.mark.asyncio
@pytest.mark.live
async def test_low_level_asm_tools_flow(monkeypatch) -> None:
    """Exercise the direct ASM wrappers against localhost sample data."""
    configure_asm_agent(monkeypatch)
    client = Client(mcp)

    try:
        async with client:
            search_result = await client.call_tool(
                "asm.customers.search",
                {"base_site": "apparel-uk", "filters": {"query": "user1"}},
            )
            search_payload = search_result.structured_content
            assert search_payload.get("entries"), "Expected asm.customers.search results"

            suggest_result = await client.call_tool(
                "asm.customers.suggest",
                {"base_site": "apparel-uk", "query": {"customerQuery": "user"}},
            )
            suggest_payload = suggest_result.structured_content
            assert suggest_payload.get("suggestions"), "Expected asm.customers.suggest suggestions"

            customer360_result = await client.call_tool(
                "asm.customer360",
                {
                    "base_site_id": "apparel-uk",
                    "user_id": "user1",
                    "query": {"customer360Queries": [{"type": "c360CustomerProfile"}]},
                },
            )
            customer360_payload = customer360_result.structured_content
            assert customer360_payload.get("value"), "Expected customer360 fragments"

            email = f"ralph-{int(time.time())}@example.com"
            create_result = await client.call_tool(
                "asm.customers.create",
                {
                    "base_site": "apparel-uk",
                    "customer": {
                        "firstName": "Ralph",
                        "lastName": "Agent",
                        "emailAddress": email,
                    },
                },
            )
            create_payload = create_result.structured_content
            assert create_payload.get("uid") == email

    finally:
        await client.close()
