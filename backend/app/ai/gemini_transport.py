"""HTTPX transport for the Gemini adapter (DEL-03-03, AI-DELIVERY-01 section 1).

One synchronous call, one logical request. The per-call bound is a TOTAL deadline: the whole
exchange (connect, send, wait for the first byte, read the body) runs inside ``asyncio.wait_for``
on an ``AsyncClient``, so a stalled or slowly dripping response is cancelled and its connection
closed when the deadline passes. Per-phase HTTPX timeouts alone cannot give that bound, and
checking the clock after a blocking read returns cannot interrupt the read (measured against a
local fake server: only cancellation held the bound in every pattern).

Other boundaries kept here, so the adapter does not have to:
- https only, to the configured origin; paths are restricted to ``/v1beta/models...`` without a
  query or fragment, so the key can never end up in a URL;
- the key travels only in the ``x-goog-api-key`` header, is held as a SecretStr and is never
  printed, logged, persisted or put in an exception;
- no redirects, no environment proxies, no compression, and the response is capped after
  decoding (a declared length above the cap is refused before reading);
- no retry here: retries belong to the stage policy (three attempts, 2 s and 8 s waits);
- every failure is raised as a bare ProviderTimeout or ProviderError without a message or cause.

The worker is synchronous: each call runs its own event loop, so it must not be called from a
running loop. The key and the host were confirmed in an official sample; nothing here shows that
a live call works, and the caller of this class is expected to pass the policy's per-call bound.
"""

from __future__ import annotations

import asyncio
import json
import math
import re
from collections.abc import Callable
from typing import Any
from urllib.parse import urlsplit

import httpx
from pydantic import SecretStr

from app.ai.gemini import TransportResponse
from app.ai.runner import ProviderError, ProviderTimeout

DEFAULT_BASE_URL = "https://generativelanguage.googleapis.com"
DEFAULT_MAX_RESPONSE_BYTES = 1_048_576
MAX_RESPONSE_BYTES_LIMIT = 16 * 1024 * 1024
MAX_TIMEOUT_SECONDS = 120.0
USER_AGENT = "hiretrack-ai-worker"

_KEY = re.compile(r"[A-Za-z0-9_.~+/=:-]{1,200}")
_PATH = re.compile(r"/v1beta/models(?:/[A-Za-z0-9_.-]{1,120}(?::[A-Za-z]{1,40})?)?")


class _ResponseTooLarge(Exception):
    pass


class _UnsupportedEncoding(Exception):
    pass


def _reject_constant(name: str) -> Any:
    raise ValueError(name)


def _finite_float(text: str) -> float:
    value = float(text)
    if not math.isfinite(value):
        raise ValueError(text)
    return value


def _parse_body(raw: bytes) -> Any:
    """Strict JSON, or None when the body is empty, not UTF-8 or not strict JSON."""

    if not raw:
        return None
    try:
        return json.loads(
            raw.decode("utf-8"), parse_constant=_reject_constant, parse_float=_finite_float
        )
    except (UnicodeDecodeError, ValueError):
        return None


