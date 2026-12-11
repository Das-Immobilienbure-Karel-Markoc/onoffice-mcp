"""End-to-end health check for an onOffice API user.

Probes every resourcetype the MCP exposes and reports per check:
  ✓ ok        — endpoint usable
  ✗ blocked   — onOffice account does not have the resourcetype enabled
  !          — call ran but returned an unexpected error (printed)

For destructive endpoints (create/modify/delete), the probe sends a deliberately
incomplete payload. If the API answers with a *validation* error we know the
resourcetype is configured for the user. Only ``errorcode 25`` ("missing
configuration for resourceType") proves the endpoint is closed.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import Any

from .console import prepare, rule, sym
from .client import (
    CREATE,
    DELETE,
    DO,
    GET,
    MODIFY,
    READ,
    OnOfficeClient,
    OnOfficeError,
)


@dataclass
class CheckResult:
    name: str
    status: str            # "ok" | "blocked" | "warn" | "skipped"
    detail: str = ""
    fix_hint: str = ""

    @property
    def icon(self) -> str:
        return {"ok": sym("ok"), "blocked": sym("fail"),
                "warn": sym("warn"), "skipped": sym("skip")}.get(self.status, "?")


def _probe(
    client: OnOfficeClient,
    name: str,
    actionid: str,
    resourcetype: str,
    parameters: dict[str, Any] | None = None,
    *,
    resourceid: str | int = "",
    accept_validation_error: bool = False,
    fix_hint: str = "",
) -> CheckResult:
    try:
        client.call(actionid, resourcetype, parameters or {}, resourceid=resourceid)
        return CheckResult(name, "ok")
    except OnOfficeError as e:
        if e.errorcode == 25:
            return CheckResult(
                name, "blocked",
                detail=e.message,
                fix_hint=fix_hint or _default_blocked_hint(resourcetype),
            )
        if accept_validation_error and e.errorcode in (
            18, 24, 51, 52, 54, 75, 77, 79, 80, 91, 98, 141, 143, 144, 152, 156,
            167, 172, 194, 257
        ):
            # Validation-style errors mean the endpoint accepted us; only the
            # data we sent was incomplete/wrong. Permissions are fine.
            return CheckResult(name, "ok", detail=f"validation only: {e.message}")
        return CheckResult(name, "warn", detail=f"errorcode {e.errorcode}: {e.message}")
    except Exception as e:  # pragma: no cover
        return CheckResult(name, "warn", detail=f"{type(e).__name__}: {e}")


def _default_blocked_hint(rt: str) -> str:
    return (
        "Das Modul '" + rt + "' ist fuer diesen API-User nicht freigeschaltet. "
        "Bitte onOffice-Support (apisupport@onoffice.de) bitten, den "
        "resourceType '" + rt + "' auf Account-Ebene zu aktivieren."
    )


def run_all(
    client: OnOfficeClient | None = None,
    *,
    include_write_probes: bool = True,
    allow_record_creation: bool = False,
) -> list[CheckResult]:
    """Run every check. Returns a list — caller decides how to render.

    ``include_write_probes=False`` lässt alle schreibenden Prüfungen weg.

    ``allow_record_creation`` prüft estate/address/task create mit einem leeren
    Datensatz statt mit einem ungültigen Feldnamen. Das beweist das Anlegen
    wirklich end-to-end, hinterlässt dafür aber je einen leeren Datensatz im
    Bestand. Standard ist aus: bei einem Kunden darf eine Einrichtungsprüfung
    keine Daten erzeugen.
    """
    c = client or OnOfficeClient()
    out: list[CheckResult] = []

    # ---------------------- AUTH (always first) ----------------------
    out.append(_probe(c, "Authentifizierung & HMAC", GET, "fields",
                      {"language": "DEU", "modules": ["estate"]},
                      fix_hint=("Token oder Secret falsch. Bitte aus onOffice "
                                "(Extras > Einstellungen > Benutzer > API-User > "
                                "'Alte Apps') neu generieren.")))

    # ---------------------- READ probes ----------------------
    out.append(_probe(c, "Objekte lesen (estate)", READ, "estate",
                      {"data": ["Id"], "listlimit": 1}))
    out.append(_probe(c, "Adressen lesen (address)", READ, "address",
                      {"data": ["KdNr"], "listlimit": 1}))
    out.append(_probe(c, "Aktivitäten/E-Mails lesen (agentslog)", READ, "agentslog",
                      {"data": ["Datum"], "listlimit": 1}))
    out.append(_probe(c, "Termine lesen (calendar)", READ, "calendar",
                      {"datestart": "2020-01-01", "dateend": "2030-12-31",
                       "allusers": True, "listlimit": 1}))
    out.append(_probe(c, "Aufgaben lesen (task)", READ, "task",
                      {"data": ["Betreff"], "listlimit": 1}))

    # ---------------------- GET probes ----------------------
    out.append(_probe(c, "User-Liste abfragen (users)", GET, "users", {}))
    out.append(_probe(c, "User-Foto abfragen (userphoto)", READ, "userphoto",
                      {"photosAsLinks": True}, resourceid="-1",
                      accept_validation_error=True))
    out.append(_probe(c, "Felder-Schema abfragen (fields)", GET, "fields",
                      {"language": "DEU", "modules": ["estate"]}))
    out.append(_probe(c, "Gespeicherte Filter (filters)", GET, "filters",
                      {"module": "estate"}))
    out.append(_probe(c, "Beziehungen lesen (idsfromrelation)", GET, "idsfromrelation",
                      {"parentids": [27],
                       "relationtype": "urn:onoffice-de-ns:smart:2.5:relationTypes:estate:address:owner"}))
    out.append(_probe(c, "Suche (search/address)", GET, "search",
                      {"input": "test"}, resourceid="address"))
    out.append(_probe(c, "Aktionsarten-Katalog (actionkindtypes)", GET, "actionkindtypes", {}))
    out.append(_probe(c, "Suchkriterien lesen (searchcriterias)", GET, "searchcriterias",
                      {"mode": "filter",
                       "filter": {"status": [{"op": "=", "val": 1}]},
                       "sortby": "creationdate", "sortorder": "DESC",
                       "listlimit": 1}))
    out.append(_probe(c, "Immo-Matching (qualifiedsuitors)", GET, "qualifiedsuitors",
                      {"estatedata": {"vermarktungsart": "kauf", "objektart": "haus"}}))
    out.append(_probe(c, "PDF-Exposé-Templates (templates)", GET, "templates",
                      {"type": "pdf"}))
    out.append(_probe(c, "E-Mail-Signatur (emailsignature)", GET, "emailsignature",
                      {"getdefaultsignature": False}))
    out.append(_probe(c, "E-Mail-Vorlagen-Ordner (emailtemplatefolders)", GET, "emailtemplatefolders", {}))
    out.append(_probe(c, "Adress-Vervollständigungs-Felder", GET, "addressCompletionFields", {}))
    out.append(_probe(c, "Dateien zum Objekt lesen (file/estate)", GET, "file",
                      {"estateid": 1, "listlimit": 1}, resourceid="estate",
                      accept_validation_error=True))
    out.append(_probe(c, "Dateien zur Adresse lesen (file/address)", GET, "file",
                      {"addressid": 1, "listlimit": 1}, resourceid="address",
                      accept_validation_error=True))

    if not include_write_probes:
        return out

    # ---------------------- WRITE probes (validation-only) ----------------------
    # Bei modify/delete auf eine nicht existierende ID und bei den unten
    # folgenden create-Aufrufen antwortet onOffice mit einem Validierungsfehler,
    # ohne etwas zu speichern. Das beweist die Berechtigung gefahrlos.
    #
    # NICHT für estate/address/task create: dort akzeptiert onOffice einen
    # leeren Datensatz und legt ihn tatsächlich an (gemessen: errorcode 0 plus
    # neue ID, Bestandszähler steigt). Diese drei laufen deshalb nur auf
    # ausdrückliche Anforderung — siehe allow_record_creation.
    out.append(_probe(c, "Objekte bearbeiten (estate modify)", MODIFY, "estate",
                      {"data": {}}, resourceid="0", accept_validation_error=True))
    out.append(_probe(c, "Adressen bearbeiten (address modify)", MODIFY, "address",
                      {}, resourceid="0", accept_validation_error=True))
    out.append(_probe(c, "Termine anlegen (calendar create)", CREATE, "calendar",
                      {"data": {}}, accept_validation_error=True))
    out.append(_probe(c, "Termine bearbeiten (calendar modify)", MODIFY, "calendar",
                      {"data": {}}, resourceid="0", accept_validation_error=True))
    out.append(_probe(c, "Aufgaben bearbeiten (task modify)", MODIFY, "task",
                      {"data": {}}, resourceid="0", accept_validation_error=True))
    out.append(_probe(c, "Aktivitäten anlegen (agentslog create)", CREATE, "agentslog",
                      {}, accept_validation_error=True))
    out.append(_probe(c, "Suchprofile anlegen (searchcriteria create)", CREATE, "searchcriteria",
                      {"addressid": "0", "data": {}}, accept_validation_error=True))
    out.append(_probe(c, "Suchprofile bearbeiten (searchcriteria modify)", MODIFY, "searchcriteria",
                      {"data": {}}, resourceid="0", accept_validation_error=True))
    out.append(_probe(c, "Suchprofile löschen (searchcriteria delete)", DELETE, "searchcriteria",
                      {}, resourceid="0", accept_validation_error=True))
    out.append(_probe(c, "Datei-Upload (uploadfile)", DO, "uploadfile",
                      {"data": "", "module": "tmpUpload"}, accept_validation_error=True))
    out.append(_probe(c, "PDF-Exposé erzeugen (pdf)", GET, "pdf",
                      {"estateid": 1, "template": "invalid"}, accept_validation_error=True))
    out.append(_probe(c, "E-Mail versenden (sendmail)", DO, "sendmail",
                      {"emailidentity": "invalid@example.invalid"},
                      accept_validation_error=True,
                      fix_hint="sendmail-Feature ist da, aber als Absender muss eine "
                               "in onOffice konfigurierte E-Mail-Identity genutzt werden."))

    # ---------------- create-Prüfungen ohne Datensatz im Bestand ---------------
    # Einen LEEREN Datensatz lehnt onOffice bei estate/address/task nicht ab,
    # sondern legt ihn an (gemessen: errorcode 0 plus neue ID, Zähler steigt).
    # Ein unbekannter Feldname scheitert dagegen an der Feldvalidierung, bevor
    # gespeichert wird — damit ist die Berechtigung geprüft und der Bestand
    # bleibt unberührt.
    bogus = "__onoffice_mcp_pruefung__"
    create_probes = [
        # (Name, resourcetype, gefahrlose Parameter, anlegende Parameter)
        ("Objekte anlegen (estate create)", "estate",
         {"data": {bogus: "1"}}, {"data": {}}),
        ("Adressen anlegen (address create)", "address",
         {bogus: "1"}, {}),
        ("Aufgaben anlegen (task create)", "task",
         {"data": {bogus: "1"}}, {"data": {}}),
    ]
    for name, rt, safe_params, creating_params in create_probes:
        params = creating_params if allow_record_creation else safe_params
        out.append(_probe(c, name, CREATE, rt, params, accept_validation_error=True))

    return out


def render(results: list[CheckResult]) -> str:
    ok = sum(1 for r in results if r.status == "ok")
    blocked = sum(1 for r in results if r.status == "blocked")
    warn = sum(1 for r in results if r.status == "warn")

    line = rule(59)
    lines = [
        "",
        line,
        "  onOffice MCP - Health-Check",
        line,
    ]
    for r in results:
        lines.append(f"  {r.icon} {r.name}")
        if r.detail and r.status != "ok":
            lines.append(f"      {r.detail}")
        if r.fix_hint:
            lines.append(f'      {sym("arrow")} {r.fix_hint}')
    lines += [
        line,
        f"  {ok}x ok     {blocked}x blockiert     {warn}x Warnung",
        line,
        "",
    ]
    if blocked:
        lines += [
            "Blockierte Module brauchen eine Freischaltung über den onOffice-",
            "Support (apisupport@onoffice.de). Beispiel-Nachricht:",
            "",
            "    Hallo onOffice-API-Support,",
            "    bitte aktiviert für unseren API-User folgende resourceTypes",
            "    auf Account-Ebene: <Liste der blockierten Module>.",
            "    Vielen Dank.",
            "",
        ]
    return "\n".join(lines)


def main() -> int:
    prepare()
    include_writes = "--no-write-checks" not in sys.argv
    allow_creation = "--allow-test-records" in sys.argv
    try:
        results = run_all(include_write_probes=include_writes,
                          allow_record_creation=allow_creation)
    except RuntimeError as e:
        print(f"\nFehler: {e}\n"
              "Bitte zuerst 'onoffice-mcp-setup' ausführen — danach findet der "
              "Doctor die Zugangsdaten von allein.\n", file=sys.stderr)
        return 2
    print(render(results))
    return 0 if not any(r.status == "blocked" for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
