from __future__ import annotations

from typing import Any

from ..client import DO, get_client
from ._common import envelope


def _upload(args: dict[str, Any]) -> dict[str, Any]:
    """Two-step upload: tmpUpload -> link to module.

    Accepts ``data`` (base64 file content) and links in one call by internally
    doing the two API round-trips. Returns the final link response including the
    new fileId.
    """
    c = get_client()

    # Step 1: stage the file
    step1 = c.call(DO, "uploadfile", {"data": args["data"], "module": "tmpUpload"})
    recs = c.records(step1)
    if not recs or not isinstance(recs[0], dict):
        return envelope(step1)
    tmp_id = (recs[0].get("elements") or {}).get("tmpUploadId")
    if not tmp_id:
        return envelope(step1)

    # Step 2: link to target module
    link_params: dict[str, Any] = {
        "tmpUploadId": tmp_id,
        "module": args["module"],           # estate | address | agentsLog | task
        "relatedRecordId": int(args["related_record_id"]),
        "file": args["filename"],
    }
    if "title" in args:
        link_params["title"] = args["title"]
    if "freetext" in args:
        link_params["freetext"] = args["freetext"]
    if "art" in args:
        link_params["Art"] = args["art"]
    if "document_attribute" in args:
        link_params["documentAttribute"] = args["document_attribute"]
    if "set_default_publication_rights" in args:
        link_params["setDefaultPublicationRights"] = args["set_default_publication_rights"]
    return envelope(c.call(DO, "uploadfile", link_params))


TOOLS = [
    {
        "name": "file_upload",
        "description": "Upload a file (base64) and link it to an estate, address, agentslog entry, or "
                       "task in a single call. For estate uploads the image format must be strictly "
                       "valid (minimal stub JPGs are rejected — use a real JPG/PNG/PDF).",
        "inputSchema": {
            "type": "object",
            "required": ["data", "module", "related_record_id", "filename"],
            "properties": {
                "data": {"type": "string", "description": "Base64-encoded file content"},
                "module": {"type": "string", "enum": ["estate", "address", "agentsLog", "task"]},
                "related_record_id": {"type": "integer"},
                "filename": {"type": "string"},
                "title": {"type": "string"},
                "freetext": {"type": "string"},
                "art": {"type": "string",
                        "description": "For estate: 'Foto', 'Grundriss', 'Dokument', 'Link'"},
                "document_attribute": {"type": "string",
                                       "description": "Special attributes like 'titelbild', 'grundriss' "
                                                      "(one per estate maximum)"},
                "set_default_publication_rights": {"type": "boolean"},
            },
        },
        "handler": _upload,
    },
]
