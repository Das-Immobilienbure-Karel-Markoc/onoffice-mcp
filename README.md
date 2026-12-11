# onOffice MCP — Installation & Einrichtung

Dieser MCP-Server verbindet **Claude Code** direkt mit deinem **onOffice
enterprise**-System. Du kannst Claude dann bitten, Objekte zu suchen,
Suchprofile gegen Inserate zu matchen, Termine anzulegen, E-Mail-Verläufe zu
lesen, PDF-Exposés zu erzeugen und vieles mehr — direkt aus dem Chat heraus.

Rechne mit etwa **10 Minuten**, davon gehen sieben für die Zugangsdaten in
onOffice drauf. Die Installation selbst ist ein Befehl.

---

## 0. Voraussetzungen

| Was | Wie prüfen |
|---|---|
| **Claude Code** installiert und eingeloggt | App öffnen, im Chat „Hallo" eingeben → [claude.ai/download](https://claude.ai/download) |
| **onOffice-Account** mit API-Zugang | siehe Schritt 1 |
| **Terminal** | macOS „Terminal", Windows „PowerShell" — beides vorinstalliert |

**Python brauchst du nicht.** Der Installer bringt sich das passende Python
selbst mit. Das von macOS mitgelieferte Python ist für dieses Paket zu alt,
deshalb wird es bewusst nicht benutzt.

