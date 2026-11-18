# Candidate own-status SES runtime — DEL-09-05 / #127

The API composes the existing bounded `SesCandidateCodeSender` at application
lifespan startup. This wires candidate email codes only; human-transition
notification dispatch and its retry/reconciliation rules remain #90.

## Startup and ownership

- Access remains disabled by default. Missing/invalid candidate policy, missing
  database initialization or absent/partial SES references leave candidate access
  unavailable (`503`) without an SES-client construction attempt.
- With complete explicit opt-in, startup builds the reviewed SES v1 client and
  validates its bounded-timeout/no-SDK-retry configuration before injecting it.
  Client/adapter-construction failure produces a fixed sanitized warning and
  leaves candidate access unavailable; staff operations retain their existing
  behavior. No code is sent by startup itself.
- An explicitly injected sender takes precedence. The application closes only
  the SES client it constructed, including on adapter-construction failure;
  it never takes ownership of an injected sender.
- Policy readiness is shared between startup and request handling. Runtime
  configuration is startup-scoped: correct configuration and restart rather than
  treating a modified settings object as a live reconfiguration mechanism.

## Reviewed operator inputs

Use [the environment example](../../backend/.env.example) as a list of names,
not a ready-to-enable deployment. Supply through the approved runtime channels:

| Setting | Required value / evidence |
|---|---|
| `CANDIDATE_ACCESS_ENABLED` | Explicit `true` only for the reviewed candidate-access runtime. Default remains `false`. |
| `CANDIDATE_ACCESS_HMAC_SECRET` | Separate secret of at least 32 bytes, distinct from JWT signing; use approved secret delivery and never log or commit the value. |
| Code lifetime / incorrect attempts | `600` seconds / `5`. |
| Own-read session lifetime | `900` fixed seconds; reading or requesting another code does not extend/revoke an existing valid session. |
| Request window / per-application and email limit | `900` seconds / `3`. |
| Issuance cooldown / source-IP limit | `60` seconds / `20` requests per window. |
| `SES_REGION`, `SES_SENDER_EMAIL` | Both required; approved deployment Region is Stockholm (`eu-north-1`). Verify the sender and synthetic recipients in the actual regional SES sandbox. |
| Database / runtime identity | Reviewed connection, allowed operations and actual index readiness. Use the AWS default credential chain/instance profile; do not place AWS keys in settings. |

The approved values are the existing SDD-D01/DEL-05 contract. This change does
not choose new lifetimes, retries, rate limits, identities or proxy settings.
SDK connect/read timeouts remain 3/5 seconds with `total_max_attempts=1`.
Those phase bounds are not a measured total-call deadline.

**Index integration with #158:** this standalone composition branch retains
first-use index creation until the separately reviewed #158 change is included.
The combined release requires controlled operator preparation before API
startup; request handling then verifies metadata only. Run the #158
`app.prepare_runtime_indexes --prepare` step with the setup identity and its
`--check` gate with the runtime identity, following that change's
`RUNTIME_INDEX_SETUP.md`. Keep setup credentials outside runtime configuration;
do not grant runtime `createIndex` to bypass a failed readiness check.

An index failure returns a safe database `503` before sending a code. Actual
Atlas permissions, trusted client-IP forwarding and proxy/app/SDK log
sanitization remain review and live-verification gates under #102/#84.

## Delivery and recovery semantics

The request endpoint retains its uniform empty `202` and `Cache-Control:
no-store` behavior when enabled. Before sending, the existing background path
persists the challenge's `started` state. It invokes SES at most once for that
challenge; known rejection or an unknown/timeout result is not automatically
retried. Startup/restart does not resend a persisted challenge.

The actual provider payload contains the temporary code only in memory.
Persistence retains code HMACs and token hashes, never raw codes, read tokens,
provider messages or email bodies. A valid exchange remains single-use and the
own-view projection excludes AI, scorecards and internal rationale. Application
state and staff authorization do not change as a result of code delivery.

SES acceptance is not proof of mailbox receipt. A restarted process may leave
an interrupted challenge marked `started`; that does not authorize a resend.
Do not apply #90's durable status-notification retry policy to candidate codes.

## Verification and independent handoff

The CI-selected `tests/requirements/test_uc02_applications.py` includes runtime
composition cases using actual routes and the actual sender, with only SES
client construction and MongoDB replaced by synthetic doubles. Coverage includes
the code/exchange/own-view journey, safe missing settings, no construction while
disabled, construction/adapter/index/shutdown errors, explicit injection,
known/unknown delivery outcomes and restart without an automatic resend.

An opt-in integration case uses real MongoDB with synthetic records and the
actual application/adapter, replacing only SES client construction. It verifies
one successful exchange across six concurrent requests, persisted session
access after application restart, replay denial and cooldown without a resend.
The fixture accepts only a single credential-free loopback seed without a
database path or query; it creates a uniquely named synthetic database. Run it
only against an isolated disposable local service, never Atlas or an existing
application database. The fixture prepares the candidate query/rate-limit
indexes explicitly before app startup, so it also exercises the verify-only
runtime when combined with #158. The offline real-SDK composition case uses botocore
`Stubber` and synthetic credentials; it skips explicitly if boto3 is unavailable.
Set `HIRETRACK_TEST_MONGO_URI` to the disposable service's loopback URI to opt in.

Useful local selections from `backend/`:

```sh
python -m pytest tests/requirements/test_uc02_applications.py -k candidate_runtime -q
python -m pytest tests/requirements/test_uc02_applications.py -k candidate_runtime_real_mongo -q
python -m pytest tests/requirements/test_uc02_applications.py tests/test_ses_client.py -q -rs
python -m pytest tests -q -rs
python -m behave tests/bdd/features --format progress --no-snippets
python -m behave tests/bdd/features --tags '@automated' --format progress --no-snippets
```

Record actual source, environment, commands and outcomes in the PR/#127 and
the owner's current report. Missing SDK, opt-in database/browser skips and
unimplemented full-BDD behavior must remain explicit; an offline fake send is
not cloud acceptance.

Before the separately authorized #106 live check, Emirhan supplies current SES
identity/IAM/secret/proxy/log/index readiness and a pinned runtime; Barkin and
Umut independently execute request → actual synthetic mailbox code → exchange →
minimal own-status on matching frontend/API revisions. Test replay, expiry,
cross-application access and failures without publishing codes, tokens, private
addresses or message bodies. No deployment, IAM change, synthetic email send,
Issue closure or acceptance checkbox is authorized by this runbook itself.
