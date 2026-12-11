from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
import urllib.error
import urllib.request
from typing import Any

from .config import apply_env_file

READ = "urn:onoffice-de-ns:smart:2.5:smartml:action:read"
GET = "urn:onoffice-de-ns:smart:2.5:smartml:action:get"
CREATE = "urn:onoffice-de-ns:smart:2.5:smartml:action:create"
MODIFY = "urn:onoffice-de-ns:smart:2.5:smartml:action:modify"
DELETE = "urn:onoffice-de-ns:smart:2.5:smartml:action:delete"
DO = "urn:onoffice-de-ns:smart:2.5:smartml:action:do"

DEFAULT_URL = "https://api.onoffice.de/api/stable/api.php"


class OnOfficeError(RuntimeError):
    def __init__(self, errorcode: int, message: str, payload: dict[str, Any] | None = None):
        super().__init__(f"onOffice API error {errorcode}: {message}")
        self.errorcode = errorcode
        self.message = message
        self.payload = payload


class OnOfficeClient:
    def __init__(
        self,
        token: str | None = None,
        secret: str | None = None,
        url: str | None = None,
        timeout: float = 60.0,
    ):
        if not (token and secret):
            apply_env_file()
        self.token = token or os.environ.get("ONOFFICE_TOKEN")
        self.secret = secret or os.environ.get("ONOFFICE_SECRET")
        self.url = url or os.environ.get("ONOFFICE_API_URL") or DEFAULT_URL
        self.timeout = timeout
        if not self.token or not self.secret:
            raise RuntimeError(
                "ONOFFICE_TOKEN and ONOFFICE_SECRET must be set in env or passed explicitly"
            )

    def _sign(self, timestamp: str, resourcetype: str, actionid: str) -> str:
        msg = timestamp + self.token + resourcetype + actionid
        digest = hmac.new(self.secret.encode(), msg.encode(), hashlib.sha256).digest()
        return base64.b64encode(digest).decode()

    def call(
        self,
        actionid: str,
        resourcetype: str,
        parameters: dict[str, Any] | None = None,
        *,
        resourceid: str | int = "",
        identifier: str = "mcp",
    ) -> dict[str, Any]:
        ts = str(int(time.time()))
        payload = {
            "token": self.token,
            "request": {
                "actions": [
                    {
                        "actionid": actionid,
                        "resourceid": str(resourceid) if resourceid != "" else "",
                        "resourcetype": resourcetype,
                        "identifier": identifier,
                        "timestamp": ts,
                        "hmac": self._sign(ts, resourcetype, actionid),
                        "hmac_version": "2",
                        "parameters": parameters or {},
                    }
                ]
            },
        }

        req = urllib.request.Request(
            self.url,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                body = r.read().decode()
        except urllib.error.HTTPError as e:
            raise OnOfficeError(e.code, f"HTTP {e.code}: {e.read().decode()[:200]}")

        envelope = json.loads(body)
        results = envelope.get("response", {}).get("results") or []
        if not results:
            raise OnOfficeError(-1, "Empty response", envelope)
        first = results[0]
        st = first.get("status") or {}
        if st.get("errorcode"):
            raise OnOfficeError(st["errorcode"], st.get("message", "unknown"), first)
        return first

    # ---- Convenience wrappers (records + meta) ----

    def records(self, call_result: dict[str, Any]) -> list[dict[str, Any]]:
        data = call_result.get("data") or {}
        if not isinstance(data, dict):
            return []
        return data.get("records") or []

    def meta(self, call_result: dict[str, Any]) -> dict[str, Any]:
        data = call_result.get("data") or {}
        if not isinstance(data, dict):
            return {}
        return data.get("meta") or {}


_client: OnOfficeClient | None = None


def get_client() -> OnOfficeClient:
    global _client
    if _client is None:
        _client = OnOfficeClient()
    return _client
