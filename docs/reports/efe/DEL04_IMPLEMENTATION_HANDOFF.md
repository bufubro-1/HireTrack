# DEL-04 Implementation Handoff

**Date:** 12 November 2026. **Owner:** Efe Emin Uzundemir (`bufubro-1`).
**Tracking:** [DEL-04 #71](https://github.com/bufubro-1/HireTrack/issues/71),
[#87](https://github.com/bufubro-1/HireTrack/issues/87),
[#88](https://github.com/bufubro-1/HireTrack/issues/88).
**Sources:** UC-04/05; FR-09–14/16/18; accepted SDD-D01 in
[PR #62](https://github.com/bufubro-1/HireTrack/pull/62).
**Baseline:** `e65a9b1291f956ae06bc42583d793a00bbabe83a`, verified through the
GitHub main reference before implementation. Work was developed on
`feature/DEL-04-human-workflow` in an authorized isolated worktree.
Implementation revision and publication evidence are recorded in
[the current report](WEEK_06_REPORT.md) and the pull request.

**Published PR:** [#109](https://github.com/bufubro-1/HireTrack/pull/109), targeting
`main`. **Tested implementation commit:**
`ef72bd20cb2e20524ce9533e655baa0b95ad616d`. The subsequent publication-record
update changes documentation only. Review requests to `umuterginkaya` and
`magicontroll` were verified through GitHub; human reviews remain pending.

## Delivered behavior

- Human transitions require operation ID, expected state and application
  revision. The six allowed pairs are retained; invalid pairs return 422,
  stale writes or conflicting operation reuse return 409. Current role and
  job responsibility are checked before accepting a new request or replay.
- Recruiter-only job responsibility GET/PUT uses the job's independent
  revision and active human hiring managers. The legacy application-local
  `transition_manager_ids` no longer grants authority. Public job serialization
  excludes responsibility membership.
- Recruiter-only interviewer assignment GET/PUT supports replacement/revocation.
  Draft creation/editing/submission is scoped to the currently assigned author;
  recruiter reopening creates a linked version and preserves submissions.
- Four fixed criteria require strict integer 1–5 ratings and nonblank
  justifications on submission. Drafts may be incomplete. Legacy submissions
  remain read-only; reopening starts a blank draft without converting ratings.
- State/content changes, replay receipts and safe audit/notification intents
  share one conditional owning-document update. Scorecards create no pipeline
  transitions or candidate notifications. Existing histories are preserved.
- OpenAPI, current requirements/use cases and the frontend integration handoff
  describe the mandatory new contracts. Old write payloads return 422.

Primary code: `backend/app/application_workflow.py`, `interview_workflow.py`,
`workflow_operations.py`, application serialization and router registration.
Developer tests extend the existing workflow, requirement and MongoDB test
files and adapt the already automated workflow BDD steps. CI selection includes
the existing workflow test file; no CI or dependency changes were made.

## Execution ledger and implementation decisions

- Authorized: backend implementation, developer tests/contracts and isolated
  worktree creation. The original checkout and its pre-existing deletion of
  `backend/.env.example` were preserved.
- Publication authorization, 12 November: the user requested a PR for the
  relevant reviewers, including its necessary task-scoped commit/push and
  review requests. This does not authorize merging or closing acceptance tasks.
- Baseline focused pytest: **58 passed**. The initial new DEL-04 tests were run
  before implementation: **18 failed** at missing contracts/routes/behavior.
  After implementation: **18 passed**. Two subsequent legacy-reopening and
  assignment-read regressions were observed failing before their fixes.
- Pre-flight: both tasks share application `workflow_revision` and the atomic
  operation journal; job responsibility belongs to the job. Missing legacy
  revisions mean zero, so no bulk data migration is needed.
- Ruling: mutation receipts store only safe result metadata in the operation
  journal, with an actor-bound request fingerprint. Scorecard content remains
  in its owning record. This avoids duplicate feedback retention; callers must
  GET current authorized content after a mutation. If a caller assumes a receipt
  is the full scorecard, integration will fail; the OpenAPI and UI handoff make
  the receipt shape explicit.
- Ruling: legacy reopening creates blank version one linked to the unchanged
  old record. Inferring four criteria from two historic scores would fabricate
  evaluation evidence; the cost is that the interviewer must enter all four.
- The legacy preservation fixture uses BSON-compatible timestamp precision;
  the initial mismatch was database millisecond rounding, not an application
  mutation of history.
- Fresh-context agent-assisted final review found no actionable material
  defects. It performed read-only diff/AST/schema checks; it is not an
  independent human review or product acceptance.

## Fresh verification

Environment: Python **3.12.16**, existing environment
`/home/eeu/.codex/worktrees/8808/HireTrack/backend/.venv/bin/python`.
Commands below ran from `backend/`, using that executable for `python`.
No dependencies were installed or changed. One existing FastAPI/Starlette
TestClient/httpx deprecation warning was emitted; dependencies were preserved.

The task created a disposable localhost-only MongoDB 7 container from an
already available image:

```bash
docker run --rm --detach --name hiretrack-del04-mongo --publish 127.0.0.1::27017 mongo:7.0
docker port hiretrack-del04-mongo 27017
```

Its assigned test URI was `mongodb://127.0.0.1:32768`. Only generated synthetic
databases were used. Container shutdown removes this disposable test state;
this is not evidence about Atlas, production data or cloud deployment.

| Command / check | Actual result | Limit |
|---|---|---|
| `python -m pytest tests/test_application_workflow.py tests/requirements/test_uc04_pipeline.py tests/requirements/test_uc05_scorecards.py tests/requirements/test_uc08_notifications.py -q --tb=line` | **75 passed** | Developer verification, not independent acceptance |
| `HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:32768 python -m pytest tests/test_local_mongodb_integration.py -q --tb=line` | **2 passed** | Real isolated MongoDB; covers parallel replay, immutable history and API-instance restart, not cloud services |
| `HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:32768 python -m pytest tests -q -rs --tb=line` | **309 passed, 1 skipped** | Browser test skipped: `HIRETRACK_RUN_BROWSER_TEST` was not enabled |
| `python -m behave tests/bdd/features --tags @automated --format progress --no-snippets` | **14 scenarios passed, 31 skipped; 46 steps passed, 115 skipped** | Selected automated subset only |
| `python -m behave tests/bdd/features --format progress --no-snippets` | **14 scenarios passed, 31 error; 51 steps passed, 16 skipped, 94 undefined; exit 1** | Full BDD remains incomplete; this is not a passing suite or accepted product |
| `python -m ruff check --select E9,F63,F7,F82 app tests` | **PASS** | Existing repository syntax/undefined-name check |
| `python -m ruff check app/interview_workflow.py app/workflow_operations.py app/application_workflow.py tests/workflow_support.py tests/test_application_workflow.py tests/test_local_mongodb_integration.py tests/requirements/test_uc04_pipeline.py tests/requirements/test_uc05_scorecards.py tests/requirements/test_uc08_notifications.py tests/bdd/features/steps/application_workflow_steps.py` | **PASS** | Full configured Ruff rules on these task files |
| `git diff --check` | **PASS** | Includes tracked whitespace checks; new Python modules also passed Ruff |

Additional read-only checks validated all **58** OpenAPI JSON schemas and
matched runtime methods for all **6** added/changed workflow route groups.

### Pre-publication verification — 12 November 2026

The full pytest command was freshly repeated with the same Python environment
and a new disposable localhost-only MongoDB at `mongodb://127.0.0.1:32769`:
**309 passed, 1 browser test skipped**. The automated Behave command was also
repeated: **14 scenarios passed, 31 skipped**; the repository Ruff syntax check
passed. The earlier full Behave failure remains disclosed above; it was not
reclassified as passing. Test state was synthetic and container-scoped.
The disposable pre-publication container was stopped after verification.

The current main reference advanced to
`b6db386b09d3477b370248604c0babc7b282528c` after implementation began. Read-only
comparison found six changed AI/Kaan-report files, none overlapping this task's
files. No fetch, rebase or branch merge was performed; GitHub's PR checks and
mergeability assessment must cover the current base revision.

## Security, remaining work and acceptance

- Human authority is enforced server-side, including on replay. Assessment
  and scorecard processing cannot initiate hiring decisions. Audit and replay
  metadata contain references/fingerprints, not justification, reason, raw
  resume/provider content or credentials. Only the private decision retains
  a supplied human reason; scorecard justification stays in its private record.
- Job responsibility and internal-user roles are separate documents. Revocation
  denies subsequent requests, including replay. It does not cancel an already
  authorized request overlapping the revocation; no cross-document transaction
  or stronger in-flight cancellation guarantee was added.
- Barkın owns frontend integration [#93](https://github.com/bufubro-1/HireTrack/issues/93)
  and [#94](https://github.com/bufubro-1/HireTrack/issues/94). Umut owns independent
  [#105](https://github.com/bufubro-1/HireTrack/issues/105) coverage and
  [#106](https://github.com/bufubro-1/HireTrack/issues/106) live acceptance.
  Oğuzhan provides no contribution or review and is not a dependency.
- DEL-06 [#89](https://github.com/bufubro-1/HireTrack/issues/89)/#90 retains
  downstream canonical audit and SES dispatch/reconciliation responsibility.
  This change persists intents; it does not claim materialization or delivery.
- Obtain independent human review and integrated UI/browser/QA evidence before
  acceptance. Record a final source SHA and link tests/review/acceptance in
  #71/#87/#88 and [the current report](WEEK_06_REPORT.md) when authorized.
- Frontend, cloud, dependency and CI configuration were not changed. No merge,
  deployment, course submission, Issue/acceptance checkbox or remediation
  status update is included in publication. PR/check/reviewer evidence belongs
  in the PR and current report; acceptance remains separate.

## Suggested PR text

**Title:** Complete scoped human workflow and versioned interview scorecards

Implement DEL-04 (#71/#87/#88) with job-scoped human transition authority,
actor-bound replay, optimistic revisions, recruiter assignments and immutable
four-criterion scorecard versions. New write payloads are mandatory; legacy
records remain readable without inferred ratings. See this handoff for actual
checks, the incomplete full BDD suite, integration boundaries and review gates.
