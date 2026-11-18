# Initial administrator and email index setup

**Tracking:** [DEL-08-01 #84](https://github.com/bufubro-1/HireTrack/issues/84),
parent [DEL-08 #75](https://github.com/bufubro-1/HireTrack/issues/75), earlier
decision [#47](https://github.com/bufubro-1/HireTrack/issues/47).<br/>
**Requirements:** UC-07, FR-16/17/18, NFR-03/04/05, SDD-D01.<br/>
**Owners:** Efe implements; Emirhan reviews operational permissions; Umut
independently verifies. A procedure or passing local test is not runtime
provisioning authority or live acceptance.

## Preparation and privileges

Run the reviewed backend revision using Python 3.12 and its existing locked
dependencies, from the `backend` directory. Use an authorized maintenance
window, before opening user-management traffic. Confirm the intended database
and secret reference/version through the approved operational process.

The command uses existing `MONGODB_URI` and `MONGODB_DATABASE` settings.
Deliver the connection secret through the separately authorized secret-delivery
process; do not paste it into a command argument, shell history, a report or
an Issue. The CLI does not retrieve Parameter Store secrets or implement #102's
startup/rotation composition. Never print the environment or enable verbose
driver logging. A JWT signing secret is unnecessary for provisioning; configure
the API's signing secret separately before login verification.

Use a temporary operator database identity scoped to the intended database's
`internal_users` collection. It needs `find`, `listIndexes`, `createIndex` and,
for account provisioning, `insert`. If the collection does not exist, arrange
authorized collection creation (`createCollection`) or have it prepared first.
Use acknowledged writes (`w=0` is refused), normal Atlas TLS and the approved
network allowlist. No user/role administration, update, delete, drop-index or
drop-database privilege is required by this command. Emirhan must independently
verify the actual Atlas role and negative-access evidence before live use.

The API user-creation path requires `find`/`insert` and `listIndexes` for this
collection, in addition to its separately reviewed application privileges.
Do not grant API/worker identities `createIndex` just to make user creation
work. Other application indexes and privileges are outside this task.
For the complete five-index manifest, see the separate
[controlled runtime setup](RUNTIME_INDEX_SETUP.md); this bootstrap command retains
its users-only scope and does not authorize broader privileges.

## Controlled index preparation

The index manifest is `internal_users.uq_internal_users_email`: ascending
`email`, unique, non-sparse, no partial filter and simple comparison. MongoDB's
existing unique `_id` index also protects the reserved bootstrap account.

An authorized operator can prepare the email index without supplying account
details or a password, including without an interactive terminal:

```bash
python -m app.bootstrap_admin --prepare-indexes-only
```

The command validates existing emails and refuses invalid, noncanonical or
duplicate records without modifying them. Canonical email means validated,
trimmed and lowercase. It creates only the missing named index and verifies
its options. Incompatible existing indexes are refused; no records/indexes are
rewritten or deleted. Preparation is repeatable for clean data and an approved
index. Conflicting data/indexes require separate owner-reviewed remediation.

## Provision the initial administrator

Use a private interactive terminal. The following identity is a synthetic
example, not a default account or a suggested production credential:

```bash
python -m app.bootstrap_admin --email admin@example.com --display-name "Synthetic Administrator"
```

Enter and confirm an independently chosen password in the two hidden prompts.
The password must have at least 12 characters and no more than 72 UTF-8 bytes.
The command accepts no password argument, password environment variable or
stdin automation mode. It refuses execution if terminal echo cannot be
disabled; never work around this by piping a password or recording a terminal.

The command validates inputs, refuses any existing administrator (including
inactive accounts) or the reserved bootstrap account, prepares/verifies the
email index and inserts one active administrator. It never promotes an existing
user or changes a password/role. An existing non-admin with the same normalized
email blocks provisioning. Concurrent invocations can insert at most one
bootstrap account, even with different emails.

The account has a stable reserved `ObjectId` derived from the first 12 bytes
of SHA-256 over `HireTrack.initial-administrator.v1`. Retain this account record
if its role or active status changes. Physical record deletion can remove the
one-time guard; deletion, disaster recovery and administrator recovery are
separate authorized procedures, not supported by this command.

The account and minimal embedded `user.bootstrapped` audit entry are inserted
atomically. The audit actor is `management_command` / `bootstrap_admin`, not a
fabricated authenticated human. Record the responsible human operator in the
restricted execution record alongside the approved source/environment and time.
Only a bcrypt hash is stored; the command prints no password, hash, user input,
connection URI, token or raw database exception.

## Results and failure handling

| Exit | Meaning | Operator action |
|---|---|---|
| 0 | Account created, or index-only preparation succeeded | Record the operation mode and sanitized result. |
| 2 | Invalid invocation/input, unavailable secure terminal or input EOF | Correct the input/terminal; no account was written. |
| 3 | Existing administrator/bootstrap account or conflicting identity data | Stop; do not reset, promote or delete records to force a rerun. |
| 4 | Configuration, database, index or privilege failure | Have the responsible owner inspect state through an authorized channel. |
| 130 | Interrupted operation | Verify database state before retrying. |

A connection/write failure or interruption can occur after the server accepted
the insert. Do not assume failure proves no account exists. Inspect state with
authorized tools without copying hashes/credentials into evidence; a rerun must
refuse an existing account and leave it unchanged. Index preparation can remain
after a failed account insert. Password recovery is not a bootstrap rerun.

API `POST /v1/users` still requires an authenticated administrator. A missing,
incompatible or inaccessible email index returns sanitized `503`; a duplicate
email returns `409`. The API never creates this index. No public signup or
bootstrap HTTP route is added.

## Verification and evidence handoff

Run tests against isolated synthetic accounts only. From `backend`, using the
reviewed Python environment:

```bash
python -m pytest tests/requirements/test_uc07_administration.py tests/test_recruitment_read.py tests/requirements/test_nfr03_authentication.py -q
python -m pytest tests/test_local_mongodb_integration.py -k bootstrap -q -rs
python -m behave tests/bdd/features --tags @automated --format progress --no-snippets
python -m ruff check --select E9,F63,F7,F82 app tests
git diff --check
```

The MongoDB tests require `HIRETRACK_TEST_MONGO_URI` delivered as a
localhost-only, unauthenticated MongoDB URI without path/query parameters.
They use random `hiretrack_synthetic_bootstrap_*` databases, create synthetic
records only and close their clients. They deliberately do not delete databases;
cleanup needs a separate approved retention action. No Atlas/production URI is
accepted by this test entry point. See the existing
[integration runbook](../reports/umut/INT01_DOCKER_RUNBOOK.md) for local setup.

Coverage includes initial login and administrator access, repeat refusal,
active/inactive/demoted bootstrap accounts, duplicate emails/legacy data,
index and permission failures, password limits/confirmation/echo refusal,
sanitized output and concurrent creation. Real local MongoDB additionally
checks unique-index behavior, incompatible collation and login after API restart.
Mocked permission failures do not establish actual Atlas privilege isolation.

For separately authorized runtime verification, use the approved private login
UI or a client that handles credentials/tokens in memory without displaying or
logging them. Verify login and administrator-only access, then verify rerun
refusal and unchanged account state. Do not use a command with passwords or
tokens embedded in its arguments, or retain request/response captures.

Attach source/PR SHA, environment identifier, exact commands and PASS/FAIL/SKIP
results, operator authorization, Emirhan's privilege review and Umut's independent
acceptance to #84/#75 and Efe's current weekly report. No secret values belong
there. Local test success does not close the Issue or establish live delivery.
