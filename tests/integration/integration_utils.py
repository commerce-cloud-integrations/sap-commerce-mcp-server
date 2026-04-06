"""Shared helpers for live integration tests."""

from __future__ import annotations

from collections import deque
from typing import Any, Dict, List

from fastmcp.client.client import CallToolResult
from fastmcp.exceptions import ToolError

import app.occ_client as occ_module
from app import server as server_module
from app.occ_client import OccClient
from app.tools import asm_low_level, basesites, carts_low_level, catalogs, categories, products, stores
from app.session import clear_current_session
from app.settings import settings

TARGET_BASE_SITE = settings.default_base_site
FALLBACK_SAMPLE_PRODUCT_CODES = ("29532", "30404", "300307", "300147490")


def _select_base_site(base_sites: List[Dict[str, Any]], preferred_id: str) -> tuple[Dict[str, Any], str]:
    """Return the preferred base site when available, otherwise the first available site."""
    base_site = next((site for site in base_sites if site.get("uid") == preferred_id), None)
    if base_site is None and base_sites:
        base_site = base_sites[0]
        preferred_id = base_site.get("uid")
    if base_site is None:
        raise AssertionError("No base site information available")
    return base_site, preferred_id


async def _fetch_store_payload(client, base_site_id: str, store_query: str) -> tuple[Dict[str, Any], Dict[str, Any] | None]:
    """Fetch stores for the given site, tolerating unsupported environments."""
    try:
        stores_result = await client.call_tool(
            "stores.list",
            {
                "base_site_id": base_site_id,
                "query": store_query,
                "page_size": 5,
            },
        )
        stores_payload = structured(stores_result)
        stores = stores_payload.get("stores", [])
        return stores_payload, (stores[0] if stores else None)
    except ToolError:
        return {}, None


def _resolve_catalog_version(catalog_entry: Dict[str, Any]) -> tuple[str, Dict[str, Any], List[Dict[str, Any]]]:
    """Return the selected catalog id, version entry, and raw categories list."""
    catalog_id = catalog_entry.get("id")
    catalog_versions = (
        catalog_entry.get("catalogVersions")
        or catalog_entry.get("versions")
        or []
    )
    if not catalog_versions:
        raise AssertionError("No catalog version available")

    version_entry = next(
        (
            version
            for version in catalog_versions
            if (version.get("id") or version.get("catalogVersion")) == "Online"
        ),
        catalog_versions[0],
    )
    return catalog_id, version_entry, catalog_versions


async def _find_category_products(
    client,
    *,
    base_site_id: str,
    categories: List[Dict[str, Any]],
    product_page_size: int,
) -> tuple[Dict[str, Any] | None, str | None, Dict[str, Any], List[Dict[str, Any]]]:
    """Return the first category that yields products through the category endpoint."""
    for candidate in _category_descendants(categories):
        candidate_id = candidate.get("id")
        if not candidate_id:
            continue
        try:
            products_result = await client.call_tool(
                "categories.products",
                {
                    "base_site_id": base_site_id,
                    "category_id": candidate_id,
                    "page_size": product_page_size,
                },
            )
        except ToolError:
            continue

        candidate_payload = structured(products_result)
        candidate_products = candidate_payload.get("products", [])
        if candidate_products:
            return candidate, candidate_id, candidate_payload, candidate_products

    return None, None, {}, []


async def _fallback_products(
    client,
    *,
    base_site_id: str,
) -> List[Dict[str, Any]]:
    """Return known local sample-data products when category browsing is sparse."""
    fallback_products: List[Dict[str, Any]] = []
    for product_code in FALLBACK_SAMPLE_PRODUCT_CODES:
        try:
            product_result = await client.call_tool(
                "products.get",
                {
                    "base_site_id": base_site_id,
                    "product_code": product_code,
                },
            )
        except ToolError:
            continue

        product_payload = structured(product_result)
        if product_payload.get("code"):
            fallback_products.append(product_payload)

    return fallback_products


