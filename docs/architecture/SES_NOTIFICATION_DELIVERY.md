# SES notification delivery — PM decisions and runtime review

**Decision date:** 16 November 2026<br/>
**Tracking:** #90 / DEL-06-02, parent #73; runtime #75/#102; QA #76/#105/#106.<br/>
**Requirements:** UC-08, FR-15/18 and NFR-04–06.<br/>
**Status:** PM ACCEPTED; Emirhan's independent runtime/security review PENDING.
Implementation, API/frontend alignment and live acceptance are not established.

## Authority and existing boundaries

Efe Emin Uzundemir (`@bufubro-1`) explicitly accepted options **1A, 2A, 3B and
4A** in the 16 November task conversation and requested a PR for Emirhan
(`@Emoli22`) to review. This records Efe's decision, not Emirhan's approval.
Reviewer assignment is not independent approval. No conversation permalink is
available.

Retain [SDD-D01](../decisions.md#sdd-d01--accepted-behavior-and-data-design--10-november-2026):
one notification intent per successful allowed human transition, atomic owning-
application state/audit/intent commit, stable event identity, safe status/tracking
content, and at most two retries after the initial attempt only when non-acceptance
is known. Ambiguous acceptance is held for human reconciliation. Delivery failure
never reverses the human transition, and AI never initiates `Offer` or `Rejected`.

Verified main baseline: `0b75b4b0b82faaeefbdc0d0b2d104e3de29099c7`.
AWS SDK #133, SES-client construction #134 and administrator bootstrap #132 are
already merged. Historical #102 statements awaiting those code deliveries are
superseded for code availability; their runtime/IAM/mailbox evidence remains
separate. This decision adds no dependency or CI change.

## 1A — Shared SES construction, separate purpose-specific senders

Reuse [build_ses_client](../../backend/app/ses_client.py) for client construction.
Keep candidate-access code delivery and human-transition status notifications
behind separate sender/composer interfaces. Reuse the factory/configuration;
separate processes need not share one in-memory client object.

The existing [candidate code sender](../../backend/app/candidate_access_delivery.py)
retains its transient-code, expiry and uncertain-send rules. The new status sender
consumes only approved notification data and returns structured sanitized outcomes.
Do not persist access codes or route them through a durable notification payload.
Status messages contain the human transition and safe tracking information only,
excluding AI rationale, scorecard feedback, raw resumes and reusable access grants.

Alternative considered: one generic sender for both purposes. It increases
shared abstraction but couples different persistence and retry rules. Separate
purpose interfaces retain that distinction with the already reviewed SES factory.

Preserve the client's existing connect/read settings of 3/5 seconds and
`total_max_attempts=1`; the SDK makes no automatic retry. These phase timeouts
are existing configuration, not a newly demonstrated total request deadline.
The durable dispatcher owns status-notification retry/reconciliation; candidate
code issuance retains its own policy. No retry budget may multiply across layers.

## 2A — Independent notification process on the same EC2 host

Run a separately managed notification-dispatch process on the existing accepted
EC2 host. Keep it independent of the web request lifecycle and the AI worker's
process/restart behavior. Do not add a server, queue service or second runtime
role/profile through this decision. Runtime deployment and effective permissions
remain subject to #75/#102/#144 review and the confirmed Stockholm Region.

Alternative considered: a second loop inside the AI worker process. That reduces
process supervision but couples delivery to long AI work and process failures.
The accepted separate process requires measured memory/process overhead, startup,
shutdown and recovery evidence; its capacity is not assumed from past smoke tests.

Retain the application-owned atomic intent, then materialize canonical delivery
records idempotently using stable event IDs. The exact schema, indexes, claim
and projection-reconciliation protocol require implementation review. Inserting
an intent is not provider acceptance; a duplicate materialization must not create
another logical notification. Preserve a canonical status source and explicitly
reconcile any embedded read projection rather than maintaining independent truths.

Before each SES side effect, durably claim the notification and record attempt
start. A recovered unfinished sending attempt is an unknown outcome, not an
automatic resend. Missing/invalid configuration must send nothing. Coordinate
graceful shutdown and concurrent dispatchers so stale workers cannot overwrite
newer durable outcomes. Do not promise exactly-once external email delivery.

## 3B — Explicit provider-acceptance states

The current [NotificationEvent contract](../../api/openapi.yaml) has only
`pending`, `sent`, `failed`. Select the following target state vocabulary:

| State | Meaning | Required behavior |
|---|---|---|
| `pending` | Eligible work awaits its first or permitted scheduled retry. | Observe retry budget, claim ownership and sender/recipient readiness before sending. |
| `sending` | A durable attempt-start record exists; the SES call is in flight. | Do not launch another send for that attempt. |
| `accepted` | SES accepted the request and returned verifiable acceptance metadata. | No automatic resend; do not describe it as confirmed mailbox delivery. |
| `unknown` | SES acceptance cannot be established, including an unfinished attempt recovered after a crash. | Hold for authorized human reconciliation; never automatically resend. |
| `failed` | A terminal known failure or exhausted permitted retry budget. | Expose a safe reason/status without reverting the application transition. |

A known transient non-acceptance may return to scheduled `pending` only within
the existing **three total attempts**. A permanent known rejection need not be
retried. Timeout/connection failures after possible submission are not presumed
safe to repeat. Concrete error classification, scheduling and recovery rules
must be tested and independently reviewed; this record invents no retry interval
or lease value.

Alternative considered: retain the old enum and add separate explanatory fields.
The PM selected explicit states so uncertainty is visible without reconstructing
it from multiple fields. Efe and Barkin must review the OpenAPI/frontend handoff
and any legacy-record compatibility plan before implementation acceptance. Do
not silently reinterpret persisted `sent` values as confirmed delivery or perform
an unapproved migration.

An SES `MessageId` is provider acceptance evidence, not proof that the recipient
received the message. No `delivered` state is introduced by this decision.
Actual synthetic mailbox receipt and any future provider-delivery tracking remain
separate evidence. Sender identities, permitted recipients and sending limits
must be verified for the configured Region and account.

## 4A — Audited operator command for reconciliation

Provide a narrowly authorized operator command for inspecting unknown outcomes
and recording an evidence-backed disposition. Preserve event/attempt identity,
operator/action/time and a sanitized evidence reference; do not rewrite or delete
attempt history. Record only the minimum structured metadata needed for review.

Alternative considered: a new management-screen/API workflow. Defer it because
it adds UI, endpoint and role-grant work to the immediate delivery. The command's
operator permissions must be reviewed; this decision gives application
administrators no automatic new capability or hiring-transition authority.

Unknown outcomes must remain held while evidence is inconclusive. Any later
retry requires established non-acceptance, an applicable retryable outcome and
remaining budget under the same logical notification; there is no unconditional
force-resend path. Reconciliation does not mark a mailbox delivered without
separate proof and cannot alter the human application state.

## Ownership and Emirhan's requested review

| Owner | Required delivery / review | Current boundary |
|---|---|---|
| Efe | #90 status composer/sender, durable attempt/recovery/reconciliation behavior and exact API/data contract. | PM direction accepted; implementation and acceptance pending. |
| Emirhan | #75/#102 runtime composition, supervision, locked release images, same-host capacity, SES identity/IAM/logging and operator-permission review. | Independent PR approval and current live evidence pending. |
| Umut | Failure/replay/recovery/content-privacy and independent synthetic integration evidence. | No execution or acceptance inferred from this record. |
| Barkin | Target state vocabulary and UI/API compatibility review. | Separate confirmation required; not inferred from Emirhan's review. |

Emirhan, please approve or request changes on the following concrete handoff:

1. Confirm reuse of `build_ses_client()` with separate code/status senders and
   no SDK retry multiplier; identify the scoped #90/#102 composition deliverables.
2. Propose process supervision, startup/readiness/shutdown and same-host resource
   checks for the independent notification process. Preserve AI-worker #98 gates;
   they do not establish notification-runtime readiness.
3. Supply a secret-free reviewable permissions/configuration package: configured
   Stockholm SES sender, permitted synthetic recipients via the approved channel,
   scoped `ses:SendEmail`, effective shared-role permissions, rate/quota
   coordination, sanitized logging and operator access. Do not publish addresses,
   credentials, codes or message bodies as review evidence.
4. Keep the release image aligned with the tested hash-checked lock and record
   source/image identities. Existing default-image dependency drift remains a
   #102 gate, independent of these design approvals.
5. Coordinate a synthetic check with Efe/Umut only after a reviewed implementation,
   verified runtime prerequisites and applicable live-execution authorization.
   Record SES acceptance separately from mailbox receipt and disclose any failure.
6. Provide realistic delivery targets and unresolved inputs against the existing
   18 November feature and 22 November testing-report deadlines. This decision
   grants no new ETA or extension and supplies no runtime-ready claim.

## Required verification before implementation acceptance

Use synthetic fixtures and exact source identities. Test actual composed message
content, not only the event metadata projection. Cover duplicate human-operation
replay, duplicate materialization, competing dispatchers, durable attempt-start
before SES, accepted responses, known transient/permanent rejection, retry
exhaustion, timeout/unknown acceptance, crash before/after SES, restart recovery,
stale outcome writes, operator authorization/audit and unchanged human
state/transition/notification intent identity. Preserve candidate-code privacy
and replay behavior independently.

Publish exact commands, actual PASS/FAIL/SKIP/undefined counts, dependency and
CI-selection limits, and distinctions between fake SES, local MongoDB, actual
SES acceptance and mailbox receipt. Identify any required CI change separately.
Evidence belongs in #90/#102 and the owners' current weekly reports; #76/#106
retain independent integrated acceptance.

**This PR's boundary:** Documentation only. No application/test/OpenAPI,
dependency, CI, IAM/index, data, deployment or existing report change. No email
is sent, process enabled, acceptance checkbox changed or Issue completed.
Emirhan's review, implementation approval, merge, live execution and acceptance
remain distinct; this record authorizes none of those operational actions.

References: [#90 acceptance criteria](https://github.com/bufubro-1/HireTrack/issues/90),
[#102 runtime handoff](https://github.com/bufubro-1/HireTrack/issues/102#issuecomment-6892199152),
[AWS SES SendEmail](https://docs.aws.amazon.com/ses/latest/APIReference/API_SendEmail.html),
[regional sending limits](https://docs.aws.amazon.com/ses/latest/dg/manage-sending-quotas.html),
[SES event notifications](https://docs.aws.amazon.com/ses/latest/dg/monitor-sending-activity-using-notifications.html).
Public service documentation does not establish the current account's readiness.

## Local dispatcher and operator commands

Run the independent dispatcher with `python -m app.notification_dispatch
dispatch --max-batch 100`. It reads a bounded page of application intents and
processes at most the same number of eligible or expired attempts. Provide
`--after NEXT_CURSOR` for the next page. Begin later sweeps at the start to
discover new intents on earlier applications. Retain any reported failed
positions for investigation and replay. The command expects a supervisor
or an operator to manage invocation and the scan cursor.

Set `NOTIFICATION_DISPATCH_ENABLED=true` only in the approved environment,
with verified `SES_REGION`, `SES_SENDER_EMAIL`, and MongoDB configuration.
Provide the approved synthetic addresses in the worker-only
`NOTIFICATION_SYNTHETIC_RECIPIENTS` setting as a comma-separated list.
The default is disabled. After enabling canonical reads, keep the setting on
for the API while stopping the independent dispatch process as needed. The
staff feed reads canonical status for materialized events and uses the
existing source status for legacy or unmaterialized events. The API identity
needs find access on `notification_events` for the canonical projection.

Source reads use majority read concern. The canonical ledger acknowledges
majority-journaled writes before any SES attempt. The first implementation
uses a 60-second attempt lease. Known transient
non-acceptance is eligible for another attempt after 60 seconds, then 300
seconds. An expired claim or ambiguous response becomes `unknown` and
requires reconciliation. These timings require runtime-owner review.

Use a separate MongoDB account with the reviewed database-scoped
`hiretrack_notification_operator` role for the commands below. Atlas
defines the role in `admin` and scopes its grants to the application database.
The
dispatcher and API use their own runtime identities. The command verifies
connection identity and records the operator in each disposition.

```sh
python -m app.notification_dispatch inspect --event-id EVENT_ID
python -m app.notification_dispatch reconcile --event-id EVENT_ID --attempt-id ATTEMPT_ID \
  --disposition accepted --evidence-reference TICKET_ID --message-id SES_MESSAGE_ID
```

An operator uses `failed` for confirmed terminal non-acceptance.
`retryable` requires evidence of transient non-acceptance, proof that the
previous sender has settled, and remaining budget. Keep inconclusive
outcomes held. Use an approved reference identifier for evidence. An SES
message ID establishes provider acceptance only.
