"""#99 / AI-DELIVERY-01 section 2: the bounded live smoke harness, tested offline only.

Nothing here reaches a hosted service or needs a real key: transports are scripted or point at a
fake server on 127.0.0.1, and the key is a synthetic string. The composed transport and budget
regression at the top is the one the PM required to pass before the first live call.
"""

import io
import json
import time

import pytest

from app.ai.gemini import TransportResponse
from app.ai.gemini_budget import BudgetExhausted, RequestBudget
from app.ai.runner import ProviderError
from tests.ai import live_smoke
from tests.ai.live_smoke import KEY_ENV, main, offline_gate
from tests.ai.test_gemini_budget import PROFILE, Inner, embedded, generated
from tests.ai.test_gemini_transport import model_path, real_transport, server  # noqa: F401

KEY = "synthetic-test-key-0123456789"
AUTHORIZATION = "https://github.com/bufubro-1/HireTrack/issues/99#issuecomment-1234567890"
CRITERIA = {
    "criteria": [
        {"criterion": "Python experience", "type": "required", "result": "met", "evidence_refs": ["skills[0]"]},
        {"criterion": "FastAPI knowledge", "type": "preferred", "result": "met", "evidence_refs": ["skills[0]"]},
    ]
}
def ok_model(model_id, methods=("generateContent", "embedContent")):
    return TransportResponse(200, {"name": f"models/{model_id}", "supportedGenerationMethods": list(methods)})


OK_GEN, OK_EMB = ok_model("gen-1"), ok_model("emb-1")
OK_MODEL = OK_GEN  # a default for tests that only need one valid discovery answer


# --- the composed transport and budget regression (PM decision on #165) ---------------------------


@pytest.mark.parametrize("mode", ["limited_huge", "limited_stall", "limited_drip"])
def test_a_429_with_a_broken_body_still_stops_the_run_after_one_request(server, mode):  # noqa: F811
    budget = RequestBudget(real_transport(server, max_response_bytes=100_000))
    began = time.monotonic()
    response = budget.post_json(model_path(mode), {}, timeout=5)
    assert response.status == 429 and time.monotonic() - began < 2
    assert budget.stopped_reason == "rate_limited" and budget.used == 1
    with pytest.raises(BudgetExhausted):
        budget.post_json(model_path("ok"), {}, timeout=5)
    with pytest.raises(BudgetExhausted):
        budget.get_json("/v1beta/models", timeout=5)
    assert len(server.requests) == 1  # nothing else reached the server
    assert budget.refused == 2 and [r.outcome for r in budget.ledger()] == ["status:429"]


def test_a_plain_429_behaves_the_same(server):  # noqa: F811
    server.mode_limited = lambda conn: server._send(conn, b"429 Too Many Requests", b'{"e": 1}')
    budget = RequestBudget(real_transport(server))
    assert budget.post_json(model_path("limited"), {}, timeout=5).status == 429
    with pytest.raises(BudgetExhausted):
        budget.post_json(model_path("ok"), {}, timeout=5)
    assert len(server.requests) == 1


def test_the_offline_gate_passes_on_this_code():
    assert offline_gate() is True


# --- refusing to start ----------------------------------------------------------------------------


def run(inner=None, *, argv=None, environ=None, gate=lambda: True, **options):
    out, err, created = io.StringIO(), io.StringIO(), []

    def factory(key):
        created.append(key)
        return inner if inner is not None else Inner(OK_GEN, OK_EMB)

    code = main(
        argv if argv is not None else ["--generation-model", "gen-1", "--embedding-model", "emb-1", "--authorization", AUTHORIZATION],
        environ={KEY_ENV: KEY} if environ is None else environ,
        stdout=out,
        stderr=err,
        transport_factory=factory,
        gate=gate,
        sleep=lambda seconds: None,
        **options,
    )
    return code, out.getvalue(), err.getvalue(), created


@pytest.mark.parametrize(
    "argv",
    [
        [],
        ["--generation-model", "gen-1", "--embedding-model", "emb-1"],  # no authorization
        ["--generation-model", "gen-1", "--embedding-model", "emb-1", "--authorization", "yes"],
        ["--generation-model", "gen-1", "--embedding-model", "emb-1", "--authorization",
         "https://example.test/issues/99#issuecomment-1234567890"],
        ["--generation-model", "gen-1", "--embedding-model", "emb-1", "--authorization",
         "https://github.com/bufubro-1/HireTrack/issues/98#issuecomment-1234567890"],
        ["--generation-model", "bad model", "--embedding-model", "emb-1", "--authorization", AUTHORIZATION],
        ["--generation-model", "gen-1", "--embedding-model", "../x", "--authorization", AUTHORIZATION],
        ["--generation-model", "gen-1", "--embedding-model", "emb-1", "--authorization", AUTHORIZATION, "--key", KEY],
    ],
)
def test_it_refuses_without_the_recorded_authorization_and_valid_models(argv):
    code, out, err, created = run(argv=argv)
    assert code == 2 and out == "" and created == []  # no transport was even built
    assert KEY not in err


@pytest.mark.parametrize("environ", [{}, {KEY_ENV: ""}, {KEY_ENV: " " + KEY}, {KEY_ENV: KEY + "\n"}])
def test_it_refuses_without_a_clean_key_in_the_environment(environ):
    code, out, err, created = run(environ=environ)
    assert code == 2 and out == "" and created == [] and "refused" in err


def test_it_refuses_when_the_offline_gate_fails_and_makes_no_request():
    inner = Inner(OK_GEN)
    code, out, err, created = run(inner, gate=lambda: False)
    assert code == 2 and out == "" and created == [] and inner.calls == []
    assert "offline gate" in err


