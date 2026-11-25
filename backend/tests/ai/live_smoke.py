"""Bounded live smoke test for the Gemini adapter (DEL-03-03 / #99, AI-DELIVERY-01 section 2).

Run by hand, once, by the person holding the key:

    HIRETRACK_SMOKE_GEMINI_KEY=... python -m tests.ai.live_smoke \\
        --generation-model <id> --embedding-model <id> \\
        --authorization https://github.com/bufubro-1/HireTrack/issues/99#issuecomment-<id>

The accepted envelope: one entirely synthetic Turkish resume and one entirely synthetic English
resume, at most 12 API requests in total (model discovery, processing and every retry), a stop on
the first 429, no automatic switch to paid usage or to another model, and only sanitized metadata
recorded. This is a smoke test, not language-quality or matching acceptance.

The per-call bound is 45 s (the worker policy) unless ``--call-timeout-seconds 90`` is given, which the PM approved
on #99 (24 November 2026) for a single diagnostic run only; no other value is accepted, and the value used is printed
in the report.

What this tool does, in order, and refuses to go on when any step fails:

1. needs the recorded authorization URL and the key in the environment (never as an argument);
2. runs the offline gate: the real HttpxTransport inside the real RequestBudget against a fake
   server on 127.0.0.1 must stop at the first 429 whatever the body does (oversized, stalled,
   slow, claiming a coding, nested far too deep) with exactly one request sent, and the default
   client the live transport will use must follow no redirect and take nothing from the
   environment (no proxy, no certificate setting), since it carries the key. A failure aborts
   before any hosted request;
3. verifies both model ids with one GET each (they count toward the 12): a 200 is not enough, the
   answer must be a JSON object whose `name` is exactly `models/<id>`. The supported generation
   method is reported as a flag and does not decide the run;
4. runs the pipeline on the Turkish and then the English resume, skipping the second when the
   first ended the run with a 429;
5. announces each request on stderr as it ends (`[3/12] generate -> http 503 in 5.4 s`), so a long run is not
   mistaken for a hang;
6. prints one JSON object with metadata only: request ledger, budget summary, stage statuses, every
   stage attempt with its anomaly code and duration, and versions. Each ledger row carries a `response` with facts
   about the answer, never the answer: the HTTP status, the error status or finish reason from a fixed list
   (anything else is "unlisted"), whether the prompt was blocked, the number of candidates, the size of the text,
   its JSON kind, plain token counts (including thought tokens), the embedding length and, for an answer that
   does not fit the schema, the failing field names of our own schema. Each provider attempt names its ledger
   row (`request_index`). No prompts, resume text, answers,
   profile, criteria, rating, key or header.

It stores nothing on disk and a new process starts a new budget. The key is read from the
environment only, held as a secret value and never written to the output. Exit status: 0 both
resumes ran, 1 the run was stopped or failed, 2 refused to start.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections.abc import Callable, Mapping
from dataclasses import asdict
from typing import Any, TextIO

from pydantic import BaseModel, SecretStr, ValidationError

from app.ai.anomalies import StageName
from app.ai.gemini import MAX_CRITERIA, GeminiProvider, ProviderRateLimited
from app.ai.gemini_budget import MAX_REQUESTS, BudgetExhausted, RequestBudget
from app.ai.gemini_transport import HttpxTransport
from app.ai.pipeline import run_assessment_pipeline
from app.ai.runner import ProviderError, ProviderTimeout
from app.ai.schemas import CandidateProfile, CriterionResult
from tests.ai.synthetic_pdf import LONG_EN, LONG_TR, make_pdf

KEY_ENV = "HIRETRACK_SMOKE_GEMINI_KEY"
# The per-call bound. 45 s is the worker policy's. 90 s was approved by the PM on #99 (24 November 2026) for a single
# diagnostic run, to see whether a slow answer completes; it is not a runtime policy change. No other value is accepted,
# and both stay within the transport's own ceiling.
ALLOWED_CALL_TIMEOUTS = (45, 90)
DEFAULT_CALL_TIMEOUT_SECONDS = 45
REQUIRED = ["Python experience"]
PREFERRED = ["FastAPI knowledge"]
_AUTHORIZATION = re.compile(r"https://github\.com/bufubro-1/HireTrack/issues/99#issuecomment-\d{5,20}")
_MODEL_ID = re.compile(r"[A-Za-z0-9_.-]{1,120}")
_RESUMES = (("tr", LONG_TR, "6720a0e2c9e77b0012ab3411"), ("en", LONG_EN, "6720a0e2c9e77b0012ab3412"))


# --- what each answer looked like: metadata only --------------------------------------------------------------------------
#
# A rejected `200` has seven possible reasons in the adapter and they collapse into two anomaly codes. So that one run
# can tell them apart, each request gets a `response` of facts about the answer, never the answer. Every free-text or
# provider-chosen value is either a number, a bool, a name from one of these fixed lists (anything else is reported as
# "unlisted") or a field name of our own schema (anything else is "?").

FINISH_REASONS = frozenset({
    "STOP", "MAX_TOKENS", "SAFETY", "RECITATION", "LANGUAGE", "OTHER", "BLOCKLIST", "PROHIBITED_CONTENT", "SPII",
    "MALFORMED_FUNCTION_CALL", "FINISH_REASON_UNSPECIFIED", "IMAGE_SAFETY",
})
BLOCK_REASONS = frozenset({"SAFETY", "OTHER", "BLOCKLIST", "PROHIBITED_CONTENT", "IMAGE_SAFETY", "BLOCK_REASON_UNSPECIFIED"})
ERROR_STATUSES = frozenset({
    "INVALID_ARGUMENT", "FAILED_PRECONDITION", "PERMISSION_DENIED", "NOT_FOUND", "RESOURCE_EXHAUSTED", "UNAUTHENTICATED",
    "INTERNAL", "UNAVAILABLE", "DEADLINE_EXCEEDED", "CANCELLED", "UNKNOWN",
})
_USAGE_FIELDS = {
    "promptTokenCount": "prompt_tokens", "candidatesTokenCount": "output_tokens",
    "thoughtsTokenCount": "thought_tokens", "totalTokenCount": "total_tokens",
}
_MAX_COUNT = 10 ** 9
_ERROR_TYPE = re.compile(r"[a-z_]{1,40}")
_MAX_ISSUES = 12


def _listed(value: Any, allowed: frozenset[str]) -> str | None:
    if not isinstance(value, str) or not value:
        return None
    return value if value in allowed else "unlisted"


def _count(value: Any) -> int | None:
    return value if type(value) is int and 0 <= value < _MAX_COUNT else None


def _schema_names(*models: type[BaseModel]) -> frozenset[str]:
    """Every field name of the given models and of the models nested in them: our schema's vocabulary."""

    names: set[str] = set()
    pending = list(models)
    seen: set[type] = set()

    def nested(annotation: Any):
        if isinstance(annotation, type) and issubclass(annotation, BaseModel):
            yield annotation
        for argument in getattr(annotation, "__args__", ()):
            yield from nested(argument)

    while pending:
        model = pending.pop()
        if model in seen:
            continue
        seen.add(model)
        for name, field in model.model_fields.items():
            names.add(name)
            pending.extend(nested(field.annotation))
    return frozenset(names)


