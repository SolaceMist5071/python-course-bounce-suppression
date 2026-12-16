"""Small typed client for the email calls used by the course workflow."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any


class InfraiError(RuntimeError):
    def __init__(self, error: Any, status: int):
        super().__init__(str(error))
        self.error = error
        self.status = status


@dataclass(frozen=True)
class EmailRequest:
    to: str
    subject: str
    body: str

    def as_json(self) -> dict[str, str]:
        return {"to": self.to, "subject": self.subject, "body": self.body}


class InfraiEmail:
    def __init__(self, key: str | None = None, opener: Any = urllib.request.urlopen):
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.opener = opener
        self.base_url = "https://api.infrai.cc"

    def _request(self, method: str, path: str, payload: Any = None, query: dict[str, str] | None = None) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        if query:
            url = f"{url}?{urllib.parse.urlencode(query)}"
        headers = {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        for attempt in range(3):
            request = urllib.request.Request(url, data=data, headers=headers, method=method)
            try:
                response = self.opener(request)
                status = getattr(response, "status", 200)
                envelope = json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                status = exc.code
                envelope = json.loads(exc.read().decode("utf-8"))
            if not envelope.get("ok"):
                if status == 429 and attempt < 2:
                    delay = float(getattr(response if "response" in locals() else exc, "headers", {}).get("Retry-After", 2 ** attempt))
                    time.sleep(delay)
                    continue
                raise InfraiError(envelope.get("error", "request rejected"), status)
            return envelope
        raise InfraiError("request rejected", 429)

    def send(self, request: EmailRequest, request_id: str) -> dict[str, Any]:
        headers_request = urllib.request.Request
        original = self.opener

        def with_idempotency(req: Any) -> Any:
            req.add_header("Idempotency-Key", request_id)
            return req

        def opener(req: Any) -> Any:
            return original(with_idempotency(req))

        client = InfraiEmail(self.key, opener)
        client.base_url = self.base_url
        return client._request("POST", "/v1/email/send", request.as_json())

    def suppression_check(self, email: str) -> bool:
        envelope = self._request("GET", f"/v1/email/suppression/check/{urllib.parse.quote(email, safe='')}")
        data = envelope.get("data") or {}
        return bool(data.get("suppressed", data.get("exists", False)))

    def suppression_add(self, email: str, request_id: str) -> dict[str, Any]:
        return self._write_with_key("POST", "/v1/email/suppression/add", {"email": email}, request_id)

    def event_list(self, message_id: str) -> dict[str, Any]:
        return self._request("GET", "/v1/email/event/list", query={"message_id": message_id})

    def _write_with_key(self, method: str, path: str, payload: Any, request_id: str) -> dict[str, Any]:
        original = self.opener

        def opener(req: Any) -> Any:
            req.add_header("Idempotency-Key", request_id)
            return original(req)

        client = InfraiEmail(self.key, opener)
        client.base_url = self.base_url
        return client._request(method, path, payload)