def test_a_key_the_transport_rejects_is_refused_without_echoing_it():
    def factory(key):
        raise ValueError(f"bad key {key.get_secret_value()}")

    out, err = io.StringIO(), io.StringIO()
    code = main(
        ["--generation-model", "gen-1", "--embedding-model", "emb-1", "--authorization", AUTHORIZATION],
        environ={KEY_ENV: KEY}, stdout=out, stderr=err, transport_factory=factory, gate=lambda: True,
    )
    assert code == 2 and out.getvalue() == "" and KEY not in err.getvalue()


# --- a full run over a scripted transport ----------------------------------------------------------


def happy_inner():
    return Inner(
        OK_GEN, OK_EMB,
        generated(PROFILE), generated(CRITERIA), embedded([0.1, 0.2]),
        generated(PROFILE), generated(CRITERIA), embedded([0.3, 0.4]),
    )


def test_a_clean_run_uses_eight_requests_and_prints_metadata_only():
    inner = happy_inner()
    code, out, err, created = run(inner)
    assert code == 0 and KEY not in err  # stderr now carries the progress lines (see the tests below)
    report = json.loads(out)
    assert report["schema"] == "live-smoke-1" and report["authorization"] == AUTHORIZATION
    assert report["offline_gate"] == "passed"
    assert report["models"] == {"generation": "gen-1", "embedding": "emb-1"}
    assert [d["status"] for d in report["discovery"]] == [200, 200]
    assert report["discovery"] == [
        {"model": "gen-1", "status": 200, "verified": True, "supports_method": True},
        {"model": "emb-1", "status": 200, "verified": True, "supports_method": True},
    ]
    assert [r["language"] for r in report["resumes"]] == ["tr", "en"]
    assert all(r["processing_status"] == "completed" for r in report["resumes"])
    assert report["budget"]["used"] == 8 and report["budget"]["limit"] == 12
    assert report["budget"]["stopped_reason"] is None and report["budget"]["refused"] == 0
    assert [r["operation"] for r in report["ledger"]] == [
        "model_get", "model_get", "generate", "generate", "embed", "generate", "generate", "embed",
    ]
    assert len(inner.calls) == 8 and created and created[0].get_secret_value() == KEY
    assert [call[1] for call in inner.calls[:2]] == ["/v1beta/models/gen-1", "/v1beta/models/emb-1"]


def test_the_report_holds_no_key_prompt_resume_answer_rating_or_profile():
    code, out, err, _ = run(happy_inner())
    assert code == 0
    for forbidden in (KEY, "Synthetic Candidate", "Sentetik Aday", '"python"', "Python experience",
                      "FastAPI knowledge", "fit_rating", "qualification_gaps", "systemInstruction",
                      "x-goog-api-key", "0.1, 0.2", "evidence_refs"):
        assert forbidden not in out, forbidden
    assert KEY not in err
    report = json.loads(out)
    assert set(report) == {
        "schema", "authorization", "offline_gate", "call_timeout_seconds", "models", "discovery", "resumes", "budget", "ledger",
    }
    for entry in report["resumes"]:
        assert set(entry) <= {"language", "processing_status", "stages", "attempts", "versions", "anomaly_code", "skipped"}


def test_the_resumes_are_sent_as_synthetic_with_real_data_off():
    inner = happy_inner()
    run(inner)
    sent = json.dumps([call[2] for call in inner.calls if call[2]])
    assert "Sentetik Aday Beta" in sent and "Synthetic Candidate Alpha" in sent  # the two synthetic resumes
    assert "real_data" not in sent


def test_every_call_carries_the_forty_five_second_policy_bound():
    inner = happy_inner()
    run(inner)
    assert {call[3] for call in inner.calls} == {45.0}


def test_a_report_that_would_contain_the_key_is_not_printed():
    """Defensive: a model id equal to the key would put it in the report, so nothing is printed."""

    code, out, err, _ = run(
        argv=["--generation-model", KEY, "--embedding-model", "emb-1", "--authorization", AUTHORIZATION]
    )
    assert code == 2 and out == "" and KEY not in err


def test_a_429_on_the_first_resume_stops_the_run_and_skips_the_second():
    inner = Inner(OK_GEN, OK_EMB, TransportResponse(429, {"error": "quota"}))
    code, out, _, _ = run(inner)
    report = json.loads(out)
    assert code == 1
    assert report["budget"]["stopped_reason"] == "rate_limited" and report["budget"]["used"] == 3
    assert report["resumes"][0]["processing_status"] == "failed"
    assert report["resumes"][1] == {"language": "en", "skipped": "rate_limited"}
    assert len(inner.calls) == 3  # two discoveries and one generation; the stage retries were refused


def test_a_429_during_discovery_stops_before_any_processing():
    inner = Inner(OK_GEN, TransportResponse(429, {"error": "quota"}))
    code, out, _, _ = run(inner)
    report = json.loads(out)
    assert code == 1 and report["resumes"] == []
    assert [d["status"] for d in report["discovery"]] == [200, 429]
    assert report["budget"]["used"] == 2 and report["budget"]["stopped_reason"] == "rate_limited"


def test_an_unknown_model_stops_before_any_processing():
    inner = Inner(TransportResponse(404, {"error": "no such model"}))
    code, out, _, _ = run(inner)
    report = json.loads(out)
    assert code == 1 and report["resumes"] == []
    assert [d["status"] for d in report["discovery"]] == [404, 404]
    assert report["budget"]["used"] == 2


def test_no_scripted_failure_can_send_more_than_twelve_requests():
    inner = Inner(OK_GEN, OK_EMB, TransportResponse(500, {"error": "boom"}))  # discovery ok, then failures
    code, out, _, _ = run(inner)
    report = json.loads(out)
    assert code == 1
    assert len(inner.calls) <= 12 and report["budget"]["used"] == len(inner.calls)
    assert report["resumes"][0]["processing_status"] == "failed"


# --- the gate itself and the entry point --------------------------------------------------------------


