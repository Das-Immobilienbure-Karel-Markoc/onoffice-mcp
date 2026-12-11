from __future__ import annotations

from typing import Any

from ..client import CREATE, DELETE, GET, MODIFY, get_client
from ._common import envelope


def _by_contact(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    mode = "external" if args.get("use_kdnr") else "internal"
    return envelope(c.call(GET, "searchcriterias", {"mode": mode, "ids": args["ids"]}))


def _by_id(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    return envelope(c.call(GET, "searchcriterias", {"mode": "searchcriteria", "ids": args["ids"]}))


def _active_list(args: dict[str, Any]) -> dict[str, Any]:
    """List all active search criteria. sortby is mandatory in filter mode."""
    c = get_client()
    return envelope(c.call(GET, "searchcriterias", {
        "mode": "filter",
        "filter": {"status": [{"op": "=", "val": 1 if args.get("active_only", True) else 0}]},
        "sortby": args.get("sort_by", "creationdate"),
        "sortorder": args.get("sort_order", "DESC"),
        "listlimit": args.get("limit", 100),
        "listoffset": args.get("offset", 0),
    }))


def _create(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    return envelope(c.call(CREATE, "searchcriteria", {
        "addressid": str(args["address_id"]),
        "data": args["data"],
    }))


def _modify(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    return envelope(
        c.call(MODIFY, "searchcriteria", {"data": args["data"]}, resourceid=str(args["searchcriteria_id"]))
    )


def _delete(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    return envelope(
        c.call(DELETE, "searchcriteria", {}, resourceid=str(args["searchcriteria_id"]))
    )


TOOLS = [
    {
        "name": "searchcriteria_by_contact",
        "description": "Read search criteria linked to contacts. Pass address IDs or KdNrs (set use_kdnr=true).",
        "inputSchema": {
            "type": "object",
            "required": ["ids"],
            "properties": {
                "ids": {"type": "array", "items": {"type": "integer"}},
                "use_kdnr": {"type": "boolean", "default": False},
            },
        },
        "handler": _by_contact,
    },
    {
        "name": "searchcriteria_by_id",
        "description": "Read specific search criteria by their IDs.",
        "inputSchema": {
            "type": "object",
            "required": ["ids"],
            "properties": {
                "ids": {"type": "array", "items": {"type": "integer"}},
            },
        },
        "handler": _by_id,
    },
    {
        "name": "searchcriteria_active_list",
        "description": "List active (or inactive) search criteria account-wide.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "active_only": {"type": "boolean", "default": True},
                "sort_by": {"type": "string", "default": "creationdate"},
                "sort_order": {"type": "string", "enum": ["ASC", "DESC"], "default": "DESC"},
                "limit": {"type": "integer", "default": 100},
                "offset": {"type": "integer", "default": 0},
            },
        },
        "handler": _active_list,
    },
    {
        "name": "searchcriteria_create",
        "description": "Create a search profile linked to a contact. Fields: vermarktungsart, objektart, "
                       "range_plz, range_ort, range (km), kaufpreis__von/bis, kaltmiete__von/bis, "
                       "range_wohnflaeche ([min, max] array), range_anzahl_zimmer …",
        "inputSchema": {
            "type": "object",
            "required": ["address_id", "data"],
            "properties": {
                "address_id": {"type": "integer"},
                "data": {"type": "object"},
            },
        },
        "handler": _create,
    },
    {
        "name": "searchcriteria_modify",
        "description": "Modify a search profile. Note: sys_status (active), sys_ko (KO array), "
                       "sysExpiryDate are the internal field names for Modify.",
        "inputSchema": {
            "type": "object",
            "required": ["searchcriteria_id", "data"],
            "properties": {
                "searchcriteria_id": {"type": "integer"},
                "data": {"type": "object"},
            },
        },
        "handler": _modify,
    },
    {
        "name": "searchcriteria_delete",
        "description": "Delete a search profile.",
        "inputSchema": {
            "type": "object",
            "required": ["searchcriteria_id"],
            "properties": {"searchcriteria_id": {"type": "integer"}},
        },
        "handler": _delete,
    },
]
