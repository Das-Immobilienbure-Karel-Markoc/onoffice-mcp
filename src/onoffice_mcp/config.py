"""Speicherort der Zugangsdaten und Auflösung der installierten Binaries.

Die Zugangsdaten liegen an einem festen Ort im Home-Verzeichnis, nicht im
aktuellen Arbeitsverzeichnis — sonst findet `onoffice-mcp-doctor` sie nicht
wieder, wenn er aus einem anderen Ordner gestartet wird.

Pro angebundener onOffice-Version gibt es eine eigene Datei
(`~/.onoffice-mcp/<name>.env`), damit mehrere Versionen parallel laufen können.
Welche Datei ein Server-Prozess nutzt, sagt ihm die Umgebungsvariable
`ONOFFICE_ENV_FILE` aus der MCP-Konfiguration.
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

CONFIG_DIR = Path.home() / ".onoffice-mcp"
DEFAULT_NAME = "onoffice"


def env_path_for(server_name: str = DEFAULT_NAME) -> Path:
    return CONFIG_DIR / f"{server_name}.env"


def resolve_env_path() -> Path | None:
    """Findet die Zugangsdaten-Datei für den laufenden Prozess.

    Reihenfolge: explizit gesetzte `ONOFFICE_ENV_FILE`, dann die Standarddatei,
    dann `.env` aus älteren Installationen, dann die einzige vorhandene Datei.
    """
    explicit = os.environ.get("ONOFFICE_ENV_FILE")
    if explicit:
        p = Path(explicit).expanduser()
        return p if p.is_file() else None
    for candidate in (env_path_for(), CONFIG_DIR / ".env"):
        if candidate.is_file():
            return candidate
    if CONFIG_DIR.is_dir():
        found = sorted(CONFIG_DIR.glob("*.env"))
        if len(found) == 1:
            return found[0]
    return None


def load_env_file(path: Path | None = None) -> dict[str, str]:
    """Liest eine einfache KEY=VALUE-Datei. Fehlt sie, kommt ein leeres Dict."""
    p = path or resolve_env_path()
    if p is None or not p.is_file():
        return {}
    values: dict[str, str] = {}
    for raw in p.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip().strip("'\"")
    return values


def apply_env_file(path: Path | None = None) -> None:
    """Übernimmt Werte aus der Datei, ohne bereits gesetzte zu überschreiben."""
    for key, value in load_env_file(path).items():
        os.environ.setdefault(key, value)


def write_env_file(token: str, secret: str, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        path.parent.chmod(0o700)
    except OSError:
        pass
    path.write_text(f"ONOFFICE_TOKEN={token}\nONOFFICE_SECRET={secret}\n", encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return path


def server_binary() -> str:
    """Absoluter Pfad zum installierten `onoffice-mcp`.

    Claude Code wird meist aus dem Dock gestartet und hat dann einen anderen
    PATH als ein Terminal. Ein nackter Befehlsname in der MCP-Config wäre dort
    nicht auffindbar, deshalb immer den vollen Pfad eintragen.
    """
    exe = "onoffice-mcp.exe" if os.name == "nt" else "onoffice-mcp"
    candidate = Path(sys.executable).parent / exe
    if candidate.is_file():
        return str(candidate)
    found = shutil.which("onoffice-mcp")
    return found or "onoffice-mcp"