def test_the_gate_fails_when_the_budget_does_not_stop_on_a_429(monkeypatch):
    class Lenient(RequestBudget):
        def _stop_once(self, reason):  # a budget that never stops the run
            return None

    monkeypatch.setattr(live_smoke, "RequestBudget", Lenient)
    assert offline_gate() is False


def test_the_gate_checks_a_plain_a_huge_a_stalled_a_slow_a_coded_and_a_deeply_nested_429(monkeypatch):
    from tests.ai import test_gemini_transport as transport_tests

    started = []
    original = transport_tests.FakeProvider

    class Counting(original):
        def __init__(self):
            super().__init__()
            started.append(self)

    monkeypatch.setattr(transport_tests, "FakeProvider", Counting)
    assert offline_gate() is True
    assert len(started) == 6 and all(len(s.requests) == 1 for s in started)  # plain, huge, stalled, slow, coded and deep


def test_the_default_transport_is_the_httpx_transport_for_the_google_host():
    from pydantic import SecretStr

    from app.ai.gemini_transport import HttpxTransport

    transport = live_smoke._default_transport(SecretStr(KEY))
    assert isinstance(transport, HttpxTransport)
    assert KEY not in repr(transport)


def test_the_entry_point_refuses_without_arguments_and_without_a_key(tmp_path):
    import pathlib
    import subprocess
    import sys

    backend = pathlib.Path(__file__).resolve().parents[2]
    done = subprocess.run(
        [sys.executable, "-m", "tests.ai.live_smoke"], cwd=backend, capture_output=True, text=True,
        env={"PATH": "", "HOME": str(tmp_path)}, timeout=30,
    )
    assert done.returncode == 2 and done.stdout == ""


# --- the production client settings and the gate's reach ------------------------------------------------------


@pytest.mark.parametrize("setting", ["follow_redirects", "trust_env"])
def test_the_gate_fails_when_the_default_client_follows_redirects_or_trusts_the_environment(monkeypatch, setting):
    import httpx

    from app.ai.gemini_transport import HttpxTransport

    def risky(timeout):
        # Exactly one risky setting at a time, the other one safe, so each check is exercised on its own.
        safe = {"follow_redirects": False, "trust_env": False}
        return httpx.AsyncClient(timeout=httpx.Timeout(timeout), **{**safe, setting: True})

    monkeypatch.setattr(HttpxTransport, "_default_client", staticmethod(risky))
    assert offline_gate() is False


def test_the_gate_checks_the_real_default_client_settings():
    from app.ai.gemini_transport import HttpxTransport

    client = HttpxTransport._default_client(5.0)
    assert client.follow_redirects is False and client.trust_env is False


@pytest.mark.parametrize("mode", ["limited_gzip", "limited_deep"])
def test_a_429_that_claims_a_coding_or_nests_deeply_still_stops_the_run_after_one_request(server, mode):  # noqa: F811
    budget = RequestBudget(real_transport(server, max_response_bytes=100_000))
    assert budget.post_json(model_path(mode), {}, timeout=5).status == 429
    assert budget.stopped_reason == "rate_limited" and budget.used == 1
    with pytest.raises(BudgetExhausted):
        budget.post_json(model_path("ok"), {}, timeout=5)
    assert len(server.requests) == 1


# --- discovery must prove the model, not just answer 200 -------------------------------------------------------


@pytest.mark.parametrize(
    "answer",
    [
        TransportResponse(200, None),  # a 200 that is not JSON
        TransportResponse(200, []),
        TransportResponse(200, "text"),
        TransportResponse(200, {}),
        TransportResponse(200, {"name": 5}),
        TransportResponse(200, {"name": "models/another-model"}),
        TransportResponse(200, {"name": "gen-1"}),  # not the models/ resource name
    ],
    ids=repr,
)
def test_a_discovery_answer_that_is_not_the_named_model_stops_before_any_processing(answer):
    inner = Inner(answer, OK_EMB)
    code, out, _, _ = run(inner)
    report = json.loads(out)
    assert code == 1 and report["resumes"] == []
    assert report["discovery"][0]["verified"] is False and report["discovery"][1]["verified"] is True
    assert report["budget"]["used"] == 2  # both discoveries, nothing else


def test_the_second_model_is_verified_as_well():
    inner = Inner(OK_GEN, TransportResponse(200, {"name": "models/not-the-embedding-model"}))
    code, out, _, _ = run(inner)
    report = json.loads(out)
    assert code == 1 and report["resumes"] == [] and report["discovery"][1]["verified"] is False


@pytest.mark.parametrize(
    ("methods", "expected"),
    [(("generateContent",), True), (("embedContent",), False), ((), False), (None, False)],
    ids=["supported", "wrong method", "none", "field absent"],
)
def test_the_supported_method_is_reported_for_the_generation_model_but_does_not_decide_the_run(methods, expected):
    body = {"name": "models/gen-1"}
    if methods is not None:
        body["supportedGenerationMethods"] = list(methods)
    inner = Inner(TransportResponse(200, body), OK_EMB, generated(PROFILE), generated(CRITERIA), embedded([0.1]),
                  generated(PROFILE), generated(CRITERIA), embedded([0.2]))
    code, out, _, _ = run(inner)
    report = json.loads(out)
    assert report["discovery"][0]["supports_method"] is expected and report["discovery"][0]["verified"] is True
    assert code == 0  # informational: a missing field on the live answer must not waste the run


def test_any_failure_inside_the_gate_means_the_gate_failed(monkeypatch):
    def broken(self, path, body, *, timeout):
        raise RuntimeError("synthetic gate failure")

    monkeypatch.setattr(RequestBudget, "post_json", broken)
    assert offline_gate() is False


