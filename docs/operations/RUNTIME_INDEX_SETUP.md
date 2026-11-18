# Controlled runtime index setup — DEL-08 / #75

HTTP submission and candidate access verify index metadata without creating
indexes. Prepare the fixed manifest through an authorized operator identity
before opening these routes. Connectivity alone is not runtime readiness.

| Collection | Index | Ascending key | Unique | Sparse | TTL |
|---|---|---|---|---|---|
| `internal_users` | `uq_internal_users_email` | `email` | true | false | none |
| `applications` | `uq_application_upload_secret` | `_upload_secret_hash` | true | true | none |
| `applications` | `uq_application_completion` | `_upload.completion_hash` | true | true | none |
| `candidate_access` | `ix_candidate_read_hash` | `sessions.token_hash` | false | true | none |
| `candidate_access_limits` | `ttl_candidate_limits` | `expires_at` | false | false | 0 seconds |

Simple comparison and no partial filter are required. There is no application
TTL. The limits TTL only cleans expired rate-limit metadata; it is not an
authorization check. Grant expiry never authorizes application deletion.

## Operator sequence

Use the reviewed Python 3.12 environment and hash-locked dependencies, from
`backend/`. Deliver `MONGODB_URI` and `MONGODB_DATABASE` through the approved
configuration channel, never command arguments or report/log values.

For the #161 staging release, set `HIRETRACK_STAGING_SECRETS_DIR=/run/secrets/hiretrack`
in the API and index-check process environments. Mount `mongodb_uri` read-only
for both processes and `jwt_secret` read-only for the API only. The container
user needs read access to its files. Each file contains one nonblank UTF-8
value without line breaks or NUL bytes. The reader preserves valid values
verbatim and refuses startup if a required file is missing, unreadable or
invalid, even when a matching environment value exists. Keep
`MONGODB_DATABASE` in the environment. Run `--prepare` separately with the
approved setup identity through the operator configuration channel.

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