def _category_descendants(categories_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return root and nested categories in breadth-first order."""
    queue = deque(categories_list)
    ordered: List[Dict[str, Any]] = []
    seen: set[str] = set()

    while queue:
        candidate = queue.popleft()
        if not isinstance(candidate, dict):
            continue
        candidate_id = candidate.get("id")
        if not candidate_id or candidate_id in seen:
            continue

        seen.add(candidate_id)
        ordered.append(candidate)

        for key in ("subcategories", "subCategories", "categories", "children"):
            nested = candidate.get(key) or []
            if isinstance(nested, list):
                queue.extend(nested)

    return ordered


def structured(result: CallToolResult) -> Dict[str, Any]:
    """Return the structured content from a tool result, defaulting to an empty dict."""
    if result.structured_content is not None:
        return result.structured_content  # type: ignore[return-value]
    return {}


async def gather_product_context(
    client,
    base_site_id: str = TARGET_BASE_SITE,
    *,
    store_query: str = "New York",
    product_page_size: int = 5,
) -> Dict[str, Any]:
    """Collect commonly used data for discovery/cart flows."""

    basesites_result = await client.call_tool("basesites.list")
    base_sites = structured(basesites_result).get("baseSites", [])
    base_site, base_site_id = _select_base_site(base_sites, base_site_id)
    stores_payload, store_entry = await _fetch_store_payload(client, base_site_id, store_query)

    catalogs_result = await client.call_tool("catalogs.list", {"base_site_id": base_site_id})
    catalog_list = structured(catalogs_result).get("catalogs", [])
    if not catalog_list:
        raise AssertionError("No catalogs returned for base site")
    catalog_entry = catalog_list[0]
    catalog_id, version_entry, _ = _resolve_catalog_version(catalog_entry)
    version_id = version_entry.get("id") or version_entry.get("catalogVersion")

    version_result = await client.call_tool(
        "catalogVersions.get",
        {
            "base_site_id": base_site_id,
            "catalog_id": catalog_id,
            "catalog_version_id": version_id,
        },
    )
    version_payload = structured(version_result)
    categories: List[Dict[str, Any]] = (
        version_payload.get("categories")
        or version_entry.get("categories")
        or version_entry.get("rootCategories")
        or []
    )
    if not categories:
        raise AssertionError("No categories available for catalog version")
    category_entry, category_id, products_payload, products = await _find_category_products(
        client,
        base_site_id=base_site_id,
        categories=categories,
        product_page_size=product_page_size,
    )

    if category_entry is None or category_id is None or not products:
        fallback_products = await _fallback_products(client, base_site_id=base_site_id)
        if fallback_products:
            products = fallback_products
            if category_entry is None:
                category_entry = categories[0]
                category_id = category_entry.get("id")
            products_payload = {"products": fallback_products}
        else:
            raise AssertionError("No products returned for any available category")

    return {
        "base_site": base_site,
        "stores_payload": stores_payload,
        "store_entry": store_entry,
        "catalog_entry": catalog_entry,
        "catalog_id": catalog_id,
        "version_entry": version_entry,
        "version_id": version_id,
        "version_payload": version_payload,
        "category_entry": category_entry,
        "category_id": category_id,
        "products": products,
        "products_payload": products_payload,
    }


def reset_occ_client() -> None:
    """Reinitialize the global OCC client to ensure a fresh HTTP session."""

    fresh_client = OccClient()
    occ_module.occ_client = fresh_client
    server_module.occ_client = fresh_client

    for module in (
        asm_low_level,
        basesites,
        carts_low_level,
        catalogs,
        categories,
        products,
        stores,
    ):
        module.occ_client = fresh_client


def configure_asm_agent(monkeypatch) -> None:
    """Configure the shared settings object for localhost ASM-agent live checks."""
    monkeypatch.setattr(settings, "sap_base_url", "https://localhost:9002", raising=False)
    monkeypatch.setattr(settings, "occ_ssl_verify", False, raising=False)
    monkeypatch.setattr(settings, "oauth_client_id", "mobile_android", raising=False)
    monkeypatch.setattr(settings, "oauth_client_secret", "secret", raising=False)
    monkeypatch.setattr(
        settings,
        "oauth_username",
        "asmagent",
        raising=False,
    )
    monkeypatch.setattr(settings, "oauth_password", "nimda", raising=False)
    monkeypatch.setattr(settings, "oauth_scope", "basic", raising=False)
    monkeypatch.setattr(settings, "default_base_site", "apparel-uk", raising=False)
    clear_current_session()
    reset_occ_client()


async def list_base_site_ids(client) -> List[str]:
    """Return all base site identifiers available from the OCC endpoint."""

    basesites_result = await client.call_tool("basesites.list")
    base_sites = structured(basesites_result).get("baseSites", [])
    return [site.get("uid") for site in base_sites if site.get("uid")]