def test_a_non_200_answer_is_not_a_verified_model_even_with_the_right_name():
    inner = Inner(TransportResponse(404, {"name": "models/gen-1"}), OK_EMB)
    code, out, _, _ = run(inner)
    report = json.loads(out)
    assert code == 1 and report["resumes"] == []
    assert report["discovery"][0] == {"model": "gen-1", "status": 404, "verified": False, "supports_method": False}


@pytest.mark.parametrize(
    ("methods", "expected"),
    [(("embedContent",), True), (("generateContent",), False), ((), False)],
    ids=["embedding method", "generation method only", "none"],
)
def test_the_embedding_model_is_checked_for_the_embedding_method(methods, expected):
    inner = Inner(OK_GEN, ok_model("emb-1", methods), generated(PROFILE), generated(CRITERIA), embedded([0.1]),
                  generated(PROFILE), generated(CRITERIA), embedded([0.2]))
    code, out, _, _ = run(inner)
    report = json.loads(out)
    assert report["discovery"][1]["supports_method"] is expected and report["discovery"][1]["verified"] is True
    assert code == 0


def test_a_discovery_call_that_fails_is_not_a_verified_model():
    inner = Inner(ProviderError("synthetic"), OK_EMB)
    code, out, _, _ = run(inner)
    report = json.loads(out)
    assert code == 1 and report["resumes"] == []
    assert report["discovery"][0] == {"model": "gen-1", "status": None, "verified": False, "supports_method": False}


# --- every attempt, with its anomaly code (after the first live run showed only the last attempt per stage) ------------


def attempts_of(entry):
    """The attempts of a resume without the timings (which differ from run to run) and the ledger link."""

    return [{key: value for key, value in item.items() if key not in {"seconds", "request_index"}} for item in entry["attempts"]]


CLEAN = [
    {"stage": "text_extraction", "attempt": 1, "status": "completed"},
    {"stage": "profile_extraction", "attempt": 1, "status": "completed"},
    {"stage": "assessment", "attempt": 1, "status": "completed"},
    {"stage": "embedding", "attempt": 1, "status": "completed"},
]


def test_a_clean_run_reports_every_attempt_in_order():
    code, out, _, _ = run(happy_inner())
    report = json.loads(out)
    assert code == 0
    assert [attempts_of(entry) for entry in report["resumes"]] == [CLEAN, CLEAN]


def failing_inner():
    """Turkish: a 200 whose answer does not match the profile schema, then two 503s. English: a 429 at once."""

    return Inner(
        OK_GEN, OK_EMB,
        generated({"wrong": "profile"}),  # a well-formed answer that is not a profile: SCHEMA_MISMATCH
        TransportResponse(503, {"error": "busy"}),
        TransportResponse(503, {"error": "busy"}),
        TransportResponse(429, {"error": "quota"}),
    )


def test_each_attempt_of_a_failed_stage_is_reported_with_its_own_anomaly_code():
    code, out, _, _ = run(failing_inner())
    report = json.loads(out)
    assert code == 1
    turkish, english = report["resumes"]
    assert attempts_of(turkish) == [
        {"stage": "text_extraction", "attempt": 1, "status": "completed"},
        {"stage": "profile_extraction", "attempt": 1, "status": "failed", "anomaly_code": "SCHEMA_MISMATCH"},
        {"stage": "profile_extraction", "attempt": 2, "status": "failed", "anomaly_code": "PROVIDER_ERROR"},
        {"stage": "profile_extraction", "attempt": 3, "status": "failed", "anomaly_code": "PROVIDER_ERROR"},
    ]
    assert turkish["stages"][-1]["attempt"] == 3  # the summary still shows only the last attempt per stage
    # After the 429 the budget refuses every further request, so the two retries fail without sending anything.
    assert attempts_of(english) == [
        {"stage": "text_extraction", "attempt": 1, "status": "completed"},
        {"stage": "profile_extraction", "attempt": 1, "status": "failed", "anomaly_code": "PROVIDER_ERROR"},
        {"stage": "profile_extraction", "attempt": 2, "status": "failed", "anomaly_code": "PROVIDER_ERROR"},
        {"stage": "profile_extraction", "attempt": 3, "status": "failed", "anomaly_code": "PROVIDER_ERROR"},
    ]
    assert report["budget"]["used"] == 6 and report["budget"]["stopped_reason"] == "rate_limited"


def test_the_provider_attempts_line_up_with_the_ledger_rows_of_their_resume():
    code, out, _, _ = run(failing_inner())
    report = json.loads(out)
    turkish = report["resumes"][0]
    provider_attempts = [item for item in turkish["attempts"] if item["stage"] != "text_extraction"]
    ledger = report["ledger"]
    assert [row["operation"] for row in ledger[:2]] == ["model_get", "model_get"]
    resume_rows = ledger[2:2 + len(provider_attempts)]  # the rows after the two discoveries, in order
    assert [row["outcome"] for row in resume_rows] == ["status:200", "status:503", "status:503"]
    assert [(item["attempt"], item.get("anomaly_code")) for item in provider_attempts] == [
        (1, "SCHEMA_MISMATCH"), (2, "PROVIDER_ERROR"), (3, "PROVIDER_ERROR"),
    ]  # the 200 that was not accepted is attempt 1: its code says why the answer was unusable


def test_an_attempt_holds_only_metadata():
    code, out, _, _ = run(failing_inner())
    report = json.loads(out)
    for entry in report["resumes"]:
        for item in entry.get("attempts", []):
            assert set(item) <= {"stage", "attempt", "status", "anomaly_code", "seconds", "request_index"}
            assert type(item["attempt"]) is int and item["attempt"] >= 1
            assert item["status"] in {"completed", "uncertain", "failed"}
            assert isinstance(item["seconds"], float) and item["seconds"] >= 0  # every attempt was timed
    for forbidden in (KEY, "Synthetic Candidate", "Sentetik Aday", "wrong", "busy", "quota"):
        assert forbidden not in out, forbidden


