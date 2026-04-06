"""Integration test covering cart lifecycle operations."""

from __future__ import annotations

import pytest
from fastmcp.client import Client
from fastmcp.exceptions import ToolError

from app.server import mcp
from .integration_utils import (
    TARGET_BASE_SITE,
    gather_product_context,
    list_base_site_ids,
    reset_occ_client,
    structured,
)


async def _find_cart_capable_context(client) -> tuple[dict, str]:
    """Return the first base site that allows anonymous cart modification."""
    candidate_sites = [TARGET_BASE_SITE]
    candidate_sites.extend(
        site for site in await list_base_site_ids(client) if site not in candidate_sites
    )

    for site_uid in candidate_sites:
        try:
            context_candidate = await gather_product_context(client, site_uid)
        except Exception:
            continue

        probe_cart_guid = None
        try:
            cart_probe = await client.call_tool(
                "carts.create",
                {"base_site_id": site_uid, "user_id": "anonymous"},
            )
            cart_probe_payload = structured(cart_probe)
            probe_cart_guid = cart_probe_payload.get("guid") or cart_probe_payload.get("code")
            if not probe_cart_guid:
                continue

            await client.call_tool(
                "cartEntries.add",
                {
                    "base_site_id": site_uid,
                    "user_id": "anonymous",
                    "cart_id": probe_cart_guid,
                    "entry": {
                        "product": {"code": context_candidate["products"][0]["code"]},
                        "quantity": 1,
                    },
                },
            )
            return context_candidate, site_uid
        except ToolError:
            continue
        finally:
            if probe_cart_guid:
                try:
                    await client.call_tool(
                        "carts.delete",
                        {
                            "base_site_id": site_uid,
                            "user_id": "anonymous",
                            "cart_id": probe_cart_guid,
                        },
                    )
                except Exception:
                    pass

    raise AssertionError("No base site allowed cart modifications for anonymous user")


def _stock_quantity_limits(products: list[dict]) -> tuple[int, int]:
    """Return safe update/add quantities based on available stock."""
    first_stock_level = products[0].get("stock", {}).get("stockLevel")
    second_stock_level = products[1].get("stock", {}).get("stockLevel") if len(products) > 1 else None

    try:
        first_stock_level = int(first_stock_level) if first_stock_level is not None else None
    except (TypeError, ValueError):
        first_stock_level = None

    try:
        second_stock_level = int(second_stock_level) if second_stock_level is not None else None
    except (TypeError, ValueError):
        second_stock_level = None

    return max(1, min(3, first_stock_level or 1)), max(1, min(2, second_stock_level or 1))


async def _entry_quantity(client, *, base_site_id: str, cart_guid: str, entry_number: str) -> int | None:
    """Return the current quantity for a cart entry."""
    entry_detail = await client.call_tool(
        "cartEntries.get",
        {
            "base_site_id": base_site_id,
            "user_id": "anonymous",
            "cart_id": cart_guid,
            "entry_number": entry_number,
        },
    )
    quantity = structured(entry_detail).get("quantity")
    return int(quantity) if quantity is not None else None


def _coerce_status_code(payload: dict) -> int | str | None:
    """Normalize status values that may arrive as strings."""
    status_code = payload.get("status_code") or payload.get("status")
    if status_code is None:
        return None
    try:
        return int(status_code)
    except (TypeError, ValueError):
        return status_code


