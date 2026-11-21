"""DEL-03-03 / AI-DELIVERY-01: the HTTPX transport behind the provider boundary.

Offline only. Request/response shape and error mapping run through httpx.MockTransport; the total
per-call deadline, the response cap, redirects and connection closing run against a fake server
that listens on 127.0.0.1 only (an ephemeral port), reached through a transport that rewrites
every request to that socket. No hosted request is made and no real key exists here.
"""

import asyncio
import gzip
import json
import logging
import socket
import threading
import time
import httpx
import pytest
from pydantic import SecretStr

from app.ai.anomalies import AnomalyCode
from app.ai.gemini import GeminiProvider, TransportResponse
from app.ai.gemini_transport import DEFAULT_BASE_URL, HttpxTransport
from app.ai.pipeline import run_assessment_pipeline
from app.ai.runner import ProviderError, ProviderTimeout
from app.ai.schemas import CandidateProfile
from tests.ai.synthetic_pdf import LONG_EN, make_pdf

KEY = "synthetic-key-0123456789abcdef"
PATH = "/v1beta/models/synthetic-model:generateContent"
PROFILE = {
    "skills": ["python"],
    "experience": [],
    "education": [],
    "total_experience_years": 2,
}
GENERATED = {
    "candidates": [
        {"content": {"parts": [{"text": json.dumps(PROFILE)}]}, "finishReason": "STOP"}
    ]
}
CRITERIA = {
    "candidates": [
        {
            "content": {
                "parts": [
                    {
                        "text": json.dumps(
                            {
                                "criteria": [
                                    {"criterion": "Python experience", "type": "required",
                                     "result": "met", "evidence_refs": ["skills[0]"]}
                                ]
                            }
                        )
                    }
                ]
            },
            "finishReason": "STOP",
        }
    ]
}


# --- MockTransport helpers -----------------------------------------------------------


def streamed(handler):
    """A mock response built from `content` is already read; a network response is a raw stream."""

    def wrapper(request):
        response = handler(request)
        if hasattr(response, "_content"):
            return httpx.Response(
                response.status_code, headers=response.headers, stream=httpx.ByteStream(response.content)
            )
        return response

    return wrapper


def mock_factory(handler):
    return lambda timeout: httpx.AsyncClient(
        transport=httpx.MockTransport(streamed(handler)), timeout=timeout, follow_redirects=False
    )


def transport_for(handler, **options):
    return HttpxTransport(api_key=KEY, client_factory=mock_factory(handler), **options)


def respond(content=b"{}", status=200, headers=None):
    return lambda request: httpx.Response(status, content=content, headers=headers or {})


# --- the request ---------------------------------------------------------------------


def test_request_shape_and_headers():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json=GENERATED)

    result = transport_for(handler).post_json(PATH, {"contents": [{"parts": [{"text": "Yazılım ğüşiöç"}]}]}, timeout=5)
    assert result == TransportResponse(200, GENERATED)
    request = seen[0]
    assert request.method == "POST" and str(request.url) == DEFAULT_BASE_URL + PATH
    assert request.url.query == b"" and request.url.fragment == ""
    assert request.headers["x-goog-api-key"] == KEY
    assert request.headers["content-type"].startswith("application/json")
    assert request.headers["accept-encoding"] == "identity"
    assert request.headers["user-agent"] == "hiretrack-ai-worker"
    assert json.loads(request.content)["contents"][0]["parts"][0]["text"] == "Yazılım ğüşiöç"


def test_the_key_is_only_ever_in_the_header():
    seen = []
    transport_for(lambda r: seen.append(r) or httpx.Response(200, json={})).post_json(PATH, {"a": 1}, timeout=5)
    request = seen[0]
    assert KEY not in str(request.url) and KEY.encode() not in request.content
    assert [k for k, v in request.headers.items() if KEY in v] == ["x-goog-api-key"]


def test_get_json_is_a_bodyless_get_with_the_same_header():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={"name": "models/synthetic-model"})

    result = transport_for(handler).get_json("/v1beta/models/synthetic-model", timeout=5)
    assert result == TransportResponse(200, {"name": "models/synthetic-model"})
    assert seen[0].method == "GET" and seen[0].content == b"" and seen[0].headers["x-goog-api-key"] == KEY