_SCHEMA_NAMES = _schema_names(CandidateProfile, CriterionResult) | {"criteria"}


def _reject_constant(name: str) -> Any:
    raise ValueError(name)


def _json_kind(value: Any) -> str:
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    if isinstance(value, str):
        return "string"
    if isinstance(value, bool):
        return "boolean"
    if value is None:
        return "null"
    return "number"


def _generate_facts(body: Any) -> tuple[dict[str, Any], Any]:
    """Facts about a generate answer, and the parsed JSON (kept in memory only, never printed)."""

    facts: dict[str, Any] = {}
    parsed: Any = None
    if not isinstance(body, dict):
        return facts, parsed
    feedback = body.get("promptFeedback")
    block = _listed(feedback.get("blockReason"), BLOCK_REASONS) if isinstance(feedback, dict) else None
    if block is not None:
        facts["block_reason"] = block
    candidates = body.get("candidates")
    facts["candidates"] = len(candidates) if isinstance(candidates, list) else 0
    first = candidates[0] if isinstance(candidates, list) and candidates else None
    if isinstance(first, dict):
        finish = _listed(first.get("finishReason"), FINISH_REASONS)
        if finish is not None:
            facts["finish_reason"] = finish
        content = first.get("content")
        parts = content.get("parts") if isinstance(content, dict) else None
        texts = [p["text"] for p in parts if isinstance(p, dict) and isinstance(p.get("text"), str)] if isinstance(parts, list) else []
        facts["text_parts"] = len(texts)
        if texts:
            text = "".join(texts)
            facts["text_chars"] = len(text)
            try:
                parsed = json.loads(text, parse_constant=_reject_constant)
                facts["json"] = _json_kind(parsed)
            except (ValueError, RecursionError):
                facts["json"] = "invalid"
    usage = body.get("usageMetadata")
    if isinstance(usage, dict):
        counted = {name: _count(usage.get(source)) for source, name in _USAGE_FIELDS.items()}
        counted = {name: value for name, value in counted.items() if value is not None}
        if counted:
            facts["usage"] = counted
    return facts, parsed


