from __future__ import annotations

from typing import Any

from ..client import CREATE, MODIFY, READ, get_client
from ._common import envelope

DEFAULT_FIELDS = ["Betreff", "Aufgabe", "Status", "Prio", "Deadline",
                  "Verantwortung", "Bearbeiter", "Art", "Eintragsdatum"]


def _list(args: dict[str, Any]) -> dict[str, Any]:
    """Aufgaben lesen.

    Die `task`-Ressource ist in drei Punkten anders als die uebrigen Module, und
    jeder davon hat hier schon einmal falsche Ergebnisse erzeugt:

    1. Sie kennt **keine** Offset-Pagination. `listoffset`, `offset` und `sortby`
       werden mit Fehler 144 ("Invalid field in input data") abgelehnt — der
       Aufruf schlaegt also komplett fehl, statt nur den Parameter zu ignorieren.
       Geblaettert wird per Keyset ueber `after_id`: Records kommen nach `Nr`
       aufsteigend, die naechste Seite holt `Nr > letzte-ID`.
    2. `relatedAddressId` / `relatedEstateId` **filtern nicht**. Sie schalten nur
       das gleichnamige Response-Element frei (ein Array). Wer sie als Filter
       versteht, bekommt schlicht alle Aufgaben zurueck. Deshalb wird hier
       nachtraeglich in Python gefiltert.
    3. `Status` ist ein varchar und wird per **Label** gefiltert
       (z.B. `{"Status": [{"op": "!=", "val": "Erledigt"}]}`); die beim Anlegen
       verwendeten Zahlen 1-8 liefern null Treffer.
    """
    c = get_client()
    felder = list(args.get("fields") or DEFAULT_FIELDS)
    adr_id = args.get("related_address_id")
    est_id = args.get("related_estate_id")

    # Die Bezugs-Elemente NICHT in `data` anfordern — dort quittiert die API sie mit
    # Fehler 144 ("Invalid field in input data"). Sie erscheinen im Response allein
    # dadurch, dass relatedAddressId/relatedEstateId als Parameter gesetzt sind.

    limit = int(args.get("limit", 20))
    params: dict[str, Any] = {"data": felder, "listlimit": limit}

    filt: dict[str, Any] = dict(args.get("filter") or {})
    if args.get("after_id") is not None:
        filt.setdefault("Nr", []).append({"op": ">", "val": int(args["after_id"])})
    if filt:
        params["filter"] = filt
    if adr_id is not None:
        params["relatedAddressId"] = int(adr_id)
    if est_id is not None:
        params["relatedEstateId"] = int(est_id)

    out = envelope(c.call(READ, "task", params))
    seite = out["records"]

    # `cntabsolute` spiegelt bei Tasks nur die Seitengroesse, nicht die Gesamtzahl.
    # Ob es weitergeht, sagt allein "Seite war voll" — und zwar VOR dem Nachfiltern,
    # sonst beendet ein weggefilterter Record das Blaettern zu frueh.
    ids = [int(r["id"]) for r in seite if r.get("id") is not None]
    meta = dict(out.get("meta") or {})
    meta["has_more"] = len(seite) >= limit
    meta["next_after_id"] = max(ids, default=None)

    if adr_id is not None or est_id is not None:
        out["records"] = [r for r in seite if _bezug_passt(r, adr_id, est_id)]
        meta["filtered_client_side"] = True

    out["meta"] = meta
    return out


def _bezug_passt(rec: dict[str, Any], adr_id: Any, est_id: Any) -> bool:
    """Prueft die client-seitige Zuordnung; die Response-Elemente sind Arrays."""
    def enthaelt(feld: str, wanted: Any) -> bool:
        val = rec.get(feld)
        if val is None or wanted is None:
            return False
        werte = val if isinstance(val, list) else [val]
        return str(int(wanted)) in {str(w) for w in werte}

    if adr_id is not None and not enthaelt("relatedAddressId", adr_id):
        return False
    if est_id is not None and not enthaelt("relatedEstateId", est_id):
        return False
    return True


def _create(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    params: dict[str, Any] = {"data": args["data"]}
    if "related_address_id" in args:
        params["relatedAddressId"] = int(args["related_address_id"])
    if "related_estate_id" in args:
        params["relatedEstateId"] = int(args["related_estate_id"])
    if "responsibility_by_group" in args:
        params["responsibilityByGroup"] = args["responsibility_by_group"]
    return envelope(c.call(CREATE, "task", params))


def _modify(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    return envelope(
        c.call(MODIFY, "task", {"data": args["data"]}, resourceid=str(args["task_id"]))
    )


def _mark_done(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    return envelope(
        c.call(MODIFY, "task", {"data": {"Status": 3, "erledigt": True}},
               resourceid=str(args["task_id"]))
    )


TOOLS = [
    {
        "name": "task_list",
        "description": (
            "List tasks, optionally filtered or restricted to one address/estate. "
            "Paging is keyset-based, NOT offset-based: the task resource rejects "
            "listoffset/offset/sortby outright (error 144). Pass the meta.next_after_id "
            "of the previous page as after_id, and keep going while meta.has_more is true. "
            "Status is filtered by its LABEL (e.g. {\"Status\":[{\"op\":\"!=\",\"val\":\"Erledigt\"}]}) — "
            "the numbers 1-8 used on create match nothing. Art comes back as a database id "
            "(e.g. 167 = To Do), not a name. related_address_id/related_estate_id are filtered "
            "client-side because onOffice ignores them as filters; meta.filtered_client_side "
            "flags that."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "fields": {"type": "array", "items": {"type": "string"}},
                "filter": {"type": "object"},
                "related_address_id": {"type": "integer"},
                "related_estate_id": {"type": "integer"},
                "limit": {"type": "integer", "default": 20},
                "after_id": {
                    "type": "integer",
                    "description": "Keyset cursor: return only tasks with Nr greater than this.",
                },
            },
        },
        "handler": _list,
    },
    {
        "name": "task_create",
        "description": "Create a task. Fields (use DE names): Betreff, Aufgabe, Prio (1-5), "
                       "Status (1-8), Deadline, Verantwortung (username), Bearbeiter, Art.",
        "inputSchema": {
            "type": "object",
            "required": ["data"],
            "properties": {
                "data": {"type": "object"},
                "related_address_id": {"type": "integer"},
                "related_estate_id": {"type": "integer"},
                "responsibility_by_group": {"type": "boolean"},
            },
        },
        "handler": _create,
    },
    {
        "name": "task_modify",
        "description": "Modify any task field.",
        "inputSchema": {
            "type": "object",
            "required": ["task_id", "data"],
            "properties": {
                "task_id": {"type": "integer"},
                "data": {"type": "object"},
            },
        },
        "handler": _modify,
    },
    {
        "name": "task_mark_done",
        "description": "Convenience: mark a task as completed (Status=3, erledigt=true).",
        "inputSchema": {
            "type": "object",
            "required": ["task_id"],
            "properties": {"task_id": {"type": "integer"}},
        },
        "handler": _mark_done,
    },
]