def test_a_skipped_resume_has_no_attempts():
    inner = Inner(OK_GEN, OK_EMB, TransportResponse(429, {"error": "quota"}))
    code, out, _, _ = run(inner)
    report = json.loads(out)
    assert report["resumes"][1] == {"language": "en", "skipped": "rate_limited"}  # nothing ran, so no attempts
    assert [item.get("anomaly_code") for item in report["resumes"][0]["attempts"]] == [
        None, "PROVIDER_ERROR", "PROVIDER_ERROR", "PROVIDER_ERROR",
    ]


def test_a_200_without_the_expected_structure_and_a_wrong_profile_are_told_apart():
    """The reason a 200 was not accepted: no `candidates` is a provider error, a well-formed wrong answer is a schema mismatch."""

    inner = Inner(OK_GEN, OK_EMB, TransportResponse(200, {"unexpected": "x"}), generated({"wrong": "profile"}))
    code, out, _, _ = run(inner)
    report = json.loads(out)
    provider_attempts = [item for item in report["resumes"][0]["attempts"] if item["stage"] == "profile_extraction"]
    assert [(item["attempt"], item["anomaly_code"]) for item in provider_attempts] == [
        (1, "PROVIDER_ERROR"), (2, "SCHEMA_MISMATCH"),
    ]
    assert [row["outcome"] for row in report["ledger"][2:4]] == ["status:200", "status:200"]  # both were 200s


# --- the per-call bound: 45 s by default, 90 s only where the PM approved a diagnostic run -------------------------------

BASE = ["--generation-model", "gen-1", "--embedding-model", "emb-1", "--authorization", AUTHORIZATION]


def test_the_default_bound_is_forty_five_seconds_and_is_reported():
    inner = happy_inner()
    code, out, _, _ = run(inner)
    assert code == 0 and json.loads(out)["call_timeout_seconds"] == 45
    assert {call[3] for call in inner.calls} == {45.0}


def test_ninety_seconds_applies_to_every_call_and_is_reported():
    inner = happy_inner()
    code, out, _, _ = run(inner, argv=BASE + ["--call-timeout-seconds", "90"])
    report = json.loads(out)
    assert code == 0 and report["call_timeout_seconds"] == 90
    assert len(inner.calls) == 8
    assert {call[3] for call in inner.calls} == {90.0}  # the two discoveries and the six pipeline requests


def test_forty_five_can_be_given_explicitly():
    inner = happy_inner()
    code, out, _, _ = run(inner, argv=BASE + ["--call-timeout-seconds", "45"])
    assert code == 0 and {call[3] for call in inner.calls} == {45.0}


@pytest.mark.parametrize(
    "value", ["0", "-90", "1", "44", "46", "89", "91", "120", "121", "9000", "90.0", "90.5", "abc", "", "1e2", " 90"],
    ids=repr,
)
def test_any_other_bound_is_refused_before_anything_is_built_or_sent(value):
    inner = Inner(OK_GEN, OK_EMB)
    code, out, err, created = run(inner, argv=BASE + ["--call-timeout-seconds", value])
    assert code == 2 and out == "" and created == [] and inner.calls == []
    assert KEY not in err


def test_the_bound_needs_a_value():
    code, out, err, created = run(argv=BASE + ["--call-timeout-seconds"])
    assert code == 2 and out == "" and created == []


def test_a_longer_bound_does_not_change_the_budget_or_the_stop_on_a_429():
    inner = Inner(OK_GEN, OK_EMB, TransportResponse(429, {"error": "quota"}))
    code, out, _, _ = run(inner, argv=BASE + ["--call-timeout-seconds", "90"])
    report = json.loads(out)
    assert code == 1 and report["budget"]["stopped_reason"] == "rate_limited" and report["budget"]["limit"] == 12
    assert report["resumes"][1] == {"language": "en", "skipped": "rate_limited"}


def test_the_bound_stays_within_the_transports_ceiling_and_the_allowed_values_are_exactly_two():
    from app.ai.gemini_transport import MAX_TIMEOUT_SECONDS

    assert live_smoke.ALLOWED_CALL_TIMEOUTS == (45, 90)
    assert max(live_smoke.ALLOWED_CALL_TIMEOUTS) <= MAX_TIMEOUT_SECONDS


# --- what each answer looked like (sanitized facts) and live progress ---------------------------------------------------
#
# After the first live run, a `200` that was not accepted could not be explained: the adapter rejects an answer for
# seven reasons that collapse into two anomaly codes. Each ledger row now carries a `response` with metadata only,
# and each provider attempt names the ledger row it used.

PRIVATE_ANSWER = "synthetic-private-answer-text"


def body_of(text, *, finish="STOP", usage=None, block=None, candidates=1):
    body = {}
    if candidates:
        body["candidates"] = [{"content": {"parts": [{"text": text}]}, "finishReason": finish}] * candidates
    if usage is not None:
        body["usageMetadata"] = usage
    if block is not None:
        body["promptFeedback"] = {"blockReason": block}
    return TransportResponse(200, body)


USAGE = {"promptTokenCount": 120, "candidatesTokenCount": 80, "thoughtsTokenCount": 900, "totalTokenCount": 1100}


def one_failed_generate(answer):
    """The Turkish profile stage gets this answer for every attempt; the English resume is skipped after a 429."""

    return Inner(OK_GEN, OK_EMB, answer, answer, answer, TransportResponse(429, {}))


def response_rows(report):
    return [row["response"] for row in report["ledger"]]