def test_two_calls_in_a_row_work():
    transport = transport_for(respond(b'{"ok": true}'))
    assert transport.post_json(PATH, {}, timeout=5).body == {"ok": True}
    assert transport.post_json(PATH, {}, timeout=5).body == {"ok": True}


def test_it_refuses_to_run_inside_an_event_loop():
    transport = transport_for(respond())

    async def inside():
        transport.post_json(PATH, {}, timeout=5)

    with pytest.raises(RuntimeError):
        asyncio.run(inside())


# --- the response --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        (b'{"a": 1}', {"a": 1}),
        (b"[1, 2]", [1, 2]),
        (b"", None),
        (b"not json", None),
        (b"\xff\xfe\x00", None),
        (b'{"x": NaN}', None),
        (b'{"x": Infinity}', None),
    ],
)
def test_only_strict_json_becomes_a_body(content, expected):
    assert transport_for(respond(content)).post_json(PATH, {}, timeout=5).body == expected


@pytest.mark.parametrize("status", [200, 400, 401, 403, 404, 408, 429, 500, 503, 504])
def test_statuses_are_passed_through_for_the_adapter_to_map(status):
    assert transport_for(respond(b'{"e": 1}', status)).post_json(PATH, {}, timeout=5).status == status


def test_a_redirect_is_returned_and_never_followed():
    calls = []

    def handler(request):
        calls.append(str(request.url))
        return httpx.Response(302, headers={"Location": "https://elsewhere.example.test/x"})

    result = transport_for(handler).post_json(PATH, {}, timeout=5)
    assert result.status == 302 and calls == [DEFAULT_BASE_URL + PATH]


def test_the_default_client_never_follows_redirects_or_reads_the_environment(monkeypatch):
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.example.test:3128")
    client = HttpxTransport(api_key=KEY)._default_client(5.0)
    try:
        assert client.follow_redirects is False
        assert not client._mounts  # no proxy mounts taken from the environment
    finally:
        asyncio.run(client.aclose())


# --- the response cap ----------------------------------------------------------------


def test_a_body_at_the_cap_is_accepted_and_one_byte_more_is_refused():
    body = b'{"k": "' + b"x" * 90 + b'"}'
    cap = len(body)
    assert transport_for(respond(body), max_response_bytes=cap).post_json(PATH, {}, timeout=5).status == 200
    with pytest.raises(ProviderError):
        transport_for(respond(body + b" "), max_response_bytes=cap).post_json(PATH, {}, timeout=5)


def test_a_declared_length_above_the_cap_is_refused():
    handler = respond(b"{}", headers={"Content-Length": "1000000000"})
    with pytest.raises(ProviderError):
        transport_for(handler, max_response_bytes=1000).post_json(PATH, {}, timeout=5)


class CountingStream(httpx.AsyncByteStream):
    """A response body that records whether anybody read it."""

    def __init__(self, data):
        self.data, self.reads = data, 0

    async def __aiter__(self):
        self.reads += 1
        yield self.data


@pytest.mark.parametrize("encoding", ["gzip", "br", "deflate", "zstd", "GZIP", "gzip, identity", "identity, gzip", "x-unknown"])
def test_a_body_with_a_non_identity_content_encoding_is_refused_before_it_is_read(encoding):
    stream = CountingStream(gzip.compress(b'{"k": 1}'))
    handler = lambda request: httpx.Response(200, headers={"Content-Encoding": encoding}, stream=stream)
    with pytest.raises(ProviderError) as caught:
        transport_for(handler).post_json(PATH, {}, timeout=5)
    assert stream.reads == 0 and str(caught.value) == ""


@pytest.mark.parametrize("encoding", [None, "", "identity", "Identity", " identity "])
def test_an_identity_or_absent_content_encoding_is_accepted(encoding):
    headers = {} if encoding is None else {"Content-Encoding": encoding}
    result = transport_for(respond(b'{"k": 1}', headers=headers)).post_json(PATH, {}, timeout=5)
    assert result == TransportResponse(200, {"k": 1})