def _response_facts(path: str, response: Any) -> tuple[dict[str, Any], Any]:
    facts: dict[str, Any] = {"http": response.status}
    body = response.body
    if not 200 <= response.status < 300:
        error = body.get("error") if isinstance(body, dict) else None
        status = _listed(error.get("status"), ERROR_STATUSES) if isinstance(error, dict) else None
        if status is not None:
            facts["error_status"] = status
        return facts, None
    if ":generateContent" in path:
        more, parsed = _generate_facts(body)
        return {**facts, **more}, parsed
    if ":embedContent" in path:
        embedding = body.get("embedding") if isinstance(body, dict) else None
        values = embedding.get("values") if isinstance(embedding, dict) else None
        if isinstance(values, list):
            facts["vector_length"] = len(values)
    return facts, None


def _issue(error: dict[str, Any], prefix: tuple[str, ...]) -> dict[str, str]:
    segments = [
        "*" if isinstance(part, int) else (part if isinstance(part, str) and part in _SCHEMA_NAMES else "?")
        for part in error.get("loc", ())
    ]
    kind = error.get("type")
    return {
        "field": ".".join([*prefix, *segments]) or "?",
        "type": kind if isinstance(kind, str) and _ERROR_TYPE.fullmatch(kind) else "unlisted",
    }


def _schema_issues(stage: StageName, data: Any) -> list[dict[str, str]]:
    """Which fields of OUR schema an answer fails, validated with the same models the adapter uses. No values."""

    errors: list[dict[str, str]] = []
    if stage is StageName.PROFILE_EXTRACTION:
        try:
            CandidateProfile.model_validate(data)
        except ValidationError as exc:
            errors = [_issue(error, ()) for error in exc.errors()]
    elif stage is StageName.ASSESSMENT:
        criteria = data.get("criteria") if isinstance(data, dict) else None
        if not isinstance(criteria, list):
            return [{"field": "criteria", "type": "not_a_list"}]
        if len(criteria) > MAX_CRITERIA:
            return [{"field": "criteria", "type": "too_many"}]
        for item in criteria:
            try:
                CriterionResult.model_validate(item)
            except ValidationError as exc:
                errors.extend(_issue(error, ("criteria", "*")) for error in exc.errors())
    unique: list[dict[str, str]] = []
    for issue in errors:
        if issue not in unique:
            unique.append(issue)
    return unique[:_MAX_ISSUES]


class _Recorder:
    """Sits between the request budget and the transport: notes the facts of every answer and prints progress.

    It sends nothing of its own and changes no answer. The parsed answers are kept in memory only, to name the schema
    fields an answer fails; the report carries the derived facts, never the answers. Refused requests never get here,
    so ``facts[i]`` belongs to ledger row ``i + 1``.
    """

    def __init__(self, inner: Any, *, stderr: TextIO, limit: int = MAX_REQUESTS) -> None:
        self._inner = inner
        self._stderr = stderr
        self._limit = limit
        self.facts: list[dict[str, Any]] = []
        self.parsed: list[Any] = []

    def post_json(self, path: str, body: dict[str, Any], *, timeout: float):
        return self._call(path, lambda: self._inner.post_json(path, body, timeout=timeout))

    def get_json(self, path: str, *, timeout: float):
        return self._call(path, lambda: self._inner.get_json(path, timeout=timeout))

    def _call(self, path: str, send: Callable[[], Any]):
        began = time.monotonic()
        parsed: Any = None
        try:
            response = send()
        except (ProviderTimeout, TimeoutError):
            facts, label = {"http": None, "outcome": "timeout"}, "timeout"
            raise
        except ProviderRateLimited:
            facts, label = {"http": None, "outcome": "rate_limited"}, "error"
            raise
        except Exception:
            facts, label = {"http": None, "outcome": "error"}, "error"
            raise
        else:
            facts, parsed = _response_facts(path, response)
            label = f"http {response.status}"
            return response
        finally:
            self.facts.append(facts)
            self.parsed.append(parsed)
            operation = "generate" if ":generateContent" in path else "embed" if ":embedContent" in path else "model_get"
            try:
                print(
                    f"[{len(self.facts)}/{self._limit}] {operation} -> {label} in {time.monotonic() - began:.1f} s",
                    file=self._stderr, flush=True,
                )
            except (OSError, ValueError):  # a closed stderr never stops the run
                pass


