from __future__ import annotations

from typing import Any

from ..client import CREATE, MODIFY, READ, get_client
from ._common import envelope

DEFAULT_FIELDS = ["description", "start_dt", "end_dt", "art", "note",
                  "assignedaddressids", "assignedobjectids", "status", "abgesagt",
                  "users", "ganztags", "ort"]


def _list(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    params: dict[str, Any] = {
        "datestart": args["date_from"],
        "dateend": args["date_to"],
        "data": args.get("fields") or DEFAULT_FIELDS,
        "listlimit": args.get("limit", 20),
    }
    if "user_ids" in args:
        params["users"] = args["user_ids"]
    else:
        params["allusers"] = True
    if args.get("show_confirmation_status"):
        params["showConfirmationStatus"] = True
    return envelope(c.call(READ, "calendar", params))


def _create(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    data: dict[str, Any] = {
        "start_dt": args["start_dt"],
        "end_dt": args["end_dt"],
        "description": args.get("description", ""),
        "ganztags": args.get("all_day", False),
        "note": args.get("note", ""),
        "private": args.get("private", "0"),
    }
    if "art" in args:
        data["art"] = args["art"]

    params: dict[str, Any] = {"data": data}
    if "user_ids" in args:
        params["subscribers"] = {"users": args["user_ids"]}
    if "address_ids" in args:
        params["relatedAddressIds"] = args["address_ids"]
    if "estate_id" in args:
        params["relatedEstateId"] = int(args["estate_id"])
    return envelope(c.call(CREATE, "calendar", params))


def _modify(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    return envelope(
        c.call(MODIFY, "calendar", {"data": args["data"]}, resourceid=str(args["appointment_id"]))
    )


def _cancel(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    return envelope(
        c.call(
            MODIFY,
            "calendar",
            {"data": {"abgesagt": True, "status": "canceled"}},
            resourceid=str(args["appointment_id"]),
        )
    )


TOOLS = [
    {
        "name": "calendar_list",
        "description": "List appointments in a date range. Defaults to all users; "
                       "pass user_ids to restrict.",
        "inputSchema": {
            "type": "object",
            "required": ["date_from", "date_to"],
            "properties": {
                "date_from": {"type": "string", "description": "YYYY-MM-DD"},
                "date_to": {"type": "string", "description": "YYYY-MM-DD"},
                "user_ids": {"type": "array", "items": {"type": "integer"}},
                "fields": {"type": "array", "items": {"type": "string"}},
                "show_confirmation_status": {"type": "boolean"},
                "limit": {"type": "integer", "default": 20, "maximum": 500},
            },
        },
        "handler": _list,
    },
    {
        "name": "calendar_create",
        "description": "Create an appointment. Link to address(es) and/or estate for CRM integration.",
        "inputSchema": {
            "type": "object",
            "required": ["start_dt", "end_dt"],
            "properties": {
                "start_dt": {"type": "string", "description": "YYYY-MM-DD HH:MM:SS"},
                "end_dt": {"type": "string"},
                "description": {"type": "string", "description": "Appointment title"},
                "art": {"type": "string", "description": "e.g. 'Besichtigung', 'Notartermin'"},
                "note": {"type": "string"},
                "all_day": {"type": "boolean"},
                "private": {"type": "string", "enum": ["0", "1"]},
                "user_ids": {"type": "array", "items": {"type": "integer"}},
                "address_ids": {"type": "array", "items": {"type": "integer"}},
                "estate_id": {"type": "integer"},
            },
        },
        "handler": _create,
    },
    {
        "name": "calendar_modify",
        "description": "Modify an existing appointment (pass any valid field in data).",
        "inputSchema": {
            "type": "object",
            "required": ["appointment_id", "data"],
            "properties": {
                "appointment_id": {"type": "integer"},
                "data": {"type": "object"},
            },
        },
        "handler": _modify,
    },
    {
        "name": "calendar_cancel",
        "description": "Cancel an appointment (sets abgesagt=true, status=canceled).",
        "inputSchema": {
            "type": "object",
            "required": ["appointment_id"],
            "properties": {"appointment_id": {"type": "integer"}},
        },
        "handler": _cancel,
    },
]