def test_a_429_is_still_returned_early_whatever_its_content_encoding():
    stream = CountingStream(gzip.compress(b"{}"))
    handler = lambda request: httpx.Response(429, headers={"Content-Encoding": "gzip"}, stream=stream)
    assert transport_for(handler).post_json(PATH, {}, timeout=5) == TransportResponse(429, None)
    assert stream.reads == 0


def test_the_size_limit_is_enforced_on_the_raw_stream_not_on_decoded_bytes():
    """With identity coding the raw bytes are the body; a chunked stream over the cap is cut off."""

    chunks = [b" " * 600, b" " * 600]

    class Chunked(httpx.AsyncByteStream):
        async def __aiter__(self):
            for chunk in chunks:
                yield chunk

    handler = lambda request: httpx.Response(200, headers={"Content-Encoding": "identity"}, stream=Chunked())
    with pytest.raises(ProviderError):
        transport_for(handler, max_response_bytes=1000).post_json(PATH, {}, timeout=5)


# --- the deadline covers name resolution ---------------------------------------------------


@pytest.mark.parametrize("call", ["get", "post"])
def test_a_stalled_resolver_cannot_hold_the_call_past_its_deadline(monkeypatch, call):
    """The default executor thread of a stalled lookup must not be joined when the call times out."""

    import socket

    release = threading.Event()

    def stalled(*args, **kwargs):
        release.wait(6)
        raise socket.gaierror("synthetic stalled resolver")

    monkeypatch.setattr(socket, "getaddrinfo", stalled)
    transport = HttpxTransport(api_key=KEY)  # the real default client, no fake server
    began = time.monotonic()
    try:
        with pytest.raises(ProviderTimeout):
            if call == "get":
                transport.get_json("/v1beta/models/synthetic", timeout=0.4)
            else:
                transport.post_json("/v1beta/models/synthetic:generateContent", {}, timeout=0.4)
        elapsed = time.monotonic() - began
    finally:
        release.set()
    assert elapsed < 0.4 + 1.5, elapsed  # unbounded behavior is the resolver's 6 s


# --- a hostile body must not leak a parser exception ----------------------------------------------

# Depths far beyond any interpreter's limit: the C recursion limit differs between CPython builds
# (1,500 levels raise on 3.12.1, but 5,000 levels parse on the 3.12.16 used by CI). Every body stays
# below the default 1 MiB size cap, so the failure is the parser's and not the size limit's.
DEEP_BODIES = {
    "deep array": b"[" * 200_000 + b"]" * 200_000,
    "deep object": b'{"a":' * 150_000 + b"1" + b"}" * 150_000,
    "deep and unbalanced": b"[" * 300_000,
}


def test_the_deep_bodies_are_under_the_size_cap_so_the_parser_is_what_fails():
    assert all(len(raw) < 1_048_576 for raw in DEEP_BODIES.values())


@pytest.mark.parametrize("name", sorted(DEEP_BODIES))
@pytest.mark.parametrize("call", ["get", "post"])
def test_a_body_nested_deeper_than_the_parser_allows_is_a_sanitized_provider_error(name, call):
    """A small body can still be deeper than the recursion limit (PR #165 review, model discovery)."""

    transport = transport_for(respond(DEEP_BODIES[name]))
    with pytest.raises(ProviderError) as caught:
        if call == "get":
            transport.get_json("/v1beta/models/synthetic", timeout=5)
        else:
            transport.post_json(PATH, {}, timeout=5)
    error = caught.value
    assert type(error) is ProviderError and str(error) == "" and error.args == ()
    assert error.__cause__ is None and error.__suppress_context__
    assert not isinstance(error, RecursionError)


