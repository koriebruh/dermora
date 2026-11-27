"""MCP server (Model Context Protocol, official `mcp` SDK 2.x: MCPServer, formerly FastMCP) exposing the SAME
read-only tools as the in-app consultation (app/consult/tools.py FUNCS + SPECS descriptions), so an external MCP
client (Claude Desktop, MCP Inspector, ...) is grounded in the app's own data.

Served as streamable HTTP at /mcp of the main FastAPI app (stateless, JSON responses). DNS-rebinding protection
allows localhost only; set MCP_ALLOWED_HOSTS (comma-separated host[:port], e.g. "acne.example.com") on a deployment.
"""

import os
from contextlib import asynccontextmanager

from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from mcp_types import ToolAnnotations

from app.consult import tools

server = MCPServer("analisis-jerawat", instructions=(
    "Read-only data of the Analisis Jerawat app: active-ingredient facts with sources, Indonesian skincare catalogue, "
    "expert-system conclusions K01-K13 and the app's recommender. Not medical advice."))
_desc = {s["function"]["name"]: s["function"]["description"] for s in tools.SPECS}
for name, fn in tools.FUNCS.items():
    server.add_tool(fn, name=name, description=_desc[name],
                    annotations=ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True,
                                                open_world_hint=False))

_extra = [h.strip() for h in os.environ.get("MCP_ALLOWED_HOSTS", "").split(",") if h.strip()]
_http = server.streamable_http_app(
    streamable_http_path="/mcp", stateless_http=True, json_response=True,
    transport_security=TransportSecuritySettings(
        allowed_hosts=["127.0.0.1:*", "localhost:*", "[::1]:*", *_extra],
        allowed_origins=["http://127.0.0.1:*", "http://localhost:*", "http://[::1]:*", *(f"https://{h}" for h in _extra)]))
routes = _http.routes          # one Route("/mcp"): added straight to the app's router (a Mount would redirect /mcp -> /mcp/)


@asynccontextmanager
async def lifespan(app):
    async with server.session_manager.run():
        yield
