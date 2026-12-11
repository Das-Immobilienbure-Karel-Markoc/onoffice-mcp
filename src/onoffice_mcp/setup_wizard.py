"""Interaktives Setup: Zugangsdaten abfragen, prüfen, Claude Code anbinden, Health-Check.

Der Wizard trägt den MCP-Server selbst ein. Handarbeit an JSON-Dateien entfällt
damit — das war die häufigste Fehlerquelle bei der Einrichtung.

Zwei Wege, in dieser Reihenfolge:

1. über `claude mcp add-json`, wenn die Claude-CLI vorhanden ist (sie kennt die
   Scopes und schreibt an die richtige Stelle),
2. sonst direkt in `~/.claude.json` (User-Scope). Wer nur die Claude-Desktop-App
   installiert hat, hat kein `claude`-Kommando — bei Kunden ist das der
   Normalfall. Früher wurde der Eintrag dann mit einer leicht zu überlesenden
   Warnung übersprungen; die Installation sah erfolgreich aus, aber Claude kannte
   die Tools nicht (Kundenfall 05.08.2026).
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from .client import OnOfficeClient, OnOfficeError
from .console import prepare, rule, sym
from .config import env_path_for, server_binary, write_env_file
from .healthcheck import render, run_all

SEP = "=" * 60


def _prompt(label: str, *, secret: bool = False, validator=None) -> str:
    while True:
        if secret:
            value = getpass.getpass(f"{label}: ").strip()
        else:
            value = input(f"{label}: ").strip()
        if not value:
            print(f"  {sym('arrow')} leer, bitte erneut.")
            continue
        if validator:
            err = validator(value)
            if err:
                print(f"  {sym('arrow')} {err}")
                continue
        return value


def _len_validator(expected: int):
    def v(value: str):
        if len(value) != expected:
            return f"Erwartete Länge: {expected} Zeichen, eingegeben: {len(value)}."
        if not all(c in "0123456789abcdefABCDEF" for c in value):
            return "Enthält Zeichen, die kein Hexadezimal sind — versehentlich mitkopiert?"
        return None
    return v


def _ask_yes_no(question: str, *, default: bool = False) -> bool:
    suffix = "[J/n]" if default else "[j/N]"
    while True:
        answer = input(f"{question} {suffix}: ").strip().lower()
        if not answer:
            return default
        if answer in ("j", "ja", "y", "yes"):
            return True
        if answer in ("n", "nein", "no"):
            return False


def _claude_bin() -> str | None:
    """Voller Pfad zur Claude-CLI.

    Unter Windows ist `claude` ein `.cmd`-Shim aus npm — den findet
    `subprocess` nur über den von `shutil.which` aufgelösten vollen Pfad,
    ein nackter Befehlsname wirft dort FileNotFoundError.
    """
    return shutil.which("claude")


def _server_exists(claude: str, name: str) -> bool:
    """Prüft, ob in Claude Code schon ein Server mit diesem Namen steht.

    `claude mcp get` beendet sich auch bei einem unbekannten Namen mit 0,
    deshalb wird die Ausgabe ausgewertet und nicht der Exit-Code.
    """
    try:
        proc = subprocess.run(
            [claude, "mcp", "get", name],
            capture_output=True, text=True, timeout=120,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return "No MCP server found" not in (proc.stdout + proc.stderr)


def _server_entry(env_path: Path) -> dict:
    """Der Config-Block für Claude Code.

    Die Zugangsdaten stehen absichtlich NICHT hier, sondern nur in der
    600-geschützten Datei. `~/.claude.json` wird bei Support-Fällen und in
    Schulungsvideos schnell mal geöffnet oder geteilt.
    """
    return {
        "command": server_binary(),
        "env": {"ONOFFICE_ENV_FILE": str(env_path)},
    }


def _config_file() -> Path:
    """Die Konfigurationsdatei, aus der Claude Code MCP-Server im User-Scope liest."""
    return Path.home() / ".claude.json"


def _register_directly(name: str, entry: dict) -> bool:
    """Trägt den Server ohne die `claude`-CLI direkt in `~/.claude.json` ein.

    Wer nur die Claude-Desktop-App installiert hat, hat kein `claude`-Kommando —
    das ist der Normalfall bei Kunden, nicht die Ausnahme. Früher wurde der
    Eintrag dann übersprungen: Server installiert, Zugangsdaten da, aber Claude
    wusste nichts davon. Die Desktop-App liest denselben User-Scope, deshalb
    genügt es, den Eintrag selbst zu schreiben.
    """
    path = _config_file()
    data: dict = {}
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            print(f"  {sym('fail')} {path} lässt sich nicht lesen ({e}).")
            _print_manual_hint(name, entry)
            return False
        if not isinstance(data, dict):
            print(f"  {sym('fail')} {path} hat ein unerwartetes Format.")
            _print_manual_hint(name, entry)
            return False

    servers = data.get("mcpServers")
    if servers is None:
        servers = {}
        data["mcpServers"] = servers
    elif not isinstance(servers, dict):
        print(f"  {sym('fail')} In {path} ist 'mcpServers' kein Objekt.")
        _print_manual_hint(name, entry)
        return False

    if name in servers:
        print(f"  {sym('warn')} In der Konfiguration gibt es bereits eine Anbindung namens '{name}'.")
        if not _ask_yes_no("    Soll sie durch diese Einrichtung ersetzt werden?"):
            print("    Übersprungen. Die bestehende Anbindung bleibt unverändert.")
            return False

    # Vor dem Schreiben sichern: in dieser Datei stehen auch alle anderen
    # Anbindungen und Einstellungen des Nutzers.
    if path.is_file():
        backup = path.with_name(path.name + ".bak-onoffice-mcp")
        try:
            shutil.copy2(path, backup)
            print(f"  {sym('bullet')} Sicherungskopie: {backup}")
        except OSError as e:
            print(f"  {sym('fail')} Sicherungskopie fehlgeschlagen ({e}) — es wird nichts geschrieben.")
            _print_manual_hint(name, entry)
            return False

    servers[name] = entry
    tmp = path.with_name(path.name + ".tmp-onoffice-mcp")
    try:
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                       encoding="utf-8")
        os.replace(tmp, path)  # atomar: keine halb geschriebene Konfiguration
    except OSError as e:
        print(f"  {sym('fail')} Schreiben fehlgeschlagen ({e}).")
        tmp.unlink(missing_ok=True)
        _print_manual_hint(name, entry)
        return False

    print(f"  {sym('ok')} Als '{name}' eingetragen (direkt in {path.name}).")
    return True


def _register(name: str, scope: str, env_path: Path, *, dry_run: bool) -> bool:
    entry = _server_entry(env_path)
    payload = json.dumps(entry)

    if dry_run:
        print("  (Probelauf) Es würde ausgeführt:")
        print(f"    claude mcp add-json {name} '{payload}' --scope {scope}")
        return True

    claude = _claude_bin()
    if claude is None:
        print(f"  {sym('warn')} Das Kommando `claude` gibt es auf diesem Rechner nicht —")
        print("    das ist normal, wenn nur die Claude-Desktop-App installiert ist.")
        if scope != "user":
            print(f"    Für --scope {scope} braucht es die CLI. Bitte von Hand eintragen:")
            _print_manual_hint(name, entry)
            return False
        print("    Der Eintrag wird deshalb direkt in die Konfiguration geschrieben.")
        return _register_directly(name, entry)

    if _server_exists(claude, name):
        print(f"  {sym('warn')} In Claude Code gibt es bereits eine Anbindung namens '{name}'.")
        if not _ask_yes_no("    Soll sie durch diese Einrichtung ersetzt werden?"):
            print("    Übersprungen. Die bestehende Anbindung bleibt unverändert.")
            print("    Tipp: für eine zweite onOffice-Version einen eigenen Namen geben:")
            print("          onoffice-mcp-setup --server-name onoffice-zweitversion")
            return False

    proc = subprocess.run(
        [claude, "mcp", "add-json", name, payload, "--scope", scope],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        print(f"  {sym('warn')} Eintragen über `claude` fehlgeschlagen: "
              f"{(proc.stderr or proc.stdout).strip()}")
        if scope == "user":
            print("    Zweiter Versuch, direkt in der Konfiguration:")
            return _register_directly(name, entry)
        _print_manual_hint(name, entry)
        return False
    print(f"  {sym('ok')} Als '{name}' in Claude Code eingetragen (Bereich: {scope}).")
    return True


def _print_manual_hint(name: str, entry: dict) -> None:
    print()
    print("  Bitte einmal von Hand eintragen, Datei: ~/.claude.json")
    print("  (nicht ~/.claude/mcp.json — die liest Claude Code nicht)")
    print()
    print('  Innerhalb von "mcpServers" ergänzen:')
    print(f'    "{name}": {json.dumps(entry, indent=6)}')
    print()


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="onoffice-mcp-setup",
        description="Richtet die onOffice-Anbindung für Claude Code ein.",
    )
    p.add_argument("--server-name", default="onoffice",
                   help="Name der Anbindung in Claude Code (Standard: onoffice). "
                        "Für eine zweite onOffice-Version einen anderen Namen wählen.")
    p.add_argument("--scope", default="user", choices=["user", "local", "project"],
                   help="Gültigkeitsbereich in Claude Code (Standard: user).")
    p.add_argument("--dry-run", action="store_true",
                   help="Nur prüfen und anzeigen, nichts schreiben.")
    p.add_argument("--non-interactive", action="store_true",
                   help="Zugangsdaten aus ONOFFICE_TOKEN / ONOFFICE_SECRET nehmen.")
    p.add_argument("--no-write-checks", action="store_true",
                   help="Schreibende Prüfungen im Health-Check weglassen.")
    p.add_argument("--allow-test-records", action="store_true",
                   help="estate/address/task create end-to-end prüfen, also mit "
                        "einem echten Anlege-Versuch. Hinterlässt je einen leeren "
                        "Datensatz im Bestand. Standard ist aus.")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    prepare()
    args = _parse_args(argv)

    print()
    print(SEP)
    print("  onOffice MCP — Setup")
    print(SEP)
    print()

    if args.non_interactive:
        token = (os.environ.get("ONOFFICE_TOKEN") or "").strip()
        secret = (os.environ.get("ONOFFICE_SECRET") or "").strip()
        if not token or not secret:
            print("Fehler: --non-interactive braucht ONOFFICE_TOKEN und "
                  "ONOFFICE_SECRET in der Umgebung.", file=sys.stderr)
            return 2
        print("Zugangsdaten aus der Umgebung übernommen.")
    else:
        print("Du brauchst zwei Werte aus onOffice (Extras → Einstellungen →")
        print('Benutzer → API-User → Reiter "Alte Apps"):')
        print(f"  {sym('bullet')} API-Token  (32 Zeichen)")
        print(f"  {sym('bullet')} API-Secret (64 Zeichen)")
        print()
        print("Beim Secret bleibt die Eingabe unsichtbar — wie bei einem Passwort.")
        print("Einfügen und Enter drücken.")
        print()
        token = _prompt("API-Token (32 Zeichen)", validator=_len_validator(32))
        secret = _prompt("API-Secret (64 Zeichen)", secret=True,
                         validator=_len_validator(64))

    print()
    print("Schritt 1/4 — Verbindung testen ...")
    client = OnOfficeClient(token=token, secret=secret)
    try:
        client.call(
            "urn:onoffice-de-ns:smart:2.5:smartml:action:get",
            "fields",
            {"language": "DEU", "modules": ["estate"]},
        )
    except OnOfficeError as e:
        print(f"  {sym('fail')} Fehler bei der Authentifizierung: {e}")
        print()
        print("Mögliche Ursachen:")
        print(f"  {sym('bullet')} Token oder Secret vertauscht / falsch kopiert")
        print(f"  {sym('bullet')} Uhr deines Rechners weicht > 2 Min. von der echten Zeit ab")
        print(f"  {sym('bullet')} API-User hat keinerlei Lese-Rechte gesetzt")
        return 2
    print(f"  {sym('ok')} Authentifizierung ok.")

    print()
    print("Schritt 2/4 — Zugangsdaten speichern ...")
    env_path = env_path_for(args.server_name)
    if args.dry_run:
        print(f"  (Probelauf) Es würde geschrieben: {env_path}")
    else:
        write_env_file(token, secret, env_path)
        print(f"  {sym('ok')} {env_path} gespeichert (nur für dich lesbar, Modus 600).")

    os.environ["ONOFFICE_TOKEN"] = token
    os.environ["ONOFFICE_SECRET"] = secret

    print()
    print("Schritt 3/4 — Claude Code anbinden ...")
    registered = _register(args.server_name, args.scope, env_path,
                           dry_run=args.dry_run)

    print()
    if args.no_write_checks:
        print("Schritt 4/4 — Health-Check (nur lesende Prüfungen) ...")
    else:
        print("Schritt 4/4 — Vollständigen Health-Check ausführen ...")
    results = run_all(client, include_write_probes=not args.no_write_checks,
                      allow_record_creation=args.allow_test_records)
    print(render(results))

    if args.allow_test_records:
        print(f"{sym('warn')} Mit --allow-test-records wurden bei Objekten, Adressen und")
        print("  Aufgaben echte Anlege-Versuche gemacht. Dort liegt jetzt je ein")
        print("  leerer Datensatz, den du in onOffice löschen solltest.")

    blocked = [r for r in results if r.status == "blocked"]
    if blocked:
        print()
        print(f"{sym('warn')} Es gibt blockierte Module. Das ist kein Fehler deiner Einrichtung —")
        print("  onOffice schaltet manche Module erst auf Anfrage frei. Der MCP")
        print("  funktioniert, nur diese Bereiche liefern bis dahin einen Fehler:")
        for r in blocked:
            print(f"    {sym('bullet')} {r.name}")
        print()
        print("  Häufigster Fall ist 'agentslog' (Aktivitäten und E-Mail-Verläufe).")
        print("  Die fertige Anfrage an den onOffice-Support steht oben im Kasten.")
    else:
        print()
        print(f"{sym('done')} Alles freigeschaltet.")

    _print_next_steps(args.server_name, registered, dry_run=args.dry_run)
    return 0


def _print_next_steps(name: str, registered: bool, *, dry_run: bool) -> None:
    print()
    print(SEP)
    print("  Fertig — so geht es weiter")
    print(SEP)
    print()
    if dry_run:
        print("Das war ein Probelauf, es wurde nichts geschrieben.")
        print()
        return
    if not registered:
        # Das darf nicht im Ausgabe-Rauschen untergehen: Server und Zugangsdaten
        # sind dann fertig, aber Claude weiß nichts von der Anbindung — und der
        # Kunde sucht den Fehler an der falschen Stelle.
        print(f"{sym('fail')} ACHTUNG: Die Einrichtung ist NICHT abgeschlossen.")
        print()
        print("Der onOffice-Server ist installiert und deine Zugangsdaten sind")
        print("gespeichert — aber die Anbindung wurde nicht eingetragen. Claude")
        print("kennt die onOffice-Tools deshalb noch nicht.")
        print()
        print("Was zu tun ist, steht weiter oben in der Ausgabe. Kommst du damit")
        print("nicht weiter: die komplette Ausgabe kopieren und an")
        print("adrian@kyl.immo schicken.")
        print()
        return
    print("1. Claude Code komplett beenden und neu starten.")
    print("   (Ein neues Fenster reicht nicht — die Anbindung wird beim")
    print("    Programmstart gelesen.)")
    print()
    print("2. Im Chat nachfragen:  \"Welche onOffice-Tools hast du?\"")
    print("   Es muss eine Liste kommen.")
    print()
    print("   Der Befehl /mcp hilft hier nicht: er zeigt den Connector-Katalog")
    print(f"   von Anthropic, und '{name}' steht dort nicht drin. Das ist normal —")
    print("   lokale Anbindungen laufen trotzdem.")
    print()
    print("3. Erster echter Test im Chat:")
    print('   "Hol mir die ersten 5 Objekte aus onOffice mit Preis und Stadt."')
    print()
    print("Wenn etwas hakt, gibt es ein Prüfprogramm. So startest du es:")
    print(f"  {sym('bullet')} Terminal öffnen: Mac ⌘+Leertaste und \"Terminal\" eintippen;")
    print("    Windows: Windows-Taste drücken und \"PowerShell\" eintippen")
    print(f"  {sym('bullet')} Diese Zeile eintippen und Enter drücken:")
    print()
    print("        onoffice-mcp-doctor")
    print()
    print("  Es prüft alle Module durch, verändert nichts und schreibt in")
    print("  Klartext, was nicht geht. Die Ausgabe kannst du kopieren und")
    print("  weitergeben.")
    print()


if __name__ == "__main__":
    sys.exit(main())
