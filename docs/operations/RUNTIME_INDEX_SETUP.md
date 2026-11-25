# Controlled runtime index setup — DEL-08 / #75

HTTP submission, candidate access, and browser staff login verify index metadata without creating
indexes. Prepare the fixed manifest through an authorized operator identity
before opening these routes. Connectivity alone is not runtime readiness.

| Collection | Index | Ascending key | Unique | Sparse | TTL |
|---|---|---|---|---|---|
| `internal_users` | `uq_internal_users_email` | `email` | true | false | none |
| `applications` | `uq_application_upload_secret` | `_upload_secret_hash` | true | true | none |
| `applications` | `uq_application_completion` | `_upload.completion_hash` | true | true | none |
| `candidate_access` | `ix_candidate_read_hash` | `sessions.token_hash` | false | true | none |
| `candidate_access_limits` | `ttl_candidate_limits` | `expires_at` | false | false | 0 seconds |
| `staff_sessions` | `ttl_staff_sessions` | `expires_at` | false | false | 0 seconds |

Simple comparison and no partial filter are required. There is no application
TTL. The limits TTL only cleans expired rate-limit metadata; it is not an
authorization check. Grant expiry never authorizes application deletion.
Staff restore also checks expiry on each request. The staff TTL index cleans up
expired restoration records independently of authorization.

## Operator sequence

Use the reviewed Python 3.12 environment and hash-locked dependencies, from
`backend/`. Deliver `MONGODB_URI` and `MONGODB_DATABASE` through the approved
configuration channel, never command arguments or report/log values.

```sh
# Metadata-only verification:
python -m app.prepare_runtime_indexes --check
# Separately authorized setup, then verify:
python -m app.prepare_runtime_indexes --prepare
python -m app.prepare_runtime_indexes --check
```

One explicit mode is required. Missing/unknown/both modes refuse before connecting.
Neither mode creates, promotes or resets an account. The existing
[administrator bootstrap](ADMIN_BOOTSTRAP.md) remains separate:
`bootstrap_admin --prepare-indexes-only` retains its users-only scope.

The setup identity needs index inspection/creation on these exact collections and
`find` on `internal_users` for normalized-email validation. Use acknowledged writes;
arrange collection creation only if required. No role administration or deletion
is needed. Emirhan reviews actual Atlas setup/runtime grants and negative evidence.

Runtime identities need `listIndexes` on collections whose routes verify readiness,
plus their separately reviewed CRUD grants. Removing this `createIndex` dependency
does not establish the complete API/worker permission matrix or change live roles.
Staff-session restoration requires `listIndexes`, `find`, `insert`, and `remove`
on `staff_sessions` for the API runtime. Prepare and verify the index before
rolling out the #250 API. Browser staff login returns a sanitized 503 if index
verification or session storage fails.

## Failure and recovery

| Exit | Meaning / next action |
|---|---|
| 0 | Complete manifest verified; preparation completed if requested. Record source, environment alias, mode and safe result. |
| 2 | Invalid invocation. Correct the explicit mode; no connection attempted. |
| 3 | Conflicting identity/indexed data. Stop; never rewrite/delete records to force uniqueness. |
| 4 | Missing/incompatible metadata, configuration, privilege or database failure. Inspect actual state before retrying. |
| 130 | Interrupted. Verify actual index state before deciding whether to rerun. |

Setup validates existing definitions and identity data, creates only missing
indexes and is repeatable on a compatible database. Wrong names/options and
conflicting data require separately authorized remediation. This command never
drops or renames indexes. Index DDL across collections is not transactional:
a later failure or lost reply can leave some indexes created. Preserve them and
run `--check`; a nonzero exit does not prove that nothing happened. Existing
candidate/staff documents are never rewritten. Diagnostics omit raw values;
external driver logs also need sanitization.

Missing/incompatible application indexes produce sanitized 503 before insertion.
Candidate index failure produces 503 with `Cache-Control: no-store` before rate
reservation or email. Existing opt-in, lifetimes, privacy and no-resend rules
remain unchanged. Candidate readiness is cached after successful verification
within a lifespan; operator changes require reviewed restart/reverification.

## Evidence and independent handoff

The existing CI-selected UC02 file covers real-route requests with index creation
denied, missing/incompatible metadata, non-destructive conflicts, explicit CLI
modes and safe errors. Its opt-in real-MongoDB case checks setup/replay with
non-simple collection defaults, explicit simple indexes and a full synthetic
submission/code/exchange/own-view journey while index creation is blocked.
The test accepts only one credential-free loopback seed, never Atlas.

Record source, exact commands/outcomes, human review and limitations in the PR/#75
and current report. Coordinate #154 SES wiring and #123 QA fixture reconciliation
on the actual integrated source. These checks do not establish deployed Atlas
grants, EC2 health, image consistency or #106 acceptance. This runbook itself
authorizes no live setup, role change, merge or deployment.

The canonical audit index is prepared separately under #89.

## Canonical audit setup and materialization

Use the separately approved setup identity to prepare and verify
`ix_audit_entity_time` on `audit_records`, then discard the temporary setup
configuration. The audit option is limited to this collection.

```sh
python -m app.prepare_runtime_indexes --audit --prepare
python -m app.prepare_runtime_indexes --audit --check
```

An authorized materializer uses only read access on the owning collections
and find/insert on `audit_records`. Invoke one bounded batch at a time.

```sh
python -m app.audit_materializer --max-batch 100
```

Exit 0 reports successful processing of the current page. Exit 1 reports
unmaterialized or inconsistent events and lists their safe source positions.
Exit 2 indicates a configuration or database failure. Save the page input
and output on failure, rerun from the same input after resolving the cause,
and retain unresolved positions if proceeding with independent pages.
Use `--after` with the preceding `next_cursor` until a page returns a null
cursor. Start later sweeps from the beginning to pick up events appended to
earlier documents. The cursor is a scan position, not durable acknowledgment.

The materializer inserts canonical records once and compares their full
normalized identity and payload on replay. It reads source intents with
majority read concern and acknowledges majority-journaled canonical writes.
For legacy events, the position
within the original append-only array is part of the identity. For new AI
events, the versioned source key records the application, run, worker attempt,
stage, stage attempt and outcome. Its SHA-256 digest is truncated to 96 bits
for the MongoDB ID. A collision is reported if the existing normalized
record differs. An interrupted write is safe to retry without changing the
source or existing canonical record.

AI input references append the verified object version after `#` when the
identifier passes validation. Reserved version characters are percent-encoded.
The committed assessment event references the exact published assessment ID.
Historical key-only input references retain their original scope.
