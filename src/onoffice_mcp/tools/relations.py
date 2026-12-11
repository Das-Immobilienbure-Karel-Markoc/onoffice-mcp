from __future__ import annotations

from typing import Any

from ..client import CREATE, DELETE, GET, get_client
from ._common import envelope


# Shorthand aliases to avoid having to remember the URN in every call.
RELATION_ALIASES: dict[str, str] = {
    "owner":             "urn:onoffice-de-ns:smart:2.5:relationTypes:estate:address:owner",
    "buyer":             "urn:onoffice-de-ns:smart:2.5:relationTypes:estate:address:buyer",
    "renter":            "urn:onoffice-de-ns:smart:2.5:relationTypes:estate:address:renter",
    "interested":        "urn:onoffice-de-ns:smart:2.5:relationTypes:estate:address:interested",
    "contact_person":    "urn:onoffice-de-ns:smart:2.5:relationTypes:estate:address:contactPerson",
    "matching":          "urn:onoffice-de-ns:smart:2.5:relationTypes:estate:address:matching",
    "address_file":      "urn:onoffice-de-ns:smart:2.5:relationTypes:address:file:attachment",
    "address_searchcriteria": "urn:onoffice-de-ns:smart:2.5:relationTypes:address:searchcriteria",
    "address_officer":   "urn:onoffice-de-ns:smart:2.5:relationTypes:address:user:officer",
    "estate_officer":    "urn:onoffice-de-ns:smart:2.5:relationTypes:estate:user:officer",
    "estate_titelbild":  "urn:onoffice-de-ns:smart:2.5:relationTypes:estate:file:titelbild",
    "estate_grundriss":  "urn:onoffice-de-ns:smart:2.5:relationTypes:estate:file:grundriss",
    "estate_foto":       "urn:onoffice-de-ns:smart:2.5:relationTypes:estate:file:foto",
    "estate_all_files":  "urn:onoffice-de-ns:smart:2.5:relationTypes:estate:allFiles",
    "task_address":      "urn:onoffice-de-ns:smart:2.5:relationTypes:task:address",
    "task_estate":       "urn:onoffice-de-ns:smart:2.5:relationTypes:task:estate",
}


def _resolve(args: dict[str, Any]) -> str:
    rt = args.get("relation_type")
    if rt in RELATION_ALIASES:
        return RELATION_ALIASES[rt]
    return args["relation_type"]


def _get(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    params: dict[str, Any] = {"relationtype": _resolve(args)}
    if "parent_ids" in args:
        params["parentids"] = args["parent_ids"]
    if "child_ids" in args:
        params["childids"] = args["child_ids"]
    return envelope(c.call(GET, "idsfromrelation", params))


def _create(args: dict[str, Any]) -> dict[str, Any]:
    """Eine Verknuepfung anlegen, z.B. eine Adresse als Eigentuemer an ein Objekt.

    Die `relation`-Ressource nimmt **Einzel-IDs** (`parentid`/`childid`), nicht die
    Listen-Form `parentids`/`childids` der Leseseite — mit Listen scheitert der Aufruf.
    Die Richtung steckt im Relationstyp: bei `owner` ist das Objekt der Parent und die
    Adresse das Child (verifiziert 04.09.2026 an der kyl.immo-Demo).
    """
    c = get_client()
    return envelope(c.call(CREATE, "relation", {
        "relationtype": _resolve(args),
        "parentid": int(args["parent_id"]),
        "childid": int(args["child_id"]),
    }))


def _delete(args: dict[str, Any]) -> dict[str, Any]:
    """Eine Verknuepfung wieder entfernen. Gleiche Parameterform wie beim Anlegen."""
    c = get_client()
    return envelope(c.call(DELETE, "relation", {
        "relationtype": _resolve(args),
        "parentid": int(args["parent_id"]),
        "childid": int(args["child_id"]),
    }))


_RICHTUNG = (
    "Direction follows the relation type: for 'owner', 'buyer', 'renter', "
    "'interested' and 'contact_person' the estate is the parent and the address "
    "the child; for 'address_officer'/'estate_officer' the address/estate is the "
    "parent and the user the child."
)


TOOLS = [
    {
        "name": "relations_get",
        "description": "Read relations between modules in either direction. "
                       "Use the alias in relation_type, e.g. 'owner', 'interested', 'estate_titelbild', "
                       "'address_file', 'matching', or pass the full URN.",
        "inputSchema": {
            "type": "object",
            "required": ["relation_type"],
            "properties": {
                "relation_type": {"type": "string"},
                "parent_ids": {"type": "array", "items": {"type": "integer"}},
                "child_ids": {"type": "array", "items": {"type": "integer"}},
            },
        },
        "handler": _get,
    },
    {
        "name": "relation_create",
        "description": (
            "Create a relation between two records — this is how an address is linked "
            "to an estate as its owner (relation_type 'owner'). " + _RICHTUNG +
            " Use the same aliases as relations_get, or pass the full URN."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["relation_type", "parent_id", "child_id"],
            "properties": {
                "relation_type": {"type": "string"},
                "parent_id": {"type": "integer"},
                "child_id": {"type": "integer"},
            },
        },
        "handler": _create,
    },
    {
        "name": "relation_delete",
        "description": (
            "Remove a relation between two records. " + _RICHTUNG +
            " Deleting a relation does not delete either record."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["relation_type", "parent_id", "child_id"],
            "properties": {
                "relation_type": {"type": "string"},
                "parent_id": {"type": "integer"},
                "child_id": {"type": "integer"},
            },
        },
        "handler": _delete,
    },
]