def _link_attempts(entry: dict[str, Any], result: Any, recorder: _Recorder, first: int) -> None:
    """Name the ledger row each provider attempt used and add the schema fields a rejected answer failed.

    Text extraction sends nothing; every provider attempt sends exactly one request, in order. If the counts do not
    agree the attempts are left unlinked and the entry says so.
    """

    attempts = [item for item in result.attempts if item.stage is not StageName.TEXT_EXTRACTION]
    rows = range(first, len(recorder.facts))
    if len(attempts) != len(rows):
        entry["attempts_linked"] = False
        return
    provider_entries = [item for item in entry["attempts"] if item["stage"] != StageName.TEXT_EXTRACTION.value]
    for item, attempt, row in zip(provider_entries, attempts, rows, strict=True):
        item["request_index"] = row + 1
        parsed = recorder.parsed[row]
        if recorder.facts[row].get("json") is not None and attempt.stage in (StageName.PROFILE_EXTRACTION, StageName.ASSESSMENT):
            issues = _schema_issues(attempt.stage, parsed)
            if issues:
                recorder.facts[row]["schema_issues"] = issues


def offline_gate() -> bool:
    """The transport and the budget stop at a received 429 whatever its body does (PM decision).

    Also checks the settings of the default client the live transport will really use.
    """

    from tests.ai.test_gemini_transport import FakeProvider, real_transport

    client = HttpxTransport._default_client(5.0)
    if client.follow_redirects is not False or client.trust_env is not False:
        return False
    for mode in ("limited", "limited_huge", "limited_stall", "limited_drip", "limited_gzip", "limited_deep"):
        server = FakeProvider()
        server.mode_limited = lambda conn, server=server: server._send(conn, b"429 Too Many Requests", b"{}")
        try:
            budget = RequestBudget(real_transport(server, max_response_bytes=100_000))
            path = f"/v1beta/models/{mode}:generateContent"
            budget.post_json(path, {}, timeout=5)  # the 429 must come back as a status, not an error
            try:
                budget.post_json(path, {}, timeout=5)
                return False  # a second request went out after a 429
            except BudgetExhausted:
                pass
        except Exception:  # noqa: BLE001 - any failure of the gate means the gate failed
            return False
        finally:
            server.close()
    return True


def _discover(budget: RequestBudget, model: str, method: str, timeout: float) -> dict[str, Any]:
    """One GET proving the model: a 200 answer that is a JSON object named exactly ``models/<id>``."""

    try:
        response = budget.get_json(f"/v1beta/models/{model}", timeout=timeout)
    except ProviderError:
        return {"model": model, "status": None, "verified": False, "supports_method": False}
    body = response.body
    named = isinstance(body, dict) and body.get("name") == f"models/{model}"
    methods = body.get("supportedGenerationMethods") if isinstance(body, dict) else None
    return {
        "model": model,
        "status": response.status,
        "verified": response.status == 200 and named,
        "supports_method": isinstance(methods, list) and method in methods,  # informational only
    }


def _attempt(item) -> dict[str, Any]:
    """One stage attempt as metadata: the stage, its number, its status and its anomaly code, with its duration.

    The summary under ``stages`` shows only the last attempt of each stage; this lists every attempt in the order
    they ran, so the reason each failed attempt failed is visible (a rejected answer, a timeout, a service error).
    The provider stages send one request per attempt, in the same order as the ``ledger`` rows after the two
    discoveries; text extraction sends none. Nothing here carries content.
    """

    entry: dict[str, Any] = {"stage": item.stage.value, "attempt": item.attempt, "status": item.status.value}
    if item.anomaly_code is not None:
        entry["anomaly_code"] = item.anomaly_code.value
    if item.started_at is not None and item.finished_at is not None:
        entry["seconds"] = round((item.finished_at - item.started_at).total_seconds(), 3)
    return entry