**Die Claude-Desktop-App genügt.** Ein zusätzliches Kommandozeilen-Programm
(„Claude CLI") ist nicht nötig: Fehlt es, schreibt die Einrichtung die Anbindung
selbst in die Konfiguration und legt vorher eine Sicherungskopie an.

---

## 1. API-Zugangsdaten in onOffice anlegen

In onOffice gibt es zwei Stellen für API-Tokens. Die richtige heißt
**„Alte Apps"**.

1. In onOffice einloggen
2. Oben rechts: **Extras → Einstellungen**
3. Linkes Menü: **Benutzer →** den API-User auswählen (oder neu anlegen)
4. Reiter **„Alte Apps"** öffnen — *nicht* „Personal Access Key"
5. **„Token erstellen"** klicken
6. Es erscheinen zwei Werte:
   - **API-Token** — 32 Zeichen
   - **API-Secret** — 64 Zeichen

> ⚠️ Das Secret wird **nur einmal** angezeigt. Sofort in einen
> Passwort-Manager kopieren. Später lässt es sich nicht mehr abrufen, nur neu
> erzeugen.

7. Im Reiter **„Rechte"** desselben API-Users diese Module aktivieren
   (jeweils alle Aktionen: lesen / informationen / anlegen / bearbeiten):
   Adressen, Objekte, Aktivitäten (Maklerbuch), Termine, Aufgaben,
   Suchkriterien, Benutzer, Dateien, E-Mail
8. Speichern.

---

## 2. Installieren — ein Befehl

Die Datei `onoffice-mcp.zip` herunterladen, per Doppelklick entpacken und den
entpackten Ordner `onoffice-mcp` in deine **Dokumente** ziehen — dort verschwindet
er nicht beim nächsten Downloads-Aufräumen. (Der Ordner heißt im Finder bzw.
Explorer „Dokumente", in den Befehlen unten englisch `Documents`.)

### macOS

1. **Terminal öffnen:** ⌘+Leertaste, `Terminal` eintippen, Enter.
2. `cd ` eintippen — mit einem Leerzeichen dahinter — und dann **den Ordner
   `onoffice-mcp` aus dem Finder in das Terminal-Fenster ziehen**. Der Pfad
   schreibt sich selbst hinein. Enter drücken.
3. Diese Zeile eintippen und Enter drücken:
   ```bash
   ./install.sh
   ```

Wer den Pfad lieber tippt: `cd ~/Documents/onoffice-mcp`. Das Ziehen aus dem
Finder ist nur zuverlässiger, weil es auch dann stimmt, wenn iCloud oder Google
Drive deine Dokumente an einen anderen Ort spiegeln.

### Windows

1. **Den Ordner `onoffice-mcp` im Explorer öffnen**, sodass du `install.ps1`
   darin siehst.
2. **Oben in die Adressleiste klicken**, das Vorhandene mit `powershell`
   überschreiben und Enter drücken. Es öffnet sich ein blaues Fenster, das
   bereits in diesem Ordner steht.
3. Diese Zeile eintippen und Enter drücken:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\install.ps1
   ```

> 💡 Zwei Dinge, die unter Windows sonst Zeit kosten:
> **Erstens** der Weg über die Adressleiste. Ein getipptes
> `cd ~\Documents\onoffice-mcp` scheitert auf vielen Rechnern, weil OneDrive die
> Dokumente auf `…\OneDrive\Dokumente` umlegt — mit deutschem Ordnernamen. Die
> Adressleiste trifft immer den Ordner, in dem du gerade stehst.
> **Zweitens** der Zusatz `-ExecutionPolicy Bypass`: Windows blockiert
> heruntergeladene Skripte („kann nicht geladen werden, da die Ausführung von
> Skripts deaktiviert ist"). Der Zusatz hebt das nur für diesen einen Aufruf auf,
> nicht dauerhaft.

Der Installer richtet alles ein und startet direkt die Einrichtung. Du musst
keine Umgebung aktivieren und keine Konfigurationsdatei von Hand bearbeiten.

---

## 3. Einrichtung

Du wirst nach den beiden Werten aus Schritt 1 gefragt:

```
API-Token (32 Zeichen): ________________________________
API-Secret (64 Zeichen):
```

Beim Secret bleibt die Eingabe **unsichtbar** — wie bei einem Passwort. Das ist
richtig so: einfügen und Enter drücken.

Danach laufen vier Schritte:

```
Schritt 1/4 — Verbindung testen ...
  ✓ Authentifizierung ok.

Schritt 2/4 — Zugangsdaten speichern ...
  ✓ ~/.onoffice-mcp/onoffice.env gespeichert (nur für dich lesbar, Modus 600).

Schritt 3/4 — Claude Code anbinden ...
  ✓ Als 'onoffice' in Claude Code eingetragen (Bereich: user).

Schritt 4/4 — Vollständigen Health-Check ausführen ...
  ✓ Authentifizierung & HMAC
  ✓ Objekte lesen (estate)
  ...
  36× ok     0× blockiert     0× Warnung
```

Der Health-Check prüft alle 36 Funktionen durch, **ohne einen einzigen
Datensatz in deinem Bestand anzulegen oder zu verändern**. Auch die Prüfungen
zum Anlegen von Objekten, Adressen und Aufgaben laufen mit, sie sind nur so
gebaut, dass onOffice sie vor dem Speichern ablehnt.

**Der wichtigste Schritt ist 3/4.** Steht dort statt des Hakens ein Hinweis, dass
das Kommando `claude` fehlt, ist das kein Problem: Die Einrichtung schreibt den
Eintrag dann selbst und meldet `✓ Als 'onoffice' eingetragen (direkt in
.claude.json)` plus den Pfad der Sicherungskopie. Endet der Lauf dagegen mit
**„ACHTUNG: Die Einrichtung ist NICHT abgeschlossen"**, fehlt genau dieser
Eintrag — dann sind Server und Zugangsdaten fertig, aber Claude kennt die
onOffice-Tools nicht. In diesem Fall die Ausgabe kopieren und schicken
(Adresse unten unter „Fragen?").

### So liest du den Health-Check

| Symbol | Bedeutung | Was tun |
|---|---|---|
| **✓** | Modul ist freigeschaltet und funktioniert | nichts |
| **✗ blockiert** | Auf Account-Ebene nicht aktiviert | onOffice-Support kontaktieren, die fertige Anfrage steht im Output |
| **!** | Unerwarteter Fehler | Ausgabe an den Workshop-Veranstalter schicken |

**Blockierte Module sind kein Fehler deiner Einrichtung.** onOffice schaltet
manche Bereiche erst auf Anfrage frei. Der häufigste Fall ist `agentslog`
(Aktivitäten und E-Mail-Verläufe), und den willst du fast sicher haben. Die
Support-Anfrage dafür steht wörtlich im Output, du musst sie nur kopieren.

---

## 4. Claude Code neu starten

1. Claude Code **komplett** beenden. Ein neues Fenster reicht nicht.
   - **Mac:** ⌘+Q (nicht nur das rote Kreuz — damit läuft die App weiter).
   - **Windows:** Fenster schließen, dann im Infobereich unten rechts nachsehen
     (Pfeil neben der Uhr): Läuft Claude dort noch, Rechtsklick → Beenden.
2. Neu öffnen.
3. Im Chat nachfragen: **„Welche onOffice-Tools hast du?"** → es muss eine Liste kommen.

> 💡 Der Befehl `/mcp` hilft hier **nicht**. In der Claude-Desktop-App öffnet er den
> Connector-Katalog von Anthropic — lokal eingetragene Anbindungen wie diese stehen
> dort nicht drin. Sie funktionieren trotzdem: die App gibt sie intern weiter. Verlass
> dich auf die Antwort im Chat.

---

## 5. Erste Tests im Chat

```
Hol mir die ersten 5 Objekte aus onOffice mit Preis und Stadt.
```
```
Such in den Adressen nach „Mustermann" — wer ist das?
```
```
Welche Interessenten würden zu einem Haus in Aachen für 350.000 € passen
mit 5 Zimmern und 150 m²?
```
```
Zeig mir den E-Mail-Verlauf zu Kontakt KdNr 101.
```

Wenn die laufen, ist die Einrichtung sauber.

---

## 6. Mehrere onOffice-Versionen anbinden

Pro Version einmal einrichten, jeweils mit eigenem Namen:

```bash
./install.sh --server-name onoffice-zweitversion            # macOS / Linux
powershell -ExecutionPolicy Bypass -File .\install.ps1 --server-name onoffice-zweitversion   # Windows
```

Die Zugangsdaten landen dann in `~/.onoffice-mcp/onoffice-zweitversion.env`,
und in Claude Code stehen beide Anbindungen parallel. Ohne eigenen Namen fragt
die Einrichtung nach, bevor sie eine bestehende Anbindung ersetzt.

---

## 7. Wenn etwas hakt

Erste Anlaufstelle ist ein **Prüfprogramm**, das mitinstalliert wurde. Es liest
alle Module durch und schreibt in Klartext, was nicht geht — es verändert nichts.
So startest du es:

1. **Terminal öffnen:** ⌘+Leertaste drücken, `Terminal` eintippen, Enter.
   (Windows: Windows-Taste drücken, `PowerShell` eintippen, Enter.)
2. Diese Zeile eintippen und Enter drücken:
   ```bash
   onoffice-mcp-doctor
   ```
3. Die Ausgabe durchlesen. Die Zugangsdaten findet das Programm von allein, du
   musst nichts eingeben.
4. Kommst du damit nicht weiter: die Ausgabe mit der Maus markieren, ⌘+C, und
   an die Adresse unten unter „Fragen?" schicken.

### „Command not found: onoffice-mcp-doctor"
Terminal einmal schließen und neu öffnen. Der Installer ergänzt den Suchpfad,
das greift erst in einer neuen Sitzung.

### „onOffice API error 7: not authenticated"
- Token oder Secret vertauscht oder mit Leerzeichen kopiert
- Uhr des Rechners weicht mehr als zwei Minuten ab (die Signatur ist
  zeitabhängig) → Zeit synchronisieren
- Token in onOffice neu generiert → Einrichtung erneut starten:
  `onoffice-mcp-setup`

### „missing configuration for resourceType X"
Das Modul ist auf onOffice-Seite nicht freigeschaltet. Das ist **keine Sache
der Benutzerrechte**, sondern Account-weit. Kurze Mail an
**apisupport@onoffice.de**:

> Hallo onOffice-API-Support,
> für unseren API-User mit Token `<32-Zeichen>` liefert die API beim
> resourceType `<Name>` den Fehler `errorcode 25 "missing configuration for
> resourceType"`. Bitte aktiviert das Modul auf Account-Ebene.
> Danke!

### Claude kennt die onOffice-Tools nicht
Zuerst: Claude Code wirklich **komplett** beendet und neu gestartet, nicht nur das
Fenster geschlossen? Dass die Anbindung im Katalog unter `/mcp` fehlt, ist dagegen
**kein** Fehler — siehe den Hinweis in Abschnitt 4.

Häufigster echter Grund: **Der Eintrag in der Konfiguration fehlt.** Prüfen lässt
sich das ohne Kommandozeilen-Kenntnisse — die Datei `.claude.json` in deinem
Benutzerordner öffnen (Mac: `~/.claude.json`, Windows:
`C:\Users\<du>\.claude.json`) und nachsehen, ob darin ein Abschnitt `"onoffice"`
steht. Fehlt er, die Einrichtung noch einmal starten:

```bash
onoffice-mcp-setup
```

Sie schreibt den Eintrag selbst, auch ohne Claude-CLI. Wer die CLI hat, kann
stattdessen `claude mcp get onoffice` nutzen: Steht dort ein Pfad, ist die
Anbindung eingetragen und das Problem liegt beim Start des Servers — dann hilft
das Prüfprogramm oben in diesem Abschnitt.

### Server startet nicht
Im Terminal manuell starten und die Fehlermeldung ablesen:
```bash
onoffice-mcp
```
Er läuft dann „still" und wartet auf Eingabe, mit Strg+C beenden. Stürzt er ab,
siehst du die Ausgabe.

### Nichts hilft
Diesen Ordner in Claude Code öffnen und fragen:

> Ich habe versucht, den onOffice-MCP nach dem README zu installieren. Hier ist
> die Fehlermeldung: `<Fehlertext einfügen>`. Schau dir README.md und
> install.sh an und sag mir, was ich falsch gemacht habe.

---

## 8. Was kann der MCP eigentlich?

47 Tools. Hier die wichtigsten Bereiche:

| Bereich | Tools (Auszug) |
|---|---|
| **Objekte** | Liste, Einzelabruf, Quick-Search, Filter-Bibliothek, anlegen, bearbeiten, Bilder & Dokumente lesen/herunterladen |
| **Kontakte** | Liste, Fuzzy-Suche, anlegen, bearbeiten, Dateien hoch- und herunterladen |
| **Aktivitäten** | Lesen (auch komplette E-Mail-HTML-Bodies), filtern nach Typ (E-Mail/Telefon/Termin), eigene Aktivität loggen |
| **Kalender** | Termine im Zeitraum, anlegen mit Adress-/Objekt-Verknüpfung, ändern, absagen |
| **Aufgaben** | Liste, anlegen, bearbeiten, als erledigt markieren |
| **Matching** | Server-seitiges Scoring „neues Objekt → passende Interessenten" mit Treffer-Prozentsatz und Abweichungsfeldern |
| **Suchprofile** | Pro Kontakt lesen, anlegen, ändern, löschen |
| **PDF-Exposés** | Templates auflisten, Exposé generieren (kommt als PDF-Bytes) |
| **E-Mail** | Versenden mit Signatur/Vorlage/PDF-Anhang |
| **Stammdaten** | User-Liste, User-Foto, Feld-Schema-Discovery |

Vollständige Liste im Chat: „Welche onOffice-Tools hast du?"

---

## 9. Eigene Tools ergänzen

Der MCP ist so gebaut, dass du ohne Änderungen am Kern eigene Tools einhängen
kannst. Drei Schritte.

### Schritt 1 — neue Datei anlegen

Lege im Ordner `src/onoffice_mcp/tools/` eine Datei an, z. B. `my_tools.py`.
Jede Datei exportiert eine Liste namens `TOOLS`, in der ein oder mehrere Tools
stehen — jedes Tool ist ein Dict mit `name`, `description`, `inputSchema`
(JSON-Schema) und `handler` (eine Python-Funktion).

```python
# src/onoffice_mcp/tools/my_tools.py
from ..client import READ, get_client
from ._common import envelope


def _aktive_kaufobjekte_unter(args):
    """Convenience: aktive Kauf-Objekte unter einem Maximalpreis."""
    return envelope(get_client().call(READ, "estate", {
        "data": ["Id", "ort", "kaufpreis", "wohnflaeche", "anzahl_zimmer"],
        "filter": {
            "vermarktungsart": [{"op": "=", "val": "kauf"}],
            "status":          [{"op": "=", "val": 1}],
            "kaufpreis":       [{"op": "<", "val": args["max_preis"]}],
        },
        "listlimit":   args.get("limit", 20),
        "formatoutput": True,
    }))


TOOLS = [
    {
        "name": "estate_aktive_kaufobjekte_unter",
        "description": "Liste aktiver Kauf-Objekte unter einem Maximalpreis.",
        "inputSchema": {
            "type": "object",
            "required": ["max_preis"],
            "properties": {
                "max_preis": {"type": "integer", "description": "in EUR"},
                "limit":     {"type": "integer", "default": 20},
            },
        },
        "handler": _aktive_kaufobjekte_unter,
    },
]
```

### Schritt 2 — Modul registrieren

In `src/onoffice_mcp/tools/__init__.py` zwei Zeilen ergänzen:

```python
from . import my_tools                # 1. importieren

ALL_TOOLS: list[ToolDef] = [
    ...
    *my_tools.TOOLS,                  # 2. an die Liste hängen
]
```

### Schritt 3 — neu installieren und Claude Code neu starten

```bash
./install.sh
```
Der Installer baut das Paket neu und startet die Einrichtung erneut. Wenn du die
Zugangsdaten nicht nochmal eingeben willst, reicht auch:
```bash
uv tool install --force --reinstall ~/Documents/onoffice-mcp
```
Danach Claude Code komplett neu starten und im Chat testen:
```
Zeig mir aktive Kauf-Objekte unter 250.000 €.
```

### Was du beim Bauen beachten solltest

- **`get_client()`** liefert den authentifizierten onOffice-Client, das
  HMAC-Handling läuft automatisch.
- **`envelope(...)`** flattet die onOffice-Response in `{meta, records}` — spar
  dir das eigene Parsen.
- **Action-Konstanten** importieren statt URN-Strings zu tippen:
  `READ, GET, CREATE, MODIFY, DELETE, DO`.
- **Filter-Syntax**: `{"feldname": [{"op": "=", "val": ...}]}`. Operatoren:
  `=, !=, <, <=, >, >=, between, like, not like, in, not in`. Mehrere
  Filter-Felder werden mit AND verknüpft.
- **Feldnamen** findest du über das Tool `fields_schema` (Claude kann es selbst
  aufrufen, um zu sehen, welche Felder ein Modul hat).
- **Fehlerbehandlung**: Lass Exceptions hochkommen, der Server fängt sie und
  liefert dem Modell eine saubere Fehlermeldung zurück.
- **Vorsicht bei `create`-Aufrufen im Test:** onOffice legt bei `estate`,
  `address` und `task` auch einen leeren Datensatz wirklich an. Zum Ausprobieren
  eine Testversion nutzen, nicht den Live-Bestand.

Du kannst auch direkt in den vorhandenen Modulen (`estates.py`, `addresses.py`,
…) Defaults oder Beschreibungen ändern, etwa das Default-`limit` hochsetzen.

---

## 10. Wo liegt was

| Was | Ort |
|---|---|
| Zugangsdaten (Modus 600) | `~/.onoffice-mcp/<name>.env` |
| Anbindung für Claude Code | `~/.claude.json`, Bereich „user" |
| Programm selbst | von `uv` verwaltet, `uv tool list` zeigt es |

Die Zugangsdaten stehen **absichtlich nicht** in `~/.claude.json`, sondern nur
in der geschützten Datei. So kannst du deine Claude-Konfiguration zeigen oder
teilen, ohne dein Secret preiszugeben.

---

## 11. Sicherheit

- Die Zugangsdaten-Datei wird mit Modus `600` angelegt (nur du kannst sie lesen),
  der Ordner mit `700`.
- Diese Datei nicht versionieren und nicht in einen Cloud-Backup-Ordner legen.
- Wenn ein Secret kompromittiert ist: in onOffice „Token erstellen" liefert ein
  neues, das alte ist sofort ungültig. Danach `onoffice-mcp-setup` erneut laufen
  lassen.
- Der Server kommuniziert ausschließlich mit
  `https://api.onoffice.de/api/stable/api.php`, es gibt keinen eigenen
  Cloud-Service dazwischen.

---

## 12. Updates

Wenn du eine neuere ZIP bekommst: alten Ordner durch den neuen Inhalt ersetzen,
dann

```bash
cd ~/Documents/onoffice-mcp
./install.sh
```

Unter Windows entsprechend wieder `install.ps1` starten wie bei der
Erstinstallation (Abschnitt 2).

Zugangsdaten und Claude-Konfiguration bleiben erhalten — die Einrichtung fragt
nach, bevor sie eine bestehende Anbindung ersetzt.

---

## 13. Deinstallieren

```bash
claude mcp remove onoffice -s user
uv tool uninstall onoffice-mcp
rm -rf ~/.onoffice-mcp
```

Unter Windows sind die ersten beiden Befehle identisch; statt der dritten
Zeile den Ordner `%USERPROFILE%\.onoffice-mcp` im Explorer löschen.

---

## Fragen?

Im Workshop direkt fragen — danach:
**Adrian Mutzhas · adrian@kyl.immo**

## Lizenz

MIT, siehe [LICENSE](LICENSE).