@pytest.mark.parametrize("call", ["get", "post"])
def test_a_recursion_error_from_the_parser_is_a_sanitized_provider_error_on_any_interpreter(monkeypatch, call):
    """The same mapping, independent of this interpreter's recursion limit."""

    import app.ai.gemini_transport as module

    def too_deep(*args, **kwargs):
        raise RecursionError("maximum recursion depth exceeded while decoding a JSON array")

    monkeypatch.setattr(module.json, "loads", too_deep)
    transport = transport_for(respond(b"[1]"))
    with pytest.raises(ProviderError) as caught:
        if call == "get":
            transport.get_json("/v1beta/models/synthetic", timeout=5)
        else:
            transport.post_json(PATH, {}, timeout=5)
    error = caught.value
    assert type(error) is ProviderError and str(error) == "" and error.__cause__ is None
    assert "recursion" not in repr(error)


def test_a_deep_body_does_not_spoil_the_next_call():
    transport = transport_for(respond(DEEP_BODIES["deep array"]))
    with pytest.raises(ProviderError):
        transport.get_json("/v1beta/models/synthetic", timeout=5)
    ok = transport_for(respond(b'{"name": "models/synthetic"}'))
    assert ok.get_json("/v1beta/models/synthetic", timeout=5) == TransportResponse(200, {"name": "models/synthetic"})


def test_a_deep_body_under_a_429_is_still_a_429_because_it_is_never_read():
    handler = lambda request: httpx.Response(429, content=DEEP_BODIES["deep array"])
    assert transport_for(handler).get_json("/v1beta/models/synthetic", timeout=5) == TransportResponse(429, None)


def test_a_moderately_nested_body_is_still_parsed():
    body = b"[" * 400 + b"]" * 400
    result = transport_for(respond(body)).get_json("/v1beta/models/synthetic", timeout=5)
    assert result.status == 200 and isinstance(result.body, list)


@pytest.mark.parametrize(
    "raw",
    [b"\xff\xfe[]", b"NaN", b"-Infinity", b"1" * 5_000, b"1e999", b"{\x00}", b"\xef\xbb\xbf{}"],
)
def test_every_other_unusable_body_is_just_no_body(raw):
    """The other hostile inputs found by the sweep already map to None; this pins them."""

    assert transport_for(respond(raw)).get_json("/v1beta/models/synthetic", timeout=5) == TransportResponse(200, None)


# --- errors are sanitized ------------------------------------------------------------


@pytest.mark.parametrize(
    ("raised", "expected"),
    [
        (httpx.ConnectError("x-goog-api-key: SECRET at https://host/?key=SECRET"), ProviderError),
        (httpx.ReadError("SECRET"), ProviderError),
        (httpx.RemoteProtocolError("SECRET"), ProviderError),
        (httpx.UnsupportedProtocol("SECRET"), ProviderError),
        (httpx.ReadTimeout("SECRET"), ProviderTimeout),
        (httpx.ConnectTimeout("SECRET"), ProviderTimeout),
        (httpx.WriteTimeout("SECRET"), ProviderTimeout),
        (httpx.PoolTimeout("SECRET"), ProviderTimeout),
        (RuntimeError("SECRET"), ProviderError),
        (OSError("SECRET"), ProviderError),
    ],
)
def test_failures_become_bare_provider_exceptions(caplog, raised, expected):
    def handler(request):
        raise raised

    with caplog.at_level(logging.DEBUG):
        with pytest.raises(expected) as caught:
            transport_for(handler).post_json(PATH, {}, timeout=5)
    assert str(caught.value) == "" and caught.value.__cause__ is None and caught.value.args == ()
    assert "SECRET" not in repr(caught.value) and "SECRET" not in caplog.text and KEY not in caplog.text


def test_there_is_no_retry_inside_the_transport():
    calls = []
    for status in (500, 429):
        transport_for(lambda r: calls.append(1) or httpx.Response(status)).post_json(PATH, {}, timeout=5)
    assert len(calls) == 2  # one request per call, whatever the status
    calls.clear()

    def timing_out(request):
        calls.append(1)
        raise httpx.ReadTimeout("t")

    with pytest.raises(ProviderTimeout):
        transport_for(timing_out).post_json(PATH, {}, timeout=5)
    assert len(calls) == 1


# --- construction and inputs ---------------------------------------------------------