def test_every_ledger_row_carries_a_response_and_every_provider_attempt_names_its_row():
    inner = Inner(
        OK_GEN, OK_EMB,
        body_of(json.dumps(PROFILE), usage=USAGE), body_of(json.dumps(CRITERIA), usage=USAGE), embedded([0.1] * 768),
        body_of(json.dumps(PROFILE), usage=USAGE), body_of(json.dumps(CRITERIA), usage=USAGE), embedded([0.1] * 768),
    )
    code, out, err, _ = run(inner)
    report = json.loads(out)
    assert code == 0
    rows = report["ledger"]
    assert all("response" in row for row in rows) and len(rows) == 8
    assert rows[0]["response"] == {"http": 200} and rows[1]["response"] == {"http": 200}
    assert rows[2]["response"] == {
        "http": 200, "finish_reason": "STOP", "candidates": 1, "text_parts": 1,
        "text_chars": len(json.dumps(PROFILE)), "json": "object",
        "usage": {"prompt_tokens": 120, "output_tokens": 80, "thought_tokens": 900, "total_tokens": 1100},
    }
    assert rows[4]["response"] == {"http": 200, "vector_length": 768}
    for entry in report["resumes"]:  # attempts name their ledger rows, in order
        linked = [(a["stage"], a["request_index"]) for a in entry["attempts"] if a["stage"] != "text_extraction"]
        assert [stage for stage, _ in linked] == ["profile_extraction", "assessment", "embedding"]
        operations = [rows[index - 1]["operation"] for _, index in linked]
        assert operations == ["generate", "generate", "embed"]
    assert report["resumes"][0]["attempts"][1]["request_index"] == 3 and report["resumes"][1]["attempts"][1]["request_index"] == 6


def test_a_503_reports_the_error_status_from_a_fixed_list_and_never_the_message():
    busy = TransportResponse(503, {"error": {"code": 503, "status": "UNAVAILABLE", "message": PRIVATE_ANSWER}})
    code, out, err, _ = run(one_failed_generate(busy))
    report = json.loads(out)
    assert response_rows(report)[2] == {"http": 503, "error_status": "UNAVAILABLE"}
    assert PRIVATE_ANSWER not in out and PRIVATE_ANSWER not in err


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ({"error": {"status": "A_NEW_STATUS_NOBODY_LISTED"}}, {"http": 503, "error_status": "unlisted"}),
        ({"error": {"status": 7}}, {"http": 503}),
        ({"error": "text"}, {"http": 503}),
        (None, {"http": 503}),
        ([], {"http": 503}),
    ],
    ids=["unlisted status", "non-text status", "error is text", "no body", "list body"],
)
def test_an_error_answer_without_a_listed_status_reports_only_the_http_status(body, expected):
    code, out, _, _ = run(one_failed_generate(TransportResponse(503, body)))
    assert response_rows(json.loads(out))[2] == expected


def test_a_cut_off_answer_names_its_finish_reason():
    code, out, _, _ = run(one_failed_generate(body_of('{"skills": ["pyth', finish="MAX_TOKENS", usage=USAGE)))
    report = json.loads(out)
    row = response_rows(report)[2]
    assert row["finish_reason"] == "MAX_TOKENS" and row["json"] == "invalid" and row["usage"]["thought_tokens"] == 900
    assert report["resumes"][0]["attempts"][1]["anomaly_code"] == "SCHEMA_MISMATCH"
    assert "pyth" not in out


def test_a_finish_reason_outside_the_list_is_reported_as_unlisted():
    code, out, _, _ = run(one_failed_generate(body_of("{}", finish="A_NEW_REASON")))
    assert response_rows(json.loads(out))[2]["finish_reason"] == "unlisted"


def test_a_blocked_prompt_reports_the_block_reason_and_no_candidate():
    code, out, _, _ = run(one_failed_generate(body_of("", candidates=0, block="SAFETY")))
    row = response_rows(json.loads(out))[2]
    assert row["block_reason"] == "SAFETY" and row["candidates"] == 0 and "finish_reason" not in row


def test_an_answer_without_candidates_is_told_apart_from_one_without_json():
    code, out, _, _ = run(one_failed_generate(TransportResponse(200, {"unexpected": "x"})))
    row = response_rows(json.loads(out))[2]
    assert row == {"http": 200, "candidates": 0}


def test_an_answer_that_is_not_json_reports_its_size_only():
    code, out, _, _ = run(one_failed_generate(body_of(f"not json {PRIVATE_ANSWER}")))
    row = response_rows(json.loads(out))[2]
    assert row["json"] == "invalid" and row["text_chars"] == len(f"not json {PRIVATE_ANSWER}") and row["text_parts"] == 1
    assert PRIVATE_ANSWER not in out


def test_a_profile_that_does_not_fit_the_schema_lists_the_failing_fields_of_our_own_schema():
    wrong = {"skills": ["python"], "experience": [{"title": "x"}], "education": [], "total_experience_years": "many",
             PRIVATE_ANSWER: 1}
    code, out, _, _ = run(one_failed_generate(body_of(json.dumps(wrong))))
    report = json.loads(out)
    row = response_rows(report)[2]
    assert row["json"] == "object"
    issues = {(i["field"], i["type"]) for i in row["schema_issues"]}
    assert ("total_experience_years", "float_parsing") in issues
    assert ("experience.*.skills_used", "missing") in issues  # start_year may be left out
    assert ("?", "extra_forbidden") in issues  # an unexpected key is reported without its name
    assert PRIVATE_ANSWER not in out
    assert report["resumes"][0]["attempts"][1]["anomaly_code"] == "SCHEMA_MISMATCH"


def test_a_criteria_answer_that_does_not_fit_lists_its_failing_fields():
    inner = Inner(
        OK_GEN, OK_EMB,
        generated(PROFILE), generated({"criteria": [{"criterion": "Python experience"}]}),
        generated({"criteria": [{"criterion": "Python experience"}]}), generated({"criteria": [{"criterion": "x"}]}),
        TransportResponse(429, {}),
    )
    code, out, _, _ = run(inner)
    report = json.loads(out)
    row = response_rows(report)[3]
    issues = {(i["field"], i["type"]) for i in row["schema_issues"]}
    assert ("criteria.*.type", "missing") in issues and ("criteria.*.result", "missing") in issues
    assert PROFILE["skills"][0] not in json.dumps(row)


