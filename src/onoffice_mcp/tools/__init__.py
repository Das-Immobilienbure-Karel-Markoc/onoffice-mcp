from __future__ import annotations

from typing import Any, Callable, TypedDict

from . import (
    addresses,
    agentslog,
    calendar,
    email,
    estates,
    files,
    matching,
    pdf,
    relations,
    searchcriteria,
    stammdaten,
    tasks,
)


class ToolDef(TypedDict):
    name: str
    description: str
    inputSchema: dict[str, Any]
    handler: Callable[[dict[str, Any]], Any]


ALL_TOOLS: list[ToolDef] = [
    *estates.TOOLS,
    *addresses.TOOLS,
    *agentslog.TOOLS,
    *calendar.TOOLS,
    *tasks.TOOLS,
    *matching.TOOLS,
    *searchcriteria.TOOLS,
    *files.TOOLS,
    *relations.TOOLS,
    *pdf.TOOLS,
    *email.TOOLS,
    *stammdaten.TOOLS,
]


def find(name: str) -> ToolDef | None:
    for t in ALL_TOOLS:
        if t["name"] == name:
            return t
    return None
