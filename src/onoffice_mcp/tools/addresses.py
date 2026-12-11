from __future__ import annotations

from typing import Any

from ..client import CREATE, GET, MODIFY, READ, get_client
from ._common import envelope


def _list(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    params: dict[str, Any] = {
        "data": args.get("fields")
        or ["KdNr", "Name", "Vorname", "Email", "Telefon1", "Ort", "Aenderung"],
        "listlimit": args.get("limit", 20),
        "listoffset": args.get("offset", 0),
        "formatoutput": args.get("format_output", True),
    }
    if "filter" in args:
        params["filter"] = args["filter"]
    if "record_ids" in args:
        params["recordids"] = args["record_ids"]
    if "sort_by" in args:
        params["sortby"] = {args["sort_by"]: args.get("sort_order", "DESC")}
    return envelope(c.call(READ, "address", params))


def _get(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    params = {
        "recordids": [int(args["address_id"])],
        "data": args.get("fields") or [],
        "formatoutput": args.get("format_output", True),
    }
    return envelope(c.call(READ, "address", params))


def _search_fuzzy(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    params: dict[str, Any] = {"input": args["query"]}
    if args.get("include_contactdata"):
        params["includecontactdata"] = True
    if args.get("case_sensitive"):
        params["casesensitive"] = True
    if args.get("limit"):
        params["listlimit"] = args["limit"]
    return envelope(c.call(GET, "search", params, resourceid="address"))


def _create(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    params: dict[str, Any] = {**args["data"]}
    if "check_duplicate" in args:
        params["checkDuplicate"] = args["check_duplicate"]
    if "no_override_by_duplicate" in args:
        params["noOverrideByDuplicate"] = args["no_override_by_duplicate"]
    return envelope(c.call(CREATE, "address", params))


def _modify(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    return envelope(
        c.call(MODIFY, "address", args["data"], resourceid=str(args["address_id"]))
    )


def _files_list(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    params: dict[str, Any] = {
        "addressid": int(args["address_id"]),
        "listlimit": args.get("limit", 20),
    }
    if args.get("image_size"):
        params["includeImageUrl"] = args["image_size"]
    return envelope(c.call(GET, "file", params, resourceid="address"))


def _file_download(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    return envelope(
        c.call(
            GET,
            "file",
            {"addressid": int(args["address_id"]), "fileid": int(args["file_id"])},
            resourceid="address",
        )
    )


TOOLS = [
    {
        "name": "address_list",
        "description": "List address/contact records with optional filter.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "fields": {"type": "array", "items": {"type": "string"}},
                "filter": {"type": "object"},
                "record_ids": {"type": "array", "items": {"type": "integer"}},
                "sort_by": {"type": "string"},
                "sort_order": {"type": "string", "enum": ["ASC", "DESC"]},
                "limit": {"type": "integer", "default": 20, "maximum": 500},
                "offset": {"type": "integer", "default": 0},
                "format_output": {"type": "boolean", "default": True},
            },
        },
        "handler": _list,
    },
    {
        "name": "address_get",
        "description": "Get a single address with selected fields (131 available).",
        "inputSchema": {
            "type": "object",
            "required": ["address_id"],
            "properties": {
                "address_id": {"type": "integer"},
                "fields": {"type": "array", "items": {"type": "string"}},
                "format_output": {"type": "boolean", "default": True},
            },
        },
        "handler": _get,
    },
    {
        "name": "address_search_fuzzy",
        "description": "Fuzzy search over firstname, surname, company, email, customer number (KdNr). "
                       "Multiple terms are AND-combined.",
        "inputSchema": {
            "type": "object",
            "required": ["query"],
            "properties": {
                "query": {"type": "string"},
                "include_contactdata": {"type": "boolean", "description": "Also match phone/email fields"},
                "case_sensitive": {"type": "boolean"},
                "limit": {"type": "integer"},
            },
        },
        "handler": _search_fuzzy,
    },
    {
        "name": "address_create",
        "description": "Create a new contact. Duplicate detection available via check_duplicate flag.",
        "inputSchema": {
            "type": "object",
            "required": ["data"],
            "properties": {
                "data": {
                    "type": "object",
                    "description": "Flat object with fields: Name, Vorname, Email, Telefon1, Status, newsletter_aktiv (0-4), Land (ISO3), Benutzer",
                },
                "check_duplicate": {"type": "boolean"},
                "no_override_by_duplicate": {"type": "boolean"},
            },
        },
        "handler": _create,
    },
    {
        "name": "address_modify",
        "description": "Update fields of an address.",
        "inputSchema": {
            "type": "object",
            "required": ["address_id", "data"],
            "properties": {
                "address_id": {"type": "integer"},
                "data": {"type": "object"},
            },
        },
        "handler": _modify,
    },
    {
        "name": "address_files_list",
        "description": "List files attached to an address.",
        "inputSchema": {
            "type": "object",
            "required": ["address_id"],
            "properties": {
                "address_id": {"type": "integer"},
                "image_size": {"type": "string", "enum": ["small", "medium", "original"]},
                "limit": {"type": "integer", "default": 20},
            },
        },
        "handler": _files_list,
    },
    {
        "name": "address_file_download",
        "description": "Download a single address file as base64.",
        "inputSchema": {
            "type": "object",
            "required": ["address_id", "file_id"],
            "properties": {
                "address_id": {"type": "integer"},
                "file_id": {"type": "integer"},
            },
        },
        "handler": _file_download,
    },
]