@pytest.mark.parametrize(
    "base",
    [
        "http://generativelanguage.googleapis.com",
        "ftp://generativelanguage.googleapis.com",
        "https://user:secret@generativelanguage.googleapis.com",
        "https://generativelanguage.googleapis.com/?key=x",
        "https://generativelanguage.googleapis.com/v1beta",
        "https://generativelanguage.googleapis.com#frag",
        "generativelanguage.googleapis.com",
        "",
        "https://",
    ],
)
def test_the_base_url_must_be_a_plain_https_origin(base):
    with pytest.raises(ValueError) as caught:
        HttpxTransport(api_key=KEY, base_url=base)
    assert "secret" not in str(caught.value)


@pytest.mark.parametrize("key", ["", " ", "has space", "tab\tkey", "new\nline", "ünicode-key", "x" * 201, None, 123, b"bytes"])
def test_the_key_must_be_a_plain_header_safe_string(key):
    with pytest.raises(ValueError) as caught:
        HttpxTransport(api_key=key)
    assert "ünicode" not in str(caught.value)


def test_a_secret_str_key_is_accepted_and_never_printed():
    transport = HttpxTransport(api_key=SecretStr(KEY))
    for text in (repr(transport), str(transport)):
        assert KEY not in text
    assert KEY not in repr(vars(transport))  # the attribute holds a SecretStr, whose repr is masked


@pytest.mark.parametrize(
    "path",
    [
        "/v1beta/models/synthetic-model:generateContent",
        "/v1beta/models/synthetic-model:embedContent",
        "/v1beta/models/synthetic-model",
        "/v1beta/models",
    ],
)
def test_allowed_paths(path):
    transport_for(respond()).post_json(path, {}, timeout=5)


@pytest.mark.parametrize(
    "path",
    [
        "",
        "v1beta/models/m:generateContent",
        "/v1/models/m:generateContent",
        "/v1beta/models/../x",
        "/v1beta/models/m:generateContent?key=SECRET",
        "/v1beta/models/m#frag",
        "/v1beta//models/m",
        "/v1beta/models/m n",
        "/v1beta/models/m\nHost: evil",
        "https://evil.example.test/v1beta/models/m",
        "/v1beta/" + "a" * 300,
    ],
)
def test_unsafe_paths_are_refused_before_any_request(path):
    calls = []
    with pytest.raises(ValueError):
        transport_for(lambda r: calls.append(1) or httpx.Response(200, json={})).post_json(path, {}, timeout=5)
    assert calls == []


@pytest.mark.parametrize("timeout", [0, -1, float("nan"), float("inf"), 120.01, True, "5", None])
def test_the_timeout_must_be_a_positive_bounded_number(timeout):
    with pytest.raises(ValueError):
        transport_for(respond()).post_json(PATH, {}, timeout=timeout)


@pytest.mark.parametrize("cap", [0, -1, True, 1.5, "100", 10**9])
def test_the_response_cap_must_be_a_bounded_positive_integer(cap):
    with pytest.raises(ValueError):
        HttpxTransport(api_key=KEY, max_response_bytes=cap)


# --- a local-only fake provider, reached through real sockets --------------------------


