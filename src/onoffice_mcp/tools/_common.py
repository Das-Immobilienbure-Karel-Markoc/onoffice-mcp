"""Shared helpers for tool modules.

Every tool handler returns a plain-Python structure (dict/list). The MCP server
serialises it to JSON for the caller. Keeping handlers free of MCP types keeps
them unit-testable.
"""

from __future__ import annotations

from typing import Any

from ..client import get_client


def envelope(result: dict[str, Any], fields: list[str] | None = None) -> dict[str, Any]:
    """Flatten an onOffice `results[0]` object into ``{meta, records}``.

    If ``fields`` is passed, non-dict elements are preserved as-is; dict elements
    are projected to those keys (plus ``id``).
    """
    client = get_client()
    meta = client.meta(result)
    records = client.records(result)

    flat: list[Any] = []
    for rec in records:
        if not isinstance(rec, dict):
            flat.append(rec)
            continue
        el = rec.get("elements")
        if isinstance(el, dict):
            if fields is not None:
                el = {k: el.get(k) for k in fields if k in el}
            flat.append({"id": rec.get("id"), **el})
        else:
            flat.append({"id": rec.get("id"), "elements": el})
    return {"meta": meta, "records": flat}


def filter_from(
    *,
    and_: dict[str, tuple[str, Any]] | None = None,
    raw: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build an onOffice filter dict. ``and_`` accepts ``{field: (op, val)}``."""
    f: dict[str, Any] = {}
    if raw:
        f.update(raw)
    if and_:
        for field, (op, val) in and_.items():
            f.setdefault(field, []).append({"op": op, "val": val})
    return f