def _default_transport(key: SecretStr):
    return HttpxTransport(api_key=key)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--generation-model", required=True)
    parser.add_argument("--embedding-model", required=True)
    parser.add_argument("--authorization", required=True, help="URL of the recorded authorization comment on #99")
    parser.add_argument(
        "--call-timeout-seconds",
        choices=[str(value) for value in ALLOWED_CALL_TIMEOUTS],
        default=str(DEFAULT_CALL_TIMEOUT_SECONDS),
        help="per-call bound in seconds: 45 (default, the worker policy) or 90 (the PM-approved diagnostic run)",
    )
    return parser


def main(
    argv: list[str] | None = None,
    *,
    environ: Mapping[str, str],
    stdout: TextIO = sys.stdout,
    stderr: TextIO = sys.stderr,
    transport_factory: Callable[[SecretStr], Any] = _default_transport,
    gate: Callable[[], bool] = offline_gate,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    def refuse(message: str) -> int:
        print(f"refused: {message}", file=stderr)
        return 2

    try:
        args = _parser().parse_args(argv)
    except SystemExit:
        return 2
    if _AUTHORIZATION.fullmatch(args.authorization) is None:
        return refuse("the recorded authorization comment URL on #99 is required")
    for model in (args.generation_model, args.embedding_model):
        if _MODEL_ID.fullmatch(model) is None:
            return refuse("a model id must be a short token")
    key = environ.get(KEY_ENV, "")
    if not key or key != key.strip():
        return refuse(f"{KEY_ENV} must be set in the environment")
    if not gate():
        return refuse("the offline gate failed; no hosted request was made")

    call_timeout = int(args.call_timeout_seconds)  # one of ALLOWED_CALL_TIMEOUTS: argparse refused anything else
    secret = SecretStr(key)
    try:
        transport = transport_factory(secret)
    except ValueError:
        return refuse("the key is not header-safe")
    recorder = _Recorder(transport, stderr=stderr)
    budget = RequestBudget(recorder)
    provider = GeminiProvider(
        model_id=args.generation_model,
        embedding_model_id=args.embedding_model,
        transport=budget,
        timeout_seconds=float(call_timeout),
    )

    report: dict[str, Any] = {
        "schema": "live-smoke-1",
        "authorization": args.authorization,
        "offline_gate": "passed",
        "call_timeout_seconds": call_timeout,
        "models": {"generation": args.generation_model, "embedding": args.embedding_model},
        "discovery": [],
        "resumes": [],
    }
    exit_code = 0
    print(f"starting: up to {MAX_REQUESTS} requests, per-call bound {call_timeout} s", file=stderr, flush=True)
    for model, method in ((args.generation_model, "generateContent"), (args.embedding_model, "embedContent")):
        entry = _discover(budget, model, method, float(call_timeout))
        report["discovery"].append(entry)
        if not entry["verified"]:
            exit_code = 1
    if exit_code == 0:
        for language, text, application_id in _RESUMES:
            if budget.stopped_reason is not None:
                report["resumes"].append({"language": language, "skipped": budget.stopped_reason})
                exit_code = 1
                continue
            first = len(recorder.facts)
            result = run_assessment_pipeline(
                application_id=application_id,
                run_id=f"smoke-{language}",
                pdf_bytes=make_pdf([text]),
                required=REQUIRED,
                preferred=PREFERRED,
                provider=provider,
                embedder=provider.embed,
                embedding_model_version=args.embedding_model,
                real_data=False,
                sleep=sleep,
            )
            entry = {
                "language": language,
                "processing_status": result.processing_status,
                "stages": result.stages(),
                "attempts": [_attempt(item) for item in result.attempts],
                "versions": result.versions,
            }
            if result.anomaly_code is not None:
                entry["anomaly_code"] = result.anomaly_code.value
            _link_attempts(entry, result, recorder, first)
            report["resumes"].append(entry)
            if result.processing_status == "failed":
                exit_code = 1
    report["budget"] = budget.summary()
    report["ledger"] = [
        {**asdict(record), "response": recorder.facts[record.index - 1]} if record.index <= len(recorder.facts) else asdict(record)
        for record in budget.ledger()
    ]

    text = json.dumps(report, indent=2, sort_keys=True)
    if key in text:  # defensive: the output must never carry the key
        return refuse("the report would contain the key; nothing was printed")
    print(text, file=stdout)
    return exit_code


if __name__ == "__main__":  # pragma: no cover - the real entry point
    import os

    raise SystemExit(main(environ=os.environ))
