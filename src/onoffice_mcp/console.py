"""Konsolen-Ausgabe, die auch in der Windows-Eingabeaufforderung durchläuft.

Die Ausgabe der beiden CLI-Programme (`onoffice-mcp-setup`, `onoffice-mcp-doctor`)
nutzt Symbole wie ✓ und ✗. Unter Windows läuft die Konsole standardmäßig in einer
Codepage wie cp1252, die diese Zeichen nicht kennt — `print` bricht dann mit
`UnicodeEncodeError` ab, und zwar mitten im Health-Check. Beim Kunden sah das aus
wie ein Absturz des Prüfprogramms.

`prepare()` stellt die Ausgabe deshalb auf UTF-8 um und ersetzt Unkodierbares
statt zu scheitern. Kann die Konsole danach trotzdem kein UTF-8, liefert `sym()`
ASCII-Ersatz — lesbar statt Fragezeichen.
"""

from __future__ import annotations

import sys

# key -> (schön, ASCII-Ersatz)
_SYMBOLS = {
    "ok":     ("✓", "OK"),
    "fail":   ("✗", "X"),
    "warn":   ("!", "!"),
    "skip":   ("–", "-"),
    "arrow":  ("→", "->"),
    "bullet": ("•", "*"),
    "done":   ("🎉", "*"),
    "rule":   ("═", "="),
}

_unicode_ok: bool | None = None


def prepare() -> None:
    """Ausgabe-Ströme so einstellen, dass Symbole keinen Abbruch verursachen."""
    global _unicode_ok
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            # Encoding lässt sich nicht wechseln (z. B. umgeleitete Ausgabe):
            # dann wenigstens nicht mehr an einzelnen Zeichen abbrechen.
            try:
                reconfigure(errors="replace")
            except Exception:
                pass
    _unicode_ok = _probe_unicode()


def _probe_unicode() -> bool:
    encoding = (getattr(sys.stdout, "encoding", "") or "").lower()
    if "utf" in encoding:
        return True
    try:
        "✓".encode(encoding or "ascii")
        return True
    except (LookupError, UnicodeEncodeError):
        return False


def sym(key: str) -> str:
    """Symbol für diese Konsole: schön, wenn sie es darstellen kann, sonst ASCII."""
    fancy, plain = _SYMBOLS.get(key, ("?", "?"))
    global _unicode_ok
    if _unicode_ok is None:
        _unicode_ok = _probe_unicode()
    return fancy if _unicode_ok else plain


def rule(width: int = 60) -> str:
    return sym("rule") * width