@pytest.mark.asyncio
@pytest.mark.live
async def test_cart_lifecycle_flow() -> None:
    """Create an anonymous cart, manipulate entries, and verify results."""

    reset_occ_client()
    async with Client(mcp) as client:
        try:
            context, base_site_id = await _find_cart_capable_context(client)
        except AssertionError as exc:
            pytest.skip(str(exc))

        products = context["products"]
        first_product_code = products[0]["code"]
        second_product_code = products[1]["code"] if len(products) > 1 else first_product_code
        first_update_quantity, second_add_quantity = _stock_quantity_limits(products)

        print(f"Using base site: {base_site_id}")

        cart_result = await client.call_tool(
            "carts.create",
            {
                "base_site_id": base_site_id,
                "user_id": "anonymous",
            },
        )
        cart_payload = structured(cart_result)
        cart_guid = cart_payload.get("guid") or cart_payload.get("code")
        cart_code = cart_payload.get("code")
        assert cart_guid, "Expected cart GUID in create response"
        print(f"Created cart: code={cart_code}, guid={cart_guid}")

        try:
            entry_result = await client.call_tool(
                "cartEntries.add",
                {
                    "base_site_id": base_site_id,
                    "user_id": "anonymous",
                    "cart_id": cart_guid,
                    "entry": {"product": {"code": first_product_code}, "quantity": 1},
                },
            )
        except ToolError as exc:
            pytest.skip(f"Cart entry operations not permitted in this environment: {exc}")

        entry_mod = structured(entry_result)
        entry_number = entry_mod.get("entry", {}).get("entryNumber")
        assert entry_number is not None, "Expected entry number from add response"
        entry_number_str = str(entry_number)
        print(f"Added entry {entry_number_str} for product {first_product_code}")

        cart_snapshot = await client.call_tool(
            "carts.get",
            {
                "base_site_id": base_site_id,
                "user_id": "anonymous",
                "cart_id": cart_guid,
            },
        )
        cart_data = structured(cart_snapshot)
        total_items = cart_data.get("totalItems")
        print(f"Cart now has {total_items} item(s)")

        entries_list = await client.call_tool(
            "cartEntries.list",
            {
                "base_site_id": base_site_id,
                "user_id": "anonymous",
                "cart_id": cart_guid,
            },
        )
        entries_payload = structured(entries_list)
        assert entries_payload.get("orderEntries"), "Expected cartEntries.list to return entries"

        entry_detail = await client.call_tool(
            "cartEntries.get",
            {
                "base_site_id": base_site_id,
                "user_id": "anonymous",
                "cart_id": cart_guid,
                "entry_number": entry_number_str,
            },
        )
        assert structured(entry_detail).get("entryNumber") == int(entry_number_str)

        second_entry_result = await client.call_tool(
            "cartEntries.add",
            {
                "base_site_id": base_site_id,
                "user_id": "anonymous",
                "cart_id": cart_guid,
                "entry": {
                    "product": {"code": second_product_code},
                    "quantity": second_add_quantity,
                },
            },
        )
        second_mod = structured(second_entry_result)
        second_entry_number = second_mod.get("entry", {}).get("entryNumber")
        assert second_entry_number is not None, "Expected entry number for second add"
        second_entry_number_str = str(second_entry_number)
        print(f"Added entry {second_entry_number_str} for product {second_product_code}")

        update_result = await client.call_tool(
            "cartEntries.update",
            {
                "base_site_id": base_site_id,
                "user_id": "anonymous",
                "cart_id": cart_guid,
                "entry_number": entry_number_str,
                "entry": {
                    "product": {"code": first_product_code},
                    "quantity": first_update_quantity,
                },
            },
        )
        update_payload = structured(update_result)
        updated_quantity = update_payload.get("entry", {}).get("quantity")
        updated_quantity = (
            int(updated_quantity) if updated_quantity is not None else await _entry_quantity(
                client,
                base_site_id=base_site_id,
                cart_guid=cart_guid,
                entry_number=entry_number_str,
            )
        )
        assert updated_quantity == first_update_quantity, (
            f"Expected quantity to be updated to {first_update_quantity}"
        )
        print(f"Updated entry {entry_number_str} quantity to {updated_quantity}")

        patch_result = await client.call_tool(
            "cartEntries.patch",
            {
                "base_site_id": base_site_id,
                "user_id": "anonymous",
                "cart_id": cart_guid,
                "entry_number": entry_number_str,
                "entry": {"quantity": 1},
            },
        )
        patch_payload = structured(patch_result)
        patched_quantity = patch_payload.get("entry", {}).get("quantity")
        patched_quantity = (
            int(patched_quantity) if patched_quantity is not None else await _entry_quantity(
                client,
                base_site_id=base_site_id,
                cart_guid=cart_guid,
                entry_number=entry_number_str,
            )
        )
        assert patched_quantity == 1, "Expected patched quantity to be 1"

        delete_entry_meta = await client.call_tool(
            "cartEntries.delete",
            {
                "base_site_id": base_site_id,
                "user_id": "anonymous",
                "cart_id": cart_guid,
                "entry_number": second_entry_number_str,
            },
        )
        status_code = _coerce_status_code(structured(delete_entry_meta))
        assert status_code in {200, 204}, "Expected successful deletion of entry"
        print(f"Deleted entry {second_entry_number_str}; status: {status_code}")

        final_cart = await client.call_tool(
            "carts.get",
            {
                "base_site_id": base_site_id,
                "user_id": "anonymous",
                "cart_id": cart_guid,
            },
        )
        final_cart_data = structured(final_cart)
        total_items = final_cart_data.get("totalItems")
        if total_items is not None:
            try:
                total_items = int(total_items)
            except (TypeError, ValueError):
                pass
        assert total_items is None or total_items >= 1, "Expected at least one item remaining in cart"
        print(f"Final cart items: {total_items}")

        delete_cart_meta = await client.call_tool(
            "carts.delete",
            {
                "base_site_id": base_site_id,
                "user_id": "anonymous",
                "cart_id": cart_guid,
            },
        )
        delete_cart_status = _coerce_status_code(structured(delete_cart_meta))
        assert delete_cart_status in {200, 204}, "Expected cart deletion to succeed"
        print(f"Deleted cart: status {delete_cart_status}")
