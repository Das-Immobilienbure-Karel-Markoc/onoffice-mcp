from __future__ import annotations

from typing import Any

from ..client import GET, READ, get_client
from ._common import envelope


def _users_list(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    return envelope(c.call(GET, "users", {}))


def _user_photo(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    return envelope(
        c.call(READ, "userphoto", {"photosAsLinks": args.get("as_links", True)},
               resourceid=str(args["user_id"]))
    )


def _fields_schema(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    params: dict[str, Any] = {
        "labels": args.get("labels", True),
        "language": args.get("language", "DEU"),
        "modules": args["modules"],
    }
    if args.get("field_list"):
        params["fieldList"] = args["field_list"]
    if args.get("show_field_dependencies"):
        params["showfielddependencies"] = True
    if args.get("show_measure_format"):
        params["showFieldMeasureFormat"] = True
    return envelope(c.call(GET, "fields", params))


def _email_signature(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    params: dict[str, Any] = {"ishtml": args.get("html", True)}
    if "signature_id" in args:
        # Mit resourceid liefert onOffice den Inhalt genau dieser Signatur.
        rid = str(args["signature_id"])
    else:
        # Ohne resourceid entscheidet getdefaultsignature: false = Liste aller
        # Signaturen mit id und title, true = Inhalt der Standardsignatur.
        # resourceid darf hier NICHT gesetzt werden (auch nicht -1), sonst
        # liefert die API immer Inhalt statt Liste.
        rid = ""
        params["getdefaultsignature"] = args.get("default", False)
    return envelope(c.call(GET, "emailsignature", params, resourceid=rid))


def _email_template_folders(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    return envelope(c.call(GET, "emailtemplatefolders", {}))


def _email_templates(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    params: dict[str, Any] = {"type": "mail"}
    ids = args.get("template_ids")
    if ids:
        # Mit mailtemplateids liefert onOffice die vollen Records inklusive body.
        params["mailtemplateids"] = ids
    else:
        # Ohne IDs nur die Kurzliste (id, title, subject, folder) — sonst kaeme
        # der komplette HTML-Body aller Vorlagen zurueck (in Demo-Versionen ~1000).
        params["list"] = True
    if "folder_id" in args:
        params["folderid"] = args["folder_id"]
    if "category" in args:
        params["category"] = args["category"]

    out = envelope(c.call(GET, "templates", params))

    # Die API kennt keinen Titel- oder Sprachfilter, liefert aber sehr viele
    # Vorlagen. Deshalb hier clientseitig eindampfen.
    needle = str(args.get("title_contains", "")).strip().lower()
    lang = str(args.get("language", "")).strip().upper()
    if needle or lang:
        recs = out.get("records") or []
        out["records"] = [
            r for r in recs
            if (not needle or needle in str(r.get("title", "")).lower())
            and (not lang or str(r.get("language", "")).upper() == lang)
        ]
    return out


TOOLS = [
    {
        "name": "users_list",
        "description": "List onOffice users (employees) with id, username, name, email.",
        "inputSchema": {"type": "object", "properties": {}},
        "handler": _users_list,
    },
    {
        "name": "user_photo",
        "description": "Get a user's profile photo URL.",
        "inputSchema": {
            "type": "object",
            "required": ["user_id"],
            "properties": {
                "user_id": {"type": "integer"},
                "as_links": {"type": "boolean", "default": True,
                             "description": "True=CDN URL, False=base64"},
            },
        },
        "handler": _user_photo,
    },
    {
        "name": "fields_schema",
        "description": "Get the field schema for one or more modules (estate, address, task, "
                       "calendar, searchcriteria, agentslog). Use this to discover valid field "
                       "names and enum values before Create/Modify.",
        "inputSchema": {
            "type": "object",
            "required": ["modules"],
            "properties": {
                "modules": {"type": "array", "items": {"type": "string"}},
                "labels": {"type": "boolean", "default": True},
                "language": {"type": "string", "default": "DEU"},
                "field_list": {"type": "array", "items": {"type": "string"}},
                "show_field_dependencies": {"type": "boolean"},
                "show_measure_format": {"type": "boolean"},
            },
        },
        "handler": _fields_schema,
    },
    {
        "name": "email_signature_get",
        "description": "Get email signature(s) of the API user. Without signature_id: "
                       "returns the LIST of all signatures (id + title + isdefault, no content) "
                       "under records[0].elements.signature — use default=true to get the default "
                       "signature's content instead. With signature_id: returns that signature's "
                       "content. Two-step: list first, then fetch the one you need.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "signature_id": {"type": "integer", "description": "Fetch content of this signature (id from the list; -1 = customer default from settings)"},
                "default": {"type": "boolean", "default": False, "description": "Only without signature_id: true = content of the default signature, false = list of all signatures"},
                "html": {"type": "boolean", "default": True, "description": "true = HTML signature (incl. logo/markup), false = plain text"},
            },
        },
        "handler": _email_signature,
    },
    {
        "name": "email_template_folders",
        "description": "List available email template folders.",
        "inputSchema": {"type": "object", "properties": {}},
        "handler": _email_template_folders,
    },
    {
        "name": "email_templates_get",
        "description": "Get email templates. Without template_ids: short list "
                       "(id, title, subject, folder, language) — filter with title_contains "
                       "and/or language, since a version can hold hundreds of templates. "
                       "With template_ids: full records INCLUDING the HTML body, macros "
                       "(_Briefanrede, _ci_farbe1, _Signatur, ...) left intact. Two-step: "
                       "find the id via the list, then fetch that template's body.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "template_ids": {"type": "array", "items": {"type": "integer"}, "description": "Fetch these templates including body"},
                "folder_id": {"type": "integer", "description": "Restrict to one template folder (ids via email_template_folders)"},
                "title_contains": {"type": "string", "description": "Client-side filter on the title, case-insensitive (e.g. 'Blanko')"},
                "language": {"type": "string", "description": "Client-side filter on language code, e.g. 'DEU'"},
                "category": {"type": "string", "description": "onOffice mail category, e.g. 'Vorlage'"},
            },
        },
        "handler": _email_templates,
    },
]