class FakeProvider:
    """Listens on 127.0.0.1 only. The model id in the path selects the behavior."""

    def __init__(self):
        self.listener = socket.socket()
        self.listener.bind(("127.0.0.1", 0))
        self.listener.listen(16)
        self.port = self.listener.getsockname()[1]
        self.requests = []  # (path, headers, body)
        self.closed_by_client = []  # monotonic times at which a client hang-up was noticed
        self._stop = False
        threading.Thread(target=self._accept, daemon=True).start()

    def close(self):
        self._stop = True
        self.listener.close()

    def _accept(self):
        while not self._stop:
            try:
                conn, _ = self.listener.accept()
            except OSError:
                return
            threading.Thread(target=self._handle, args=(conn,), daemon=True).start()

    def _client_gone(self, conn):
        conn.setblocking(False)
        try:
            return conn.recv(1) == b""
        except BlockingIOError:
            return False
        except OSError:
            return True

    def _hold(self, conn, seconds):
        """Stay silent for up to `seconds`, recording when the client hangs up."""
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if self._client_gone(conn):
                self.closed_by_client.append(time.monotonic())
                return
            time.sleep(0.02)

    def _handle(self, conn):
        try:
            data = b""
            while b"\r\n\r\n" not in data:
                chunk = conn.recv(4096)
                if not chunk:
                    return
                data += chunk
            head, _, rest = data.partition(b"\r\n\r\n")
            lines = head.decode("latin-1").split("\r\n")
            path = lines[0].split(" ")[1]
            headers = {k.lower(): v for k, v in (l.split(": ", 1) for l in lines[1:] if ": " in l)}
            length = int(headers.get("content-length", 0))
            while len(rest) < length:
                rest += conn.recv(4096)
            self.requests.append((path, headers, rest))
            mode = path.rsplit("/", 1)[-1].split(":")[0]
            conn.setblocking(True)
            getattr(self, "mode_" + mode, self.mode_ok)(conn)
        except (OSError, ValueError, IndexError):
            pass
        finally:
            conn.close()

    @staticmethod
    def _send(conn, status, body, extra=b""):
        conn.sendall(
            b"HTTP/1.1 " + status + b"\r\nContent-Type: application/json\r\nContent-Length: "
            + str(len(body)).encode() + b"\r\nConnection: close\r\n" + extra + b"\r\n" + body
        )

    def mode_ok(self, conn):
        self._send(conn, b"200 OK", json.dumps(GENERATED).encode())

    def mode_criteria(self, conn):
        self._send(conn, b"200 OK", json.dumps(CRITERIA).encode())

    def mode_err500(self, conn):
        self._send(conn, b"500 Internal Server Error", b'{"error": {"message": "SECRET provider text"}}')

    def mode_redirect(self, conn):
        self._send(conn, b"302 Found", b"", b"Location: /v1beta/models/ok:generateContent\r\n")

    def mode_drip(self, conn):  # a byte every 0.3 s: alive, but far too slow overall
        conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 100\r\nConnection: close\r\n\r\n")
        for _ in range(100):
            time.sleep(0.3)
            conn.sendall(b"x")

    def mode_stall(self, conn):  # headers, then silence
        conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 100\r\nConnection: close\r\n\r\n")
        self._hold(conn, 8)

    def mode_latestall(self, conn):  # drips for about 1.6 s, then silence
        conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 100\r\nConnection: close\r\n\r\n")
        for _ in range(6):
            time.sleep(0.27)
            conn.sendall(b"x")
        self._hold(conn, 8)

    def mode_limited_huge(self, conn):  # a 429 whose body is far above the cap
        conn.sendall(b"HTTP/1.1 429 Too Many Requests\r\nContent-Length: 100000000\r\nConnection: close\r\n\r\n")
        try:
            for _ in range(2000):
                conn.sendall(b"y" * 65536)
        except OSError:
            self.closed_by_client.append(time.monotonic())

    def mode_limited_stall(self, conn):  # a 429 whose body never arrives
        conn.sendall(b"HTTP/1.1 429 Too Many Requests\r\nContent-Length: 100\r\nConnection: close\r\n\r\n")
        self._hold(conn, 8)

    def mode_limited_drip(self, conn):  # a 429 whose body drips too slowly to finish
        conn.sendall(b"HTTP/1.1 429 Too Many Requests\r\nContent-Length: 100\r\nConnection: close\r\n\r\n")
        try:
            for _ in range(100):
                time.sleep(0.3)
                conn.sendall(b"x")
        except OSError:
            self.closed_by_client.append(time.monotonic())

    def mode_limited_gzip(self, conn):  # a 429 whose body claims a coding and would expand far above the cap
        self._send(conn, b"429 Too Many Requests", gzip.compress(b"0" * 5_000_000), b"Content-Encoding: gzip\r\n")

    def mode_limited_deep(self, conn):  # a 429 whose JSON body is nested far deeper than any parser accepts
        self._send(conn, b"429 Too Many Requests", b"[" * 200_000 + b"]" * 200_000)

    def mode_gzipbomb(self, conn):  # a small compressed body that would expand far above the cap
        bomb = gzip.compress(b"0" * 5_000_000)
        self._send(conn, b"200 OK", bomb, b"Content-Encoding: gzip\r\n")

    def mode_silent(self, conn):  # reads the request and never answers
        self._hold(conn, 8)

    def mode_huge(self, conn):  # streams far more than the cap, quickly
        conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 100000000\r\nConnection: close\r\n\r\n")
        try:
            for _ in range(2000):
                conn.sendall(b"y" * 65536)
        except OSError:
            self.closed_by_client.append(time.monotonic())