def test_a_criteria_answer_without_a_list_is_reported_as_such():
    inner = Inner(OK_GEN, OK_EMB, generated(PROFILE), generated({"criteria": "none"}), generated({"criteria": "none"}),
                  generated({"criteria": "none"}), TransportResponse(429, {}))
    code, out, _, _ = run(inner)
    row = response_rows(json.loads(out))[3]
    assert row["schema_issues"] == [{"field": "criteria", "type": "not_a_list"}]


def test_a_valid_answer_reports_no_schema_issues():
    code, out, _, _ = run(happy_inner())
    assert all("schema_issues" not in row["response"] for row in json.loads(out)["ledger"])


@pytest.mark.parametrize(
    ("usage", "expected"),
    [
        ({"promptTokenCount": 5}, {"prompt_tokens": 5}),
        ({"thoughtsTokenCount": 0, "totalTokenCount": 9}, {"thought_tokens": 0, "total_tokens": 9}),
        ({"promptTokenCount": True, "candidatesTokenCount": "7", "thoughtsTokenCount": -1, "totalTokenCount": 1.5}, None),
        ({"promptTokenCount": 10 ** 12}, None),
        ({"somethingElse": 3}, None),
        ("text", None),
    ],
    ids=["prompt only", "zero and total", "bool, text, negative, float", "absurdly large", "other keys", "not an object"],
)
def test_only_plain_token_counts_are_reported(usage, expected):
    code, out, _, _ = run(one_failed_generate(body_of(json.dumps(PROFILE), usage=usage)))
    row = response_rows(json.loads(out))[2]
    assert row.get("usage") == expected


def test_a_timeout_and_a_transport_error_report_their_outcome_without_a_body():
    from app.ai.runner import ProviderTimeout

    inner = Inner(OK_GEN, OK_EMB, ProviderTimeout(), ProviderError("synthetic secret detail"), ProviderTimeout(), TransportResponse(429, {}))
    code, out, _, _ = run(inner)
    report = json.loads(out)
    rows = response_rows(report)
    assert rows[2] == {"http": None, "outcome": "timeout"} and rows[3] == {"http": None, "outcome": "error"}
    assert "synthetic secret detail" not in out


def test_the_response_facts_hold_only_metadata_whatever_the_provider_sends():
    nasty = body_of(json.dumps({"skills": [PRIVATE_ANSWER], "x": PRIVATE_ANSWER}), usage={**USAGE, "note": PRIVATE_ANSWER})
    code, out, err, _ = run(one_failed_generate(nasty))
    assert PRIVATE_ANSWER not in out and PRIVATE_ANSWER not in err and KEY not in out + err
    allowed = {"http", "outcome", "error_status", "finish_reason", "block_reason", "candidates", "text_parts", "text_chars",
               "json", "usage", "schema_issues", "vector_length"}
    for row in json.loads(out)["ledger"]:
        assert set(row["response"]) <= allowed


def test_the_recorder_does_not_change_what_is_sent_or_counted():
    inner = happy_inner()
    code, out, _, _ = run(inner)
    report = json.loads(out)
    assert len(inner.calls) == 8 and report["budget"]["used"] == 8 and report["budget"]["limit"] == 12
    assert [row["operation"] for row in report["ledger"]] == [
        "model_get", "model_get", "generate", "generate", "embed", "generate", "generate", "embed",
    ]


# --- progress on stderr --------------------------------------------------------------------------------------------------


def test_each_request_is_announced_on_stderr_with_metadata_only():
    code, out, err, _ = run(happy_inner(), argv=BASE + ["--call-timeout-seconds", "90"])
    lines = err.strip().splitlines()
    assert lines[0] == "starting: up to 12 requests, per-call bound 90 s"
    assert len(lines) == 1 + 8
    import re as regex

    for number, line in enumerate(lines[1:], start=1):
        assert regex.fullmatch(rf"\[{number}/12\] (model_get|generate|embed) -> (http \d{{3}}|timeout|error) in \d+\.\d s", line), line
    assert KEY not in err and PRIVATE_ANSWER not in err


def test_the_progress_follows_a_failed_run_and_never_shows_the_answer():
    busy = TransportResponse(503, {"error": {"status": "UNAVAILABLE", "message": PRIVATE_ANSWER}})
    code, out, err, _ = run(one_failed_generate(busy))
    lines = err.strip().splitlines()
    assert any("http 503" in line for line in lines) and any("http 429" in line for line in lines)
    assert PRIVATE_ANSWER not in err


def test_a_refused_start_prints_no_progress():
    code, out, err, _ = run(argv=BASE + ["--call-timeout-seconds", "46"])
    assert code == 2 and "starting" not in err and "[1/12]" not in err


def test_attempts_are_left_unlinked_and_say_so_when_the_requests_do_not_match(monkeypatch):
    """If the provider attempts and the recorded requests ever disagree, nothing is guessed."""

    from datetime import UTC, datetime
    from types import SimpleNamespace

    from app.ai.anomalies import AnomalyCode, StageName, StageStatus
    from app.ai.processing import ProcessingAttempt

    now = datetime.now(UTC)

    def attempt(stage):
        item = ProcessingAttempt.new("a" * 24, "r", stage).start(now)
        return item.finish(StageStatus.FAILED, now, AnomalyCode.PROVIDER_ERROR)

    def fake_pipeline(**kwargs):  # sends no request, yet claims two provider attempts
        return SimpleNamespace(
            processing_status="failed", anomaly_code=AnomalyCode.PROVIDER_ERROR, versions={}, stages=lambda: [],
            attempts=[attempt(StageName.PROFILE_EXTRACTION), attempt(StageName.PROFILE_EXTRACTION)],
        )

    monkeypatch.setattr(live_smoke, "run_assessment_pipeline", fake_pipeline)
    code, out, _, _ = run(Inner(OK_GEN, OK_EMB))
    report = json.loads(out)
    for entry in report["resumes"]:
        assert entry["attempts_linked"] is False
        assert all("request_index" not in item for item in entry["attempts"])
    assert all("schema_issues" not in row["response"] for row in report["ledger"])


