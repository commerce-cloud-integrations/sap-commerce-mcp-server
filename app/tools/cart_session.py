"""Session helpers for cart and checkout workflows."""

from __future__ import annotations

from typing import Any

from fastmcp import Context
from fastmcp.exceptions import ToolError

from app.models import JsonObject
from app.settings import settings


def get_state_value(ctx: Context, key: str) -> Any | None:
    state = getattr(ctx, "state", None)
    if state is None:
        return None
    if isinstance(state, dict):
        return state.get(key)
    return getattr(state, key, None)


def set_state_value(ctx: Context, key: str, value: Any) -> None:
    state = getattr(ctx, "state", None)
    if state is None:
        return
    try:
        if isinstance(state, dict):
            state[key] = value
        else:
            setattr(state, key, value)
    except Exception:
        return


def cart_key(base_site_id: str, user_id: str) -> str:
    return f"{base_site_id}:{user_id}"


def get_cart_ids(ctx: Context) -> dict[str, str]:
    cart_ids = get_state_value(ctx, "cart_ids")
    if isinstance(cart_ids, dict):
        return cart_ids
    return {}


def extract_cart_id(payload: JsonObject | None) -> str | None:
    if not payload:
        return None
    return payload.get("guid") or payload.get("code")


def get_impersonation(ctx: Context) -> tuple[str | None, str | None, str | None]:
    customer_id = get_state_value(ctx, "impersonated_customer_id")
    cart_id = get_state_value(ctx, "impersonated_cart_id")
    base_site_id = get_state_value(ctx, "impersonated_base_site_id")
    return (
        str(customer_id) if customer_id is not None else None,
        str(cart_id) if cart_id is not None else None,
        str(base_site_id) if base_site_id is not None else None,
    )


def maybe_update_impersonation_cart(ctx: Context, user_id: str, cart_id: str) -> None:
    if cart_id == "current":
        return
    customer_id, _, _ = get_impersonation(ctx)
    if customer_id and customer_id == user_id:
        set_state_value(ctx, "impersonated_cart_id", cart_id)


def store_cart_id(ctx: Context, base_site_id: str, user_id: str, cart_id: str) -> None:
    cart_ids = get_cart_ids(ctx)
    cart_ids[cart_key(base_site_id, user_id)] = cart_id
    set_state_value(ctx, "cart_ids", cart_ids)
    maybe_update_impersonation_cart(ctx, user_id, cart_id)


def clear_cart_id(ctx: Context, base_site_id: str, user_id: str) -> None:
    cart_ids = get_cart_ids(ctx)
    cart_ids.pop(cart_key(base_site_id, user_id), None)
    set_state_value(ctx, "cart_ids", cart_ids)


def lookup_cart_id(ctx: Context, base_site_id: str, user_id: str) -> str | None:
    cart_ids = get_cart_ids(ctx)
    return cart_ids.get(cart_key(base_site_id, user_id))


def apply_impersonation(
    ctx: Context,
    base_site_id: str,
    user_id: str,
    cart_id: str,
) -> tuple[str, str]:
    customer_id, impersonated_cart_id, impersonated_base_site_id = get_impersonation(ctx)
    if impersonated_base_site_id and impersonated_base_site_id != base_site_id:
        return user_id, cart_id
    effective_user_id = user_id
    effective_cart_id = cart_id
    if customer_id and user_id == settings.default_user_id:
        effective_user_id = customer_id
    if customer_id and cart_id == "current" and impersonated_cart_id:
        effective_cart_id = impersonated_cart_id
    return effective_user_id, effective_cart_id


async def resolve_cart_id(
    ctx: Context,
    client,
    base_site_id: str,
    user_id: str,
    cart_id: str,
    *,
    create_if_missing: bool = True,
) -> str:
    if cart_id != "current":
        return cart_id
    cached = lookup_cart_id(ctx, base_site_id, user_id)
    if cached:
        return cached
    if user_id != "anonymous":
        return cart_id
    if not create_if_missing:
        raise ToolError("Anonymous carts require an explicit cart id; create a cart first.")
    new_cart = await client.create_cart(base_site_id, user_id)
    new_cart_id = extract_cart_id(new_cart)
    if not new_cart_id:
        raise ToolError("Created anonymous cart without a guid/code.")
    store_cart_id(ctx, base_site_id, user_id, new_cart_id)
    return new_cart_id


__all__ = [
    "apply_impersonation",
    "clear_cart_id",
    "extract_cart_id",
    "get_state_value",
    "lookup_cart_id",
    "resolve_cart_id",
    "set_state_value",
    "store_cart_id",
]
