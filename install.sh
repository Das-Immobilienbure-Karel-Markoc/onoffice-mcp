#!/usr/bin/env bash
# onOffice MCP — Installation für macOS und Linux.
#
# Installiert den MCP-Server und startet direkt die Einrichtung.
# Python muss NICHT vorinstalliert sein: uv bringt sich ein passendes mit.
#
# Aufruf:   ./install.sh
# Optionen werden an die Einrichtung durchgereicht, z. B.:
#           ./install.sh --server-name onoffice-zweitversion

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

line() { printf '%s\n' "============================================================"; }

line
echo "  onOffice MCP — Installation"
line
echo

# ---------------------------------------------------------------- Schritt 1: uv
if command -v uv >/dev/null 2>&1; then
    echo "[1/3] uv ist vorhanden ($(uv --version))."
else
    echo "[1/3] uv wird installiert (einmalig, ca. 15 Sekunden) ..."
    if ! command -v curl >/dev/null 2>&1; then
        echo "  ✗ curl fehlt auf diesem System. Bitte curl installieren und erneut starten." >&2
        exit 1
    fi
    curl -LsSf https://astral.sh/uv/install.sh | sh
    # uv landet in ~/.local/bin bzw. ~/.cargo/bin — für diesen Lauf bekannt machen.
    export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
    if ! command -v uv >/dev/null 2>&1; then
        echo "  ✗ uv wurde installiert, ist aber nicht auffindbar." >&2
        echo "    Bitte Terminal neu öffnen und ./install.sh erneut starten." >&2
        exit 1
    fi
    echo "  ✓ uv installiert."
fi

# ------------------------------------------------------ Schritt 2: Server bauen
echo
echo "[2/3] onOffice-MCP wird installiert ..."
# --reinstall ist Absicht: ohne das Flag verwendet uv bei gleicher
# Versionsnummer ein gecachtes Wheel und installiert stillschweigend alten Code.
uv tool install --force --reinstall "$SCRIPT_DIR" >/dev/null
uv tool update-shell >/dev/null 2>&1 || true

SETUP_BIN="$(uv tool dir)/onoffice-mcp/bin/onoffice-mcp-setup"
if [ ! -x "$SETUP_BIN" ]; then
    SETUP_BIN="$(uv tool dir --bin)/onoffice-mcp-setup"
fi
if [ ! -x "$SETUP_BIN" ]; then
    echo "  ✗ Die Einrichtung wurde nach der Installation nicht gefunden." >&2
    echo "    Bitte diese Ausgabe an den Workshop-Veranstalter schicken." >&2
    exit 1
fi
echo "  ✓ Installiert."

# ----------------------------------------------------- Schritt 3: Einrichtung
echo
echo "[3/3] Einrichtung startet ..."
echo
exec "$SETUP_BIN" "$@"
