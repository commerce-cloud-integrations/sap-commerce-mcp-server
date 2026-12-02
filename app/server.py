"""FastMCP server exposing SAP Commerce OCC discovery tools."""

from __future__ import annotations

import argparse
import os
from collections.abc import AsyncIterator, Sequence
from contextlib import AsyncExitStack, asynccontextmanager
from pathlib import Path
from typing import Literal, cast

import uvicorn
from fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, PlainTextResponse, Response
from starlette.routing import BaseRoute

from .occ_client import occ_client
from .session import SessionManager
from .settings import settings
from .tools import register_all

DOCS_PATH = Path(__file__).resolve().parent.parent / "docs" / "swagger" / "api-docs.json"

SessionManager.set_default_base_site(settings.default_base_site)


@asynccontextmanager
async def lifespan(_: FastMCP) -> AsyncIterator[None]:
    try:
        yield
    finally:
        await occ_client.aclose()


mcp = FastMCP(
    "sap-commerce-occ",
    instructions=(
        "Interact with SAP Commerce Cloud OCC and ASM endpoints for product discovery, "
        "customer search and impersonation, session-aware cart management, and checkout."
    ),
    lifespan=lifespan,
)

# Register tool collections
register_all(mcp)


@mcp.resource("resource://occ/docs", name="occ/docs", description="SAP Commerce OCC OpenAPI reference location.")
async def occ_docs_resource() -> dict[str, str]:
    return {
        "description": "Official SAP Commerce OCC OpenAPI specification for discovery endpoints.",
        "path": str(DOCS_PATH),
    }


@mcp.custom_route("/health", methods=["GET"])
async def health_route(_: Request) -> Response:
    return JSONResponse({"status": "ok", "base_url": str(settings.occ_base_url)})


@mcp.custom_route("/ping", methods=["GET"])
async def ping_route(_: Request) -> Response:
    return PlainTextResponse("pong")


def create_http_app() -> Starlette:
    """Create a Starlette app serving both Streamable HTTP (/mcp) and SSE (/sse) transports."""
    streamable_app = mcp.http_app(path="/mcp", transport="streamable-http")
    sse_app = mcp.http_app(path="/sse", transport="sse")

    @asynccontextmanager
    async def combined_lifespan(app: Starlette) -> AsyncIterator[None]:
        async with AsyncExitStack() as stack:
            await stack.enter_async_context(streamable_app.lifespan(app))
            await stack.enter_async_context(sse_app.lifespan(app))
            yield

    seen: set[tuple[str | None, tuple[str, ...]]] = set()
    routes: list[BaseRoute] = []
    for route in [*streamable_app.routes, *sse_app.routes]:
        route_path = getattr(route, "path", None)
        route_methods = tuple(sorted(getattr(route, "methods", None) or ()))
        key = (route_path, route_methods)
        if key not in seen:
            seen.add(key)
            routes.append(route)

    return Starlette(routes=routes, lifespan=combined_lifespan)


def run_stdio() -> None:
    """Run the server using stdio transport."""
    mcp.run(transport="stdio")


def run_http(host: str = "localhost", port: int = 8080) -> None:
    """Run the server exposing Streamable HTTP (/mcp), SSE (/sse), /ping, and /health."""
    uvicorn.run(create_http_app(), host=host, port=port)


def main(argv: Sequence[str] | None = None) -> None:
    """CLI entrypoint supporting stdio and HTTP (Streamable HTTP + SSE) transports."""
    parser = argparse.ArgumentParser(description="Run the SAP Commerce MCP Server.")
    parser.add_argument(
        "--transport",
        choices=("stdio", "http", "streamable-http", "sse"),
        default=os.environ.get("MCP_TRANSPORT", "stdio"),
        help="Transport protocol to serve (default: stdio or MCP_TRANSPORT).",
    )
    parser.add_argument(
        "--host",
        default=os.environ.get("MCP_HOST", "localhost"),
        help="Bind host for HTTP transports (default: localhost or MCP_HOST).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("PORT", "8080")),
        help="Bind port for HTTP transports (default: 8080 or PORT).",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.transport == "stdio":
        run_stdio()
        return
    if args.transport == "http":
        run_http(host=args.host, port=args.port)
        return
    transport = cast(Literal["streamable-http", "sse"], args.transport)
    mcp.run(transport=transport, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
