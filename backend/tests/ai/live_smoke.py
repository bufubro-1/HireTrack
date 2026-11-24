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
5. prints one JSON object with metadata only: request ledger, budget summary, stage statuses, every
   stage attempt with its anomaly code and duration, and versions. No prompts, resume text, answers,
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

from pydantic import SecretStr

from app.ai.gemini import GeminiProvider
from app.ai.gemini_budget import BudgetExhausted, RequestBudget
from app.ai.gemini_transport import HttpxTransport
from app.ai.pipeline import run_assessment_pipeline
from app.ai.runner import ProviderError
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
    budget = RequestBudget(transport)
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
            report["resumes"].append(entry)
            if result.processing_status == "failed":
                exit_code = 1
    report["budget"] = budget.summary()
    report["ledger"] = [asdict(record) for record in budget.ledger()]

    text = json.dumps(report, indent=2, sort_keys=True)
    if key in text:  # defensive: the output must never carry the key
        return refuse("the report would contain the key; nothing was printed")
    print(text, file=stdout)
    return exit_code


if __name__ == "__main__":  # pragma: no cover - the real entry point
    import os

    raise SystemExit(main(environ=os.environ))
