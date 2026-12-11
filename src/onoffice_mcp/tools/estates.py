from __future__ import annotations

from typing import Any

from ..client import CREATE, GET, MODIFY, READ, get_client
from ._common import envelope


def _list(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    params: dict[str, Any] = {
        "data": args.get("fields")
        or ["Id", "objektart", "objekttyp", "ort", "plz", "kaufpreis", "kaltmiete",
            "wohnflaeche", "anzahl_zimmer", "vermarktungsart", "status"],
        "listlimit": args.get("limit", 20),
        "listoffset": args.get("offset", 0),
        "formatoutput": args.get("format_output", True),
    }
    if "filter" in args:
        params["filter"] = args["filter"]
    if "filter_id" in args:
        params["filterid"] = args["filter_id"]
    if "sort_by" in args:
        params["sortby"] = {args["sort_by"]: args.get("sort_order", "DESC")}
    if "geo" in args:
        params["georangesearch"] = args["geo"]
    return envelope(c.call(READ, "estate", params))


def _get(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    # Anders als bei Adressen kennt estate:read KEIN recordids — ein einzelnes
    # Objekt wird laut API-Doku über resourceid gelesen. Ein unbekannter
    # Parameter wird von onOffice stillschweigend ignoriert und lieferte hier
    # frueher die ungefilterte Gesamtliste.
    params = {
        "data": args.get("fields")
        or ["Id", "objekttitel", "objektart", "objekttyp", "ort", "plz", "strasse",
            "kaufpreis", "kaltmiete", "wohnflaeche", "anzahl_zimmer",
            "vermarktungsart", "status", "objektnr_extern"],
        "formatoutput": args.get("format_output", True),
    }
    return envelope(c.call(READ, "estate", params, resourceid=str(int(args["estate_id"]))))


def _quick_search(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    return envelope(c.call(GET, "search", {"input": args["query"]}, resourceid="estate"))


def _create(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    return envelope(c.call(CREATE, "estate", {"data": args["data"]}))


def _modify(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    return envelope(c.call(MODIFY, "estate", {"data": args["data"]}, resourceid=str(args["estate_id"])))


def _filters_list(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    return envelope(c.call(GET, "filters", {"module": "estate"}))


def _files_list(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    params: dict[str, Any] = {
        "estateid": int(args["estate_id"]),
        "listlimit": args.get("limit", 20),
    }
    if args.get("image_size"):
        params["includeImageUrl"] = args["image_size"]  # small|medium|original
    if args.get("show_publication_status"):
        params["showpublicationstatus"] = True
    return envelope(c.call(GET, "file", params, resourceid="estate"))


def _file_download(args: dict[str, Any]) -> dict[str, Any]:
    """Return the raw file (base64) for one file attached to an estate."""
    c = get_client()
    return envelope(
        c.call(
            GET,
            "file",
            {"estateid": int(args["estate_id"]), "fileid": int(args["file_id"])},
            resourceid="estate",
        )
    )


TOOLS = [
    {
        "name": "estate_list",
        "description": "List real estate objects with optional filter, geo-radius, and saved filter ID. "
                       "Default fields include id, type, city, price, area, rooms.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "fields": {"type": "array", "items": {"type": "string"}},
                "filter": {"type": "object", "description": "onOffice filter, e.g. {\"kaufpreis\":[{\"op\":\"<\",\"val\":500000}]}"},
                "filter_id": {"type": "integer", "description": "Use a saved enterprise filter"},
                "geo": {"type": "object", "description": "{country:DEU, zip:52062, radius:30}"},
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
        "name": "estate_get",
        "description": "Get a single estate with all or selected fields.",
        "inputSchema": {
            "type": "object",
            "required": ["estate_id"],
            "properties": {
                "estate_id": {"type": "integer"},
                "fields": {"type": "array", "items": {"type": "string"}},
                "format_output": {"type": "boolean", "default": True},
            },
        },
        "handler": _get,
    },
    {
        "name": "estate_quick_search",
        "description": "Fuzzy search over estate address, owner, external estate number.",
        "inputSchema": {
            "type": "object",
            "required": ["query"],
            "properties": {"query": {"type": "string"}},
        },
        "handler": _quick_search,
    },
    {
        "name": "estate_filters_list",
        "description": "List saved estate filters (preconfigured in onOffice enterprise).",
        "inputSchema": {"type": "object", "properties": {}},
        "handler": _filters_list,
    },
    {
        "name": "estate_create",
        "description": "Create a new estate record. Required minimum: objektart, vermarktungsart. "
                       "See get_field_schema for available fields.",
        "inputSchema": {
            "type": "object",
            "required": ["data"],
            "properties": {
                "data": {
                    "type": "object",
                    "description": "Flat object of field-value pairs, e.g. "
                                   "{objektart:'haus', vermarktungsart:'kauf', ort:'Aachen', plz:'52078', "
                                   "kaufpreis:'299000', anzahl_zimmer:'6'}",
                },
            },
        },
        "handler": _create,
    },
    {
        "name": "estate_modify",
        "description": "Update fields of an existing estate.",
        "inputSchema": {
            "type": "object",
            "required": ["estate_id", "data"],
            "properties": {
                "estate_id": {"type": "integer"},
                "data": {"type": "object"},
            },
        },
        "handler": _modify,
    },
    {
        "name": "estate_files_list",
        "description": "List all files (images, floorplans, documents) attached to an estate. "
                       "image_size=small|medium|original gives CDN image URLs.",
        "inputSchema": {
            "type": "object",
            "required": ["estate_id"],
            "properties": {
                "estate_id": {"type": "integer"},
                "image_size": {"type": "string", "enum": ["small", "medium", "original"]},
                "show_publication_status": {"type": "boolean"},
                "limit": {"type": "integer", "default": 20},
            },
        },
        "handler": _files_list,
    },
    {
        "name": "estate_file_download",
        "description": "Download a single estate file as base64 content.",
        "inputSchema": {
            "type": "object",
            "required": ["estate_id", "file_id"],
            "properties": {
                "estate_id": {"type": "integer"},
                "file_id": {"type": "integer"},
            },
        },
        "handler": _file_download,
    },
]
