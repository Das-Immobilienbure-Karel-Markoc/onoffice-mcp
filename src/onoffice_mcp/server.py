from __future__ import annotations

import json
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

from .client import OnOfficeError
from .tools import ALL_TOOLS, find

app: Server = Server("onoffice-mcp")


@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name=t["name"],
            description=t["description"],
            inputSchema=t["inputSchema"],
        )
        for t in ALL_TOOLS
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    tool = find(name)
    if tool is None:
        return [TextContent(type="text", text=json.dumps({"error": f"unknown tool: {name}"}))]
    try:
        result = tool["handler"](arguments or {})
    except OnOfficeError as e:
        return [TextContent(
            type="text",
            text=json.dumps({"error": str(e), "errorcode": e.errorcode}),
        )]
    except Exception as e:  # pragma: no cover
        return [TextContent(type="text", text=json.dumps({"error": f"{type(e).__name__}: {e}"}))]
    return [TextContent(type="text", text=json.dumps(result, ensure_ascii=False, default=str))]


async def serve() -> None:
    async with stdio_server() as (read, write):
        await app.run(read, write, app.create_initialization_options())