class HttpxTransport:
    """Implements the adapter's Transport interface (and a GET for model discovery)."""

    def __init__(
        self,
        *,
        api_key: str | SecretStr,
        base_url: str = DEFAULT_BASE_URL,
        max_response_bytes: int = DEFAULT_MAX_RESPONSE_BYTES,
        client_factory: Callable[[float], httpx.AsyncClient] | None = None,
    ) -> None:
        key = api_key.get_secret_value() if isinstance(api_key, SecretStr) else api_key
        if not isinstance(key, str) or _KEY.fullmatch(key) is None:
            raise ValueError("api_key must be a header-safe string of 1 to 200 characters")
        self._api_key = SecretStr(key)
        self._base = self._origin(base_url)
        if type(max_response_bytes) is not int or not 0 < max_response_bytes <= MAX_RESPONSE_BYTES_LIMIT:
            raise ValueError("max_response_bytes must be a positive integer within the limit")
        self._max_response_bytes = max_response_bytes
        self._client_factory = client_factory or self._default_client

    def __repr__(self) -> str:
        return f"HttpxTransport(base_url={self._base!r}, api_key=***)"

    @staticmethod
    def _origin(base_url: str) -> str:
        parsed = urlsplit(base_url) if isinstance(base_url, str) else None
        if (
            parsed is None
            or parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or parsed.path not in ("", "/")
            or any(ch.isspace() for ch in base_url)
        ):
            raise ValueError("base_url must be a plain https origin")
        return f"https://{parsed.netloc}"

    @staticmethod
    def _default_client(timeout: float) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            timeout=httpx.Timeout(timeout),
            follow_redirects=False,
            trust_env=False,  # no proxy or certificate settings taken from the environment
            http2=False,
            limits=httpx.Limits(max_connections=1, max_keepalive_connections=0),
        )

    # --- the two calls ---------------------------------------------------------------

    def post_json(self, path: str, body: dict[str, Any], *, timeout: float) -> TransportResponse:
        payload = json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8")
        return self._call("POST", path, payload, timeout)

    def get_json(self, path: str, *, timeout: float) -> TransportResponse:
        return self._call("GET", path, None, timeout)

    # --- internals -------------------------------------------------------------------

    def _call(self, method: str, path: str, payload: bytes | None, timeout: float) -> TransportResponse:
        if not isinstance(path, str) or _PATH.fullmatch(path) is None or ".." in path:
            raise ValueError("path is not an allowed Gemini models path")
        if (
            isinstance(timeout, bool)
            or not isinstance(timeout, int | float)
            or not math.isfinite(timeout)
            or not 0 < timeout <= MAX_TIMEOUT_SECONDS
        ):
            raise ValueError("timeout must be a positive number of at most 120 seconds")
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            pass
        else:
            raise RuntimeError("HttpxTransport is synchronous; do not call it from a running event loop")
        try:
            status, raw = self._run(self._exchange(method, path, payload, float(timeout)), float(timeout))
            # Parsed inside the guard: a body below the size cap can still be nested deeper than the
            # parser's recursion limit, and that RecursionError must not reach the caller.
            body = _parse_body(raw)
        except (_ResponseTooLarge, _UnsupportedEncoding):
            raise ProviderError() from None
        except (TimeoutError, httpx.TimeoutException):
            raise ProviderTimeout() from None
        except Exception:  # noqa: BLE001 - never carry a transport or library message onward
            raise ProviderError() from None
        return TransportResponse(status, body)

    @staticmethod
    def _run(exchange, timeout: float):
        """Run one exchange under a hard total deadline, name resolution included.

        ``asyncio.run`` would wait for the default executor at the end, and a stalled system
        resolver keeps one of its threads busy, so the call would outlive its deadline. The loop
        is therefore closed without joining the executor; a thread stuck in a lookup finishes on
        its own (it holds nothing but the lookup, and an interpreter exit waits for it).
        """

        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(asyncio.wait_for(exchange, timeout))
        finally:
            try:
                loop.run_until_complete(loop.shutdown_asyncgens())
            finally:
                loop.close()

    def _headers(self, with_body: bool) -> dict[str, str]:
        headers = {
            "x-goog-api-key": self._api_key.get_secret_value(),
            "accept": "application/json",
            "accept-encoding": "identity",
            "user-agent": USER_AGENT,
        }
        if with_body:
            headers["content-type"] = "application/json; charset=utf-8"
        return headers

    async def _exchange(
        self, method: str, path: str, payload: bytes | None, timeout: float
    ) -> tuple[int, bytes]:
        async with self._client_factory(timeout) as client:
            async with client.stream(
                method, self._base + path, content=payload, headers=self._headers(payload is not None)
            ) as response:
                if response.status_code == 429:
                    # The status is what the caller acts on (the first-429 stop, the retry
                    # policy). The headers already established it, so the body is neither read
                    # nor capped: an oversized or stalled body must not turn a received rate
                    # limit into a generic error. Leaving the stream closes the connection.
                    return 429, b""
                # Only the identity coding is read: the size limit then applies to the raw stream,
                # and a compressed body (a bomb) is never expanded.
                if response.headers.get("content-encoding", "").strip().lower() not in ("", "identity"):
                    raise _UnsupportedEncoding
                declared = response.headers.get("content-length")
                if declared is not None and declared.isdigit() and int(declared) > self._max_response_bytes:
                    raise _ResponseTooLarge
                chunks: list[bytes] = []
                total = 0
                async for chunk in response.aiter_raw():
                    total += len(chunk)
                    if total > self._max_response_bytes:
                        raise _ResponseTooLarge
                    chunks.append(chunk)
                return response.status_code, b"".join(chunks)
