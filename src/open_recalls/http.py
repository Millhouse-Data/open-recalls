"""Lightweight zero-dependency HTTP client with gzip support and injectable transport."""

from __future__ import annotations

import gzip
import json
import urllib.error
import urllib.request
from typing import Any, Callable

from .models import SourceError

DEFAULT_USER_AGENT = "open-recalls/0.1.0 (+https://github.com/Millhouse-Data/open-recalls)"

Transport = Callable[
    [str, str, dict[str, str], bytes | None, float],
    tuple[int, dict[str, str], bytes],
]


class HttpClient:
    """Minimal stdlib HTTP client for public JSON feeds."""

    def __init__(
        self,
        *,
        user_agent: str = DEFAULT_USER_AGENT,
        timeout: float = 20.0,
        transport: Transport | None = None,
    ) -> None:
        self.user_agent = user_agent
        self.timeout = timeout
        self._transport = transport or _urllib_transport

    def request_bytes(
        self,
        source: str,
        method: str,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        json_body: Any = None,
    ) -> bytes:
        """Execute an HTTP request and return decompressed response bytes."""
        req_headers: dict[str, str] = {
            "User-Agent": self.user_agent,
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
        }
        if headers:
            req_headers.update(headers)

        body: bytes | None = None
        if json_body is not None:
            body = json.dumps(json_body).encode("utf-8")
            req_headers.setdefault("Content-Type", "application/json")

        try:
            status, resp_headers, raw = self._transport(
                method.upper(),
                url,
                req_headers,
                body,
                self.timeout,
            )
        except SourceError:
            raise
        except Exception as exc:
            raise SourceError(source, f"Network request failed: {exc}") from exc

        if status < 200 or status >= 300:
            raise SourceError(
                source,
                f"Upstream returned HTTP {status} for {url}",
                status_code=status,
            )

        encoding = _header_ci(resp_headers, "content-encoding").lower()
        if "gzip" in encoding or raw[:2] == b"\x1f\x8b":
            try:
                raw = gzip.decompress(raw)
            except OSError as exc:
                raise SourceError(source, f"Failed to decompress gzip payload: {exc}") from exc

        return raw

    def get_json(
        self,
        source: str,
        url: str,
        *,
        headers: dict[str, str] | None = None,
    ) -> Any:
        """Perform a GET request and decode the JSON payload."""
        raw = self.request_bytes(source, "GET", url, headers=headers)
        return _decode_json(source, raw)

    def post_json(
        self,
        source: str,
        url: str,
        payload: Any,
        *,
        headers: dict[str, str] | None = None,
    ) -> Any:
        """Perform a POST request with a JSON body and decode the JSON response."""
        raw = self.request_bytes(source, "POST", url, headers=headers, json_body=payload)
        return _decode_json(source, raw)


def _decode_json(source: str, raw: bytes) -> Any:
    try:
        return json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SourceError(source, f"Invalid JSON payload: {exc}") from exc


def _header_ci(headers: dict[str, str], target: str) -> str:
    lower = target.lower()
    for key, value in headers.items():
        if key.lower() == lower:
            return value
    return ""


def _urllib_transport(
    method: str,
    url: str,
    headers: dict[str, str],
    body: bytes | None,
    timeout: float,
) -> tuple[int, dict[str, str], bytes]:
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp_headers = {k: v for k, v in resp.headers.items()}
            return int(resp.status), resp_headers, resp.read()
    except urllib.error.HTTPError as exc:
        resp_headers = {k: v for k, v in exc.headers.items()} if exc.headers else {}
        return int(exc.code), resp_headers, exc.read() if exc.fp else b""