class Rewrite(httpx.AsyncBaseTransport):
    """Sends every request, whatever its URL, to the fake server's socket (plain HTTP)."""

    def __init__(self, port):
        self.port = port
        self.inner = httpx.AsyncHTTPTransport()

    async def handle_async_request(self, request):
        request.url = request.url.copy_with(scheme="http", host="127.0.0.1", port=self.port)
        return await self.inner.handle_async_request(request)

    async def aclose(self):
        await self.inner.aclose()


@pytest.fixture
def server():
    fake = FakeProvider()
    yield fake
    fake.close()


def real_transport(server, **options):
    return HttpxTransport(
        api_key=KEY,
        client_factory=lambda timeout: httpx.AsyncClient(
            transport=Rewrite(server.port), timeout=timeout, follow_redirects=False
        ),
        **options,
    )


def model_path(mode):
    return f"/v1beta/models/{mode}:generateContent"


BOUND = 0.4  # the scaled per-call deadline in seconds
SLACK = 1.0  # scheduling slack on top of it; unbounded behavior is 3 s or more


def timed(fn):
    start = time.monotonic()
    try:
        return fn(), time.monotonic() - start
    except Exception as exc:  # noqa: BLE001 - the test inspects the type
        return exc, time.monotonic() - start


def test_a_normal_answer_comes_back_through_real_sockets(server):
    result = real_transport(server).post_json(model_path("ok"), {"a": 1}, timeout=BOUND)
    assert result == TransportResponse(200, GENERATED)
    path, headers, body = server.requests[0]
    assert path == model_path("ok") and headers["x-goog-api-key"] == KEY and json.loads(body) == {"a": 1}


@pytest.mark.parametrize("mode", ["drip", "stall", "latestall", "silent"])
def test_the_total_deadline_holds_whatever_the_server_does(server, mode):
    outcome, elapsed = timed(lambda: real_transport(server).post_json(model_path(mode), {}, timeout=BOUND))
    assert isinstance(outcome, ProviderTimeout), outcome
    assert elapsed < BOUND + SLACK


@pytest.mark.parametrize("mode", ["stall", "silent"])
def test_hitting_the_deadline_closes_the_connection(server, mode):
    started = time.monotonic()
    with pytest.raises(ProviderTimeout):
        real_transport(server).post_json(model_path(mode), {}, timeout=BOUND)
    deadline = time.monotonic() + 1.0
    while not server.closed_by_client and time.monotonic() < deadline:
        time.sleep(0.02)
    assert server.closed_by_client, "the server never saw the client hang up"
    assert server.closed_by_client[0] - started < BOUND + 1.0


def test_an_oversized_stream_is_cut_off_and_refused(server):
    outcome, elapsed = timed(lambda: real_transport(server, max_response_bytes=100_000).post_json(model_path("huge"), {}, timeout=5))
    assert isinstance(outcome, ProviderError) and elapsed < 3
    deadline = time.monotonic() + 1.0
    while not server.closed_by_client and time.monotonic() < deadline:
        time.sleep(0.02)
    assert server.closed_by_client  # it stopped reading, it did not drain the stream


@pytest.mark.parametrize("mode", ["limited_huge", "limited_stall", "limited_drip"])
def test_a_received_429_is_kept_whatever_its_body_does(server, mode):
    """The status arrived with the headers; an oversized or stalled body must not hide it."""

    outcome, elapsed = timed(lambda: real_transport(server, max_response_bytes=100_000).post_json(model_path(mode), {}, timeout=5))
    assert outcome == TransportResponse(429, None), outcome
    assert elapsed < 2  # it did not wait for the body or for the deadline
    deadline = time.monotonic() + 1.0
    while not server.closed_by_client and time.monotonic() < deadline:
        time.sleep(0.02)
    assert server.closed_by_client  # the unread body was abandoned, not drained
    assert len(server.requests) == 1


