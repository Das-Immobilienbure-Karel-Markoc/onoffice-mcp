from __future__ import annotations

from typing import Any

from ..client import GET, get_client
from ._common import envelope


def _qualified_suitors(args: dict[str, Any]) -> dict[str, Any]:
    """Server-side scored matching: new estate -> ranked list of interessenten.

    Returns KdNr, searchcriteria-id, percentage (100/75/50 — −25% per deviation),
    and deviated-field list. Note: geo/ort is not evaluated by the scorer unless
    marked as K.O. in the search profile.
    """
    c = get_client()
    return envelope(c.call(GET, "qualifiedsuitors", {"estatedata": args["estate_data"]}))


def _find_by_location(args: dict[str, Any]) -> dict[str, Any]:
    """Strict attribute match against all search criteria.

    Useful for geographic pre-filtering (e.g. everyone looking in 52068).
    """
    c = get_client()
    params: dict[str, Any] = {
        "searchdata": args["search_data"],
        "outputall": args.get("output_all", True),
        "limit": args.get("limit", 20),
        "offset": args.get("offset", 0),
    }
    if args.get("group_by_address") is not None:
        params["groupbyaddress"] = args["group_by_address"]
    if "output_fields" in args:
        params["outputfields"] = args["output_fields"]
    return envelope(c.call(GET, "search", params, resourceid="searchcriteria"))


def _cached_matches(args: dict[str, Any]) -> dict[str, Any]:
    """Read onOffice's internal estate<->address matching cache in batch."""
    c = get_client()
    return envelope(c.call(GET, "idsfromrelation", {
        "parentids": args["estate_ids"],
        "relationtype": "urn:onoffice-de-ns:smart:2.5:relationTypes:estate:address:matching",
    }))


TOOLS = [
    {
        "name": "matching_find_interessenten",
        "description": "Scored matching for a new/hypothetical estate. Returns ranked interessenten "
                       "with percentage and deviated-field list. Note: KO fields are hard filters; "
                       "ort/radius is NOT evaluated in scoring (pre-filter with matching_find_by_location).",
        "inputSchema": {
            "type": "object",
            "required": ["estate_data"],
            "properties": {
                "estate_data": {
                    "type": "object",
                    "description": "Estate attributes to match against, e.g. "
                                   "{plz, ort, vermarktungsart:'kauf', objektart:'haus', "
                                   "kaufpreis, wohnflaeche, anzahl_zimmer}",
                },
            },
        },
        "handler": _qualified_suitors,
    },
    {
        "name": "matching_find_by_location",
        "description": "Strict search-criteria lookup — all passed attributes must match. "
                       "Good for geographic pre-filter (pass only range_plz/range_ort).",
        "inputSchema": {
            "type": "object",
            "required": ["search_data"],
            "properties": {
                "search_data": {"type": "object"},
                "output_all": {"type": "boolean", "default": True},
                "output_fields": {"type": "array", "items": {"type": "string"}},
                "group_by_address": {"type": "boolean", "default": True},
                "limit": {"type": "integer", "default": 20},
                "offset": {"type": "integer", "default": 0},
            },
        },
        "handler": _find_by_location,
    },
    {
        "name": "matching_cached",
        "description": "Read onOffice's internal matching cache: which addresses are currently "
                       "matched to each estate. Batch-friendly.",
        "inputSchema": {
            "type": "object",
            "required": ["estate_ids"],
            "properties": {
                "estate_ids": {"type": "array", "items": {"type": "integer"}},
            },
        },
        "handler": _cached_matches,
    },
]