# --- the helpers behind the facts ----------------------------------------------------------------------------------------


def test_an_issue_names_only_fields_of_our_own_schema_and_a_listed_error_type():
    issue = live_smoke._issue
    assert issue({"loc": ("experience", 0, "title"), "type": "missing"}, ()) == {"field": "experience.*.title", "type": "missing"}
    assert issue({"loc": ("secret-provider-key",), "type": "extra_forbidden"}, ()) == {"field": "?", "type": "extra_forbidden"}
    assert issue({"loc": (), "type": "value_error"}, ()) == {"field": "?", "type": "value_error"}
    assert issue({"loc": ("skills",), "type": "Weird Type!"}, ()) == {"field": "skills", "type": "unlisted"}
    assert issue({"loc": ("skills",), "type": 5}, ()) == {"field": "skills", "type": "unlisted"}
    assert issue({"loc": ("type",), "type": "missing"}, ("criteria", "*")) == {"field": "criteria.*.type", "type": "missing"}


def test_the_schema_vocabulary_is_our_models_fields_and_nothing_else():
    names = live_smoke._SCHEMA_NAMES
    assert {"skills", "experience", "education", "total_experience_years", "title", "start_year", "criterion",
            "evidence_refs", "result", "criteria"} <= names
    assert "wrong" not in names and PRIVATE_ANSWER not in names


def test_schema_issues_are_deduplicated_capped_and_bounded_in_size():
    from app.ai.anomalies import StageName
    from app.ai.gemini import MAX_CRITERIA

    many = {"criteria": [{"criterion": "x"}] * (MAX_CRITERIA + 1)}
    assert live_smoke._schema_issues(StageName.ASSESSMENT, many) == [{"field": "criteria", "type": "too_many"}]
    repeated = {"criteria": [{"criterion": "x"}] * 5}
    issues = live_smoke._schema_issues(StageName.ASSESSMENT, repeated)
    assert len(issues) == len({(i["field"], i["type"]) for i in issues})  # five identical items, each failure once
    many_fields = {"skills": ["a"], "experience": [{"title": "x"} for _ in range(20)], "education": [], "total_experience_years": "x"}
    assert len(live_smoke._schema_issues(StageName.PROFILE_EXTRACTION, many_fields)) <= live_smoke._MAX_ISSUES
    assert live_smoke._schema_issues(StageName.EMBEDDING, {"anything": 1}) == []


@pytest.mark.parametrize(
    ("value", "expected"),
    [(0, 0), (7, 7), (999_999_999, 999_999_999), (10 ** 9, None), (-1, None), (True, None), (1.5, None), ("7", None), (None, None)],
    ids=repr,
)
def test_a_count_is_a_plain_bounded_integer(value, expected):
    assert live_smoke._count(value) == expected


def test_a_listed_value_passes_and_anything_else_is_reported_as_unlisted_or_dropped():
    listed = live_smoke._listed
    allowed = frozenset({"X"})
    assert listed("X", allowed) == "X" and listed("Y", allowed) == "unlisted"
    assert listed("", allowed) is None and listed(5, allowed) is None and listed(None, allowed) is None


def test_a_block_reason_outside_the_list_is_unlisted():
    code, out, _, _ = run(one_failed_generate(body_of("", candidates=0, block=PRIVATE_ANSWER)))
    assert response_rows(json.loads(out))[2]["block_reason"] == "unlisted" and PRIVATE_ANSWER not in out


def test_the_candidate_count_is_the_number_of_candidates():
    code, out, _, _ = run(one_failed_generate(body_of("{}", candidates=2)))
    assert response_rows(json.loads(out))[2]["candidates"] == 2


@pytest.mark.parametrize(
    ("text", "kind"),
    [('{"a": 1}', "object"), ("[1]", "array"), ('"x"', "string"), ("5", "number"), ("true", "boolean"), ("null", "null"),
     ("NaN", "invalid"), ("{", "invalid"), ("", "invalid")],
    ids=repr,
)
def test_the_json_kind_of_an_answer(text, kind):
    facts, parsed = live_smoke._generate_facts(body_of(text).body)
    assert facts["json"] == kind


def test_the_number_of_reported_schema_issues_is_capped(monkeypatch):
    from itertools import count

    from app.ai.anomalies import StageName

    numbers = count()
    # More distinct failures than the cap, each with its own field name so none is removed as a duplicate.
    monkeypatch.setattr(live_smoke, "_issue", lambda error, prefix: {"field": f"f{next(numbers)}", "type": "missing"})
    many = live_smoke.ValidationError.from_exception_data(
        "CandidateProfile", [{"type": "missing", "loc": (f"field{n}",), "input": {}} for n in range(30)]
    )

    def always_fails(data):
        raise many

    monkeypatch.setattr(live_smoke.CandidateProfile, "model_validate", staticmethod(always_fails))
    assert len(live_smoke._schema_issues(StageName.PROFILE_EXTRACTION, {})) == live_smoke._MAX_ISSUES


def test_a_rate_limited_error_is_recorded_as_such_and_stops_the_run():
    from app.ai.gemini import ProviderRateLimited

    code, out, err, _ = run(Inner(OK_GEN, OK_EMB, ProviderRateLimited()))
    report = json.loads(out)
    assert response_rows(report)[2] == {"http": None, "outcome": "rate_limited"}
    assert report["budget"]["stopped_reason"] == "rate_limited"
