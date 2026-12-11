from __future__ import annotations

from typing import Any

from ..client import DO, get_client
from ._common import envelope


def _send(args: dict[str, Any]) -> dict[str, Any]:
    c = get_client()
    params: dict[str, Any] = {
        "emailidentity": args["from_email"],
        "receiver": args["to"],
        "subject": args.get("subject", ""),
        "body": args.get("body", ""),
    }
    if "display_name" in args:
        params["displayName"] = args["display_name"]
    if "template_id" in args:
        params["templateid"] = args["template_id"]
    if "pdf_expose_identifiers" in args:
        params["pdfexposeidentifiers"] = args["pdf_expose_identifiers"]
    if "pdf_letter_ids" in args:
        params["pdfletterids"] = args["pdf_letter_ids"]
    if "cc" in args:
        params["cc"] = args["cc"]
    if "bcc" in args:
        params["bcc"] = args["bcc"]
    if "signature_id" in args:
        params["signatureid"] = args["signature_id"]
    if "estate_ids" in args:
        params["estateids"] = args["estate_ids"]
    # Default Plaintext: onOffice rendert nur bei useHtml=true, sonst erscheinen Tags als Text
    params["useHtml"] = bool(args.get("use_html", False))
    return envelope(c.call(DO, "sendmail", params))


TOOLS = [
    {
        "name": "email_send",
        "description": "Send an email via onOffice (logs automatically to agentslog). "
                       "from_email must be a configured email identity on the API user.",
        "inputSchema": {
            "type": "object",
            "required": ["from_email", "to"],
            "properties": {
                "from_email": {"type": "string", "description": "Sender identity (must be configured)"},
                "to": {"type": "array", "items": {"type": "string"}},
                "subject": {"type": "string"},
                "body": {"type": "string", "description": "Plain text by default; overridden by template_id"},
                "use_html": {"type": "boolean", "description": "Render body as HTML (default false = plain text)"},
                "signature_id": {"type": "integer", "description": "Signature to append; -1 = customer default, 0 = none. IDs via email_signature_get"},
                "estate_ids": {"type": "array", "items": {"type": "integer"}, "description": "Link estates to the mail (enables estate macros)"},
                "display_name": {"type": "string"},
                "template_id": {"type": "integer"},
                "pdf_expose_identifiers": {"type": "array", "items": {"type": "string"}},
                "pdf_letter_ids": {"type": "array", "items": {"type": "integer"}},
                "cc": {"type": "array", "items": {"type": "string"}},
                "bcc": {"type": "array", "items": {"type": "string"}},
            },
        },
        "handler": _send,
    },
]
