from __future__ import annotations

import base64
import zlib
from typing import Any

from ..client import GET, get_client
from ._common import envelope


def _templates(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    return envelope(c.call(GET, "templates", {"type": "pdf"}))


def _generate(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    params: dict[str, Any] = {
        "estateid": int(args["estate_id"]),
        "template": args["template"],
        "gzcompress": args.get("gzcompress", True),
    }
    if "language" in args:
        params["language"] = args["language"]
    if "force_estate_location" in args:
        params["forceEstateLocation"] = args["force_estate_location"]
    result = c.call(GET, "pdf", params)
    recs = c.records(result)
    if not recs or not isinstance(recs[0], dict):
        return envelope(result)

    el = recs[0].get("elements", {})
    doc_b64 = el.get("document", "") if isinstance(el, dict) else ""
    if doc_b64:
        raw = base64.b64decode(doc_b64)
        if params["gzcompress"]:
            try:
                raw = zlib.decompress(raw)
            except zlib.error:
                pass
        # Re-encode cleanly for transport; let the caller decide about storage.
        return {
            "template": args["template"],
            "estate_id": int(args["estate_id"]),
            "pdf_base64": base64.b64encode(raw).decode(),
            "pdf_size": len(raw),
        }
    return envelope(result)


TOOLS = [
    {
        "name": "pdf_expose_templates",
        "description": "List available PDF exposé templates (Alba, Aurora, Cosmo, etc.) with their identifiers.",
        "inputSchema": {"type": "object", "properties": {}},
        "handler": _templates,
    },
    {
        "name": "pdf_expose_generate",
        "description": "Generate a PDF exposé for an estate. Returns the decoded PDF as base64.",
        "inputSchema": {
            "type": "object",
            "required": ["estate_id", "template"],
            "properties": {
                "estate_id": {"type": "integer"},
                "template": {"type": "string",
                             "description": "Template identifier from pdf_expose_templates, e.g. "
                                            "'urn:onoffice-de-ns:smart:2.5:pdf:expose:lang:Exposé Alba'"},
                "language": {"type": "string", "default": "DEU"},
                "force_estate_location": {"type": "boolean"},
                "gzcompress": {"type": "boolean", "default": True},
            },
        },
        "handler": _generate,
    },
]