def test_a_received_429_is_kept_when_the_body_cannot_be_read_through_a_mock():
    class Breaks(httpx.AsyncByteStream):
        async def __aiter__(self):
            raise httpx.ReadTimeout("stalled body")
            yield b""

    def handler(request):
        return httpx.Response(429, headers={"content-length": "2000000"}, stream=Breaks())

    assert transport_for(handler, max_response_bytes=1000).post_json(PATH, {}, timeout=5) == TransportResponse(429, None)


def test_an_oversized_non_429_error_is_still_refused(server):
    mock = lambda r: httpx.Response(500, headers={"content-length": "2000000"}, content=b"x" * 2_000_000)
    with pytest.raises(ProviderError):
        transport_for(mock, max_response_bytes=1000).post_json(PATH, {}, timeout=5)


def test_a_compressed_body_is_refused_over_a_real_socket_without_being_expanded(server):
    outcome, elapsed = timed(
        lambda: real_transport(server, max_response_bytes=100_000).post_json(model_path("gzipbomb"), {}, timeout=5)
    )
    assert isinstance(outcome, ProviderError) and elapsed < 2
    assert len(server.requests) == 1
    assert server.requests[0][1]["accept-encoding"] == "identity"  # we asked for none


def test_a_real_redirect_is_not_followed(server):
    result = real_transport(server).post_json(model_path("redirect"), {}, timeout=BOUND)
    assert result.status == 302
    assert [path for path, _, _ in server.requests] == [model_path("redirect")]


def test_a_server_error_is_one_request_and_its_text_never_surfaces(server, caplog):
    with caplog.at_level(logging.DEBUG):
        result = real_transport(server).post_json(model_path("err500"), {}, timeout=BOUND)
    assert result.status == 500 and len(server.requests) == 1
    assert "SECRET provider text" not in caplog.text and KEY not in caplog.text


# --- through the adapter and the pipeline ---------------------------------------------


def adapter(server, model_id, timeout=BOUND):
    return GeminiProvider(
        model_id=model_id,
        embedding_model_id="embedding-model",
        transport=real_transport(server),
        timeout_seconds=timeout,
    )


def test_the_adapter_works_end_to_end_over_the_transport(server):
    assert adapter(server, "ok").extract_profile("Synthetic masked resume text").skills == ["python"]
    profile = CandidateProfile.model_validate(PROFILE)
    criteria = adapter(server, "criteria").assess(profile, ["Python experience"], [])
    assert [c.criterion for c in criteria] == ["Python experience"]


def test_a_stalled_provider_is_a_provider_timeout_through_the_adapter(server):
    outcome, elapsed = timed(lambda: adapter(server, "silent").extract_profile("text"))
    assert isinstance(outcome, ProviderTimeout) and elapsed < BOUND + SLACK


def test_a_stalled_provider_fails_the_stage_with_the_timeout_code_after_three_bounded_attempts(server):
    sleeps = []
    start = time.monotonic()
    result = run_assessment_pipeline(
        application_id="6720a0e2c9e77b0012ab3411", run_id="run-1", pdf_bytes=make_pdf([LONG_EN]),
        required=["Python experience"], preferred=[], provider=adapter(server, "silent"), sleep=sleeps.append,
    )
    assert result.processing_status == "failed" and result.anomaly_code is AnomalyCode.PROVIDER_TIMEOUT
    assert sleeps == [2, 8] and len(server.requests) == 3
    assert time.monotonic() - start < 3 * (BOUND + SLACK)  # three attempts, each bounded; no real waiting
    assert result.fit_rating is None


def test_nothing_from_the_provider_or_the_key_reaches_the_result(server):
    result = run_assessment_pipeline(
        application_id="6720a0e2c9e77b0012ab3411", run_id="run-1", pdf_bytes=make_pdf([LONG_EN]),
        required=["Python experience"], preferred=[], provider=adapter(server, "err500"), sleep=lambda s: None,
    )
    dump = repr(result) + repr(result.to_assessment())
    assert "SECRET provider text" not in dump and KEY not in dump
