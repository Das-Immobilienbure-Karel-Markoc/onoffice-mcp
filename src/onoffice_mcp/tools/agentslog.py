from __future__ import annotations

from typing import Any

from ..client import CREATE, GET, READ, get_client
from ._common import envelope


DEFAULT_FIELDS = ["Datum", "Aktionsart", "Aktionstyp", "Bemerkung",
                  "Adress_nr", "Objekt_nr", "Benutzer", "mailDate"]


def _list(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    params: dict[str, Any] = {
        "data": args.get("fields") or DEFAULT_FIELDS,
        "listlimit": args.get("limit", 20),
        "listoffset": args.get("offset", 0),
        "sortby": {"Datum": args.get("sort_order", "DESC")},
    }
    if "filter" in args:
        params["filter"] = args["filter"]
    if "estate_ids" in args:
        params["estateid"] = args["estate_ids"]
    if "address_ids" in args:
        params["addressid"] = args["address_ids"]
    if args.get("full_mail"):
        params["fullmail"] = True
    return envelope(c.call(READ, "agentslog", params))


def _emails_for_contact(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    filt = {"Aktionsart": [{"op": "=", "val": "Email"}]}
    if args.get("direction"):
        filt["Aktionstyp"] = [{"op": "=", "val": args["direction"]}]
    params = {
        "data": DEFAULT_FIELDS + (["mailbody"] if args.get("full_mail", True) else []),
        "filter": filt,
        "addressid": [int(args["address_id"])],
        "fullmail": args.get("full_mail", True),
        "sortby": {"Datum": "DESC"},
        "listlimit": args.get("limit", 20),
    }
    return envelope(c.call(READ, "agentslog", params))


def _emails_for_estate(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    filt = {"Aktionsart": [{"op": "=", "val": "Email"}]}
    if args.get("direction"):
        filt["Aktionstyp"] = [{"op": "=", "val": args["direction"]}]
    params = {
        "data": DEFAULT_FIELDS + (["mailbody"] if args.get("full_mail", True) else []),
        "filter": filt,
        "estateid": [int(args["estate_id"])],
        "fullmail": args.get("full_mail", True),
        "sortby": {"Datum": "DESC"},
        "listlimit": args.get("limit", 20),
    }
    return envelope(c.call(READ, "agentslog", params))


def _actionkinds(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    return envelope(c.call(GET, "actionkindtypes", {}))


def _create(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    params: dict[str, Any] = {
        "actionkind": args["actionkind"],
        "actiontype": args.get("actiontype"),
        "note": args.get("note"),
    }
    if "address_ids" in args:
        params["addressids"] = args["address_ids"]
    if "estate_id" in args:
        params["estateid"] = int(args["estate_id"])
    if "user_id" in args:
        params["userid"] = int(args["user_id"])
    if "datetime" in args:
        params["datetime"] = args["datetime"]
    if "duration" in args:
        params["duration"] = int(args["duration"])
    if "project_id" in args:
        params["projectid"] = int(args["project_id"])
    params = {k: v for k, v in params.items() if v is not None}
    return envelope(c.call(CREATE, "agentslog", params))


TOOLS = [
    {
        "name": "agentslog_list",
        "description": "List agents-log activities (calls, appointments, emails, letters, SMS, WhatsApp). "
                       "Filter by address_ids, estate_ids, Aktionsart (e.g. 'Email', 'Telefonat'), "
                       "Aktionstyp ('Eingang'/'Ausgang'). Use full_mail=true to include mailbody HTML.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "fields": {"type": "array", "items": {"type": "string"}},
                "filter": {"type": "object"},
                "estate_ids": {"type": "array", "items": {"type": "integer"}},
                "address_ids": {"type": "array", "items": {"type": "integer"}},
                "full_mail": {"type": "boolean"},
                "sort_order": {"type": "string", "enum": ["ASC", "DESC"], "default": "DESC"},
                "limit": {"type": "integer", "default": 20, "maximum": 500},
                "offset": {"type": "integer", "default": 0},
            },
        },
        "handler": _list,
    },
    {
        "name": "agentslog_emails_for_contact",
        "description": "Read all email activity for a specific contact (full HTML body included).",
        "inputSchema": {
            "type": "object",
            "required": ["address_id"],
            "properties": {
                "address_id": {"type": "integer"},
                "direction": {"type": "string", "enum": ["Eingang", "Ausgang"]},
                "full_mail": {"type": "boolean", "default": True},
                "limit": {"type": "integer", "default": 20},
            },
        },
        "handler": _emails_for_contact,
    },
    {
        "name": "agentslog_emails_for_estate",
        "description": "Read all email activity associated with an estate.",
        "inputSchema": {
            "type": "object",
            "required": ["estate_id"],
            "properties": {
                "estate_id": {"type": "integer"},
                "direction": {"type": "string", "enum": ["Eingang", "Ausgang"]},
                "full_mail": {"type": "boolean", "default": True},
                "limit": {"type": "integer", "default": 20},
            },
        },
        "handler": _emails_for_estate,
    },
    {
        "name": "agentslog_actionkinds",
        "description": "List all Aktionsart/Aktionstyp combinations (18 kinds, e.g. Telefonat, Email, SMS, WhatsApp).",
        "inputSchema": {"type": "object", "properties": {}},
        "handler": _actionkinds,
    },
    {
        "name": "agentslog_create",
        "description": "Log a new activity (call, visit, email sent, note). Requires at least one of "
                       "address_ids or estate_id.",
        "inputSchema": {
            "type": "object",
            "required": ["actionkind"],
            "properties": {
                "actionkind": {"type": "string", "description": "e.g. 'Telefonat', 'Email', 'Termin'"},
                "actiontype": {"type": "string", "description": "e.g. 'eingehend', 'Ausgang', 'Besichtigung'"},
                "note": {"type": "string"},
                "address_ids": {"type": "array", "items": {"type": "integer"}},
                "estate_id": {"type": "integer"},
                "user_id": {"type": "integer"},
                "datetime": {"type": "string", "description": "Y-m-d H:i:s, defaults to now"},
                "duration": {"type": "integer", "description": "seconds"},
                "project_id": {"type": "integer"},
            },
        },
        "handler": _create,
    },
]
