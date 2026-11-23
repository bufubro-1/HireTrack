# Kaan - Week 7 report

**Owner:** Kaan Efe Taş (`@kaant7`), AI Pipeline<br/>
**Period:** 16-22 November 2026<br/>
**First plan date:** 22 November 2026 (this record was written on the last day of the week, from the PRs, reviews and decisions on GitHub; earlier days are reconstructed from them, not from a contemporaneous plan)<br/>
**Last update:** 22 November 2026 (dated additions and corrections only; earlier entries are kept as written)<br/>
**Working branches (all from `origin/main`):** `feature/99-httpx-transport` (#165), `feature/99-request-budget` (#166), `feature/142-attempt-watchdog` (#167), `feature/142-mongo-client-timeouts` (#168), `feature/98-real-mongodb-worker-tests` (#147), `feature/142-worker-version-check` (#185), `docs/100-reanalysis-contract` (#186), `feature/146-ai-inventory-fixtures` (#187), `feature/142-watchdog-subprocess-evidence` (#188), `feature/100-assessment-input-provenance` (#215), `feature/100-reanalysis-admission` (#216), `feature/100-assessment-history-view` (#217), `feature/99-bounded-live-smoke-harness` (#218), `feature/99-provider-factory` (local commit, no PR yet), `docs/70-kaan-week7-report` (this report)

**Start-of-week branch state.** The team uses GitHub Flow, so no personal-branch
sync was done. Task branches were created from `origin/main` and brought up to
date with it by merge, never by rebase, and local `main` was not changed. Work
was handed over as commits and pull requests that Kaan made, pushed and opened;
the assistant (Claude Code) wrote the code, tests and drafts and ran the checks.

Sources: [delivery checklist](../../../HireTrack_DELIVERY_TODO_2026-11-16.md) (KAA-01 to
KAA-05), [Week 7 plan](../weekly_plan/WEEK_07_PLAN.md), [Week 6 report](WEEK_06_REPORT.md),
[decision record](../../decisions.md) (AI-DELIVERY-01, AWS-SHARED-05), the
[reanalysis contract](../../architecture/AI_REANALYSIS_CONTRACT.md) and the
assessment inventory (document in [PR #187](https://github.com/bufubro-1/HireTrack/pull/187), not on `main` yet), Issues
[#98](https://github.com/bufubro-1/HireTrack/issues/98), [#99](https://github.com/bufubro-1/HireTrack/issues/99),
[#100](https://github.com/bufubro-1/HireTrack/issues/100), [#142](https://github.com/bufubro-1/HireTrack/issues/142),
[#146](https://github.com/bufubro-1/HireTrack/issues/146) and [#92](https://github.com/bufubro-1/HireTrack/issues/92).

## Plan

Taken from the delivery checklist (16 November). The checklist's due dates were
not met for the live provider check and for reanalysis; see the carry-over table.

| Task / requirement | Planned work and expected output | Acceptance criterion | Dependency / shared decision | Planned check |
|---|---|---|---|---|
| KAA-01 handoff | Scoped implementation and ETA for #99 transport and #100 matching/reanalysis; response contract agreed with Efe and Barkın. | Owner responses identify interfaces, allowed synthetic scope, key and model inputs and remaining disagreement. | PR #149; PM decisions of 16, 19 and 20 November | Review of the contract PR |
| KAA-02 enforcement and worker evidence (#98, #142) | Real enforcement of the 180 s lease, 600 s attempt ceiling, three claims and the 45 s provider call; corrected #147; process-level evidence. | Corrected-SHA evidence for competition, renew/reclaim, long stages, stale insert and restart. | #167, #168, #147; Emirhan's runtime entrypoint (#177) | Offline tests, opt-in real MongoDB |
| KAA-03 provider transport and live check (#99) | HTTPX transport with a total deadline, a request budget with a stop on the first 429, a provider factory, a bounded live smoke harness. | Offline negative tests pass; an authorized bounded synthetic TR/EN check with versions and timings only. | PM smoke-test conditions; Emirhan's key and runtime confirmation | Offline tests, then one authorized live run |
| KAA-04 matching and reanalysis (#100) | Run and version model, prior-result provenance, separate latest-run and last-successful results. | Synthetic success, failure, reanalysis, version isolation and negative privacy tests independently checked. | PM Phase A decisions; Emirhan for Phase B | Contract review, then tests |
| KAA-05 cleanup input and fixtures (#146) | Read-only inventory of orphan assessments and synthetic scenarios; hand-off to Umut's acceptance. | The documented classes and fail-closed rules are tested; no deletion is executed. | AWS-SHARED-05 | Offline tests with mutation checks |

This section shows the plan only; it is not evidence of completion.

## Dated progress and completed work

Dates are UTC dates of the GitHub events. "Merged" means a human merged the PR into `main`; it is not acceptance.

| Date | Task | Output | PR / Project / decision link | Status |
|---|---|---|---|---|
| 17 Nov | Request budget | `RequestBudget` around the transport: at most 12 requests including discovery and retries, a stop on the first 429, a ledger of operations and outcomes, no message text. | [#166](https://github.com/bufubro-1/HireTrack/pull/166), merged 18 Nov (`61b1a27`) | Merged |
| 17 Nov | HTTPX transport | `HttpxTransport` for the Gemini adapter: a total per-call deadline that covers name resolution, a size cap on the raw stream, refusal of redirects and of any non-identity coding, a received 429 returned from the headers without reading its body, parse failures mapped to a bare provider error. | [#165](https://github.com/bufubro-1/HireTrack/pull/165), merged 19 Nov (`4d8e185`) | Merged |
| 17 Nov | Attempt watchdog | `AttemptWatchdog`: arms from the persisted lease expiry plus a grace, extends on every successful renewal, ends the process by SIGALRM when an attempt outlives its lease; prerequisites (main thread, default signal disposition, signal mask, PID 1) are checked before any claim. | [#167](https://github.com/bufubro-1/HireTrack/pull/167), merged 19 Nov (`ef91716`) | Merged |
| 17 Nov | MongoDB client builder | `MongoTimeouts` (5000/5000/10000 ms and `timeoutMS` 15000), a scheme check, driver warnings turned into one fixed error, and a lease check for the operation bound. | [#168](https://github.com/bufubro-1/HireTrack/pull/168), merged 19 Nov (`5e25323`) | Merged; `check_against` is not called by any entrypoint yet |
| 17 Nov | Live smoke authorization request | Request for the recorded authorization the AI-DELIVERY-01 decision requires, with the envelope the PM accepted on 16 November. No hosted request was made. | [#99](https://github.com/bufubro-1/HireTrack/issues/99) | Posted; PM decision 19 Nov (below) |
| 15-19 Nov | Real MongoDB worker evidence | Opt-in tests for claim competition and fenced publication against an isolated local MongoDB. | [#147](https://github.com/bufubro-1/HireTrack/pull/147), merged 19 Nov (`4ce8612`) | Merged |
| 19 Nov | Exact-version read | `read_verified_object` never asks the store without a usable `object_version`, so a missing version cannot mean "the current one". | [#185](https://github.com/bufubro-1/HireTrack/pull/185), merged 19 Nov (`a7b61aa`) | Merged |
| 19 Nov | Provider factory proposal | Settings contract for `build_provider` (`AI_PROVIDER` must be `gemini`, `GEMINI_API_KEY`, two model IDs, no mock fallback, factory errors name settings only). Accepted by the PM the same day; the code is committed locally on `feature/99-provider-factory` but **no PR is open**. | [#99](https://github.com/bufubro-1/HireTrack/issues/99) | Contract accepted; implementation PR not opened |
| 19 Nov | PM decision on the bounded smoke test | Conditionally approved with three gates: the harness merged, Emirhan's runtime and key confirmation, and dated "authorized" confirmations from Emirhan and Kaan. | [#99 decision](https://github.com/bufubro-1/HireTrack/issues/99) (PM, 19 Nov 16:16 UTC) | Gate 1 closed by #218 (21 Nov); gates 2 and 3 open |
| 19 Nov | Reanalysis contract | Data model (`ai_history`, `ai_last_result`, `ai_requests`, input provenance), the reanalysis operation and the response with `latest_run` and `last_successful`, and a 30-case acceptance table. Revised after the PM decisions of 19 and 20 November and the reviews of Efe, Emirhan, Umut and Barkın; the PM finalized it on `47fb358`. | [#186](https://github.com/bufubro-1/HireTrack/pull/186), merged 21 Nov (`04eead1`) | Merged; Phase A implementation and acceptance pending |
| 19 Nov | Watchdog evidence with real processes | Two real processes and a real MongoDB: a hanging worker (sleeping call, interpreter-lock-holding work, stuck after the insert) is ended by SIGALRM after the lease, a second process reclaims the job under the same run, one result is published, the human state is unchanged. Review fixes: the scenario fails if the hang returns, the termination window is measured from the persisted claim, and the CI claim was corrected. The first CI run on Linux failed on a stderr check (`onnxruntime` writes a warning); the same run had passed the SIGALRM and marker assertions. | [#188](https://github.com/bufubro-1/HireTrack/pull/188), merged 19 Nov (`f200e7f`) | Merged |
| 19 Nov | Assessment inventory (KAA-05) | Read-only classification of stored assessments (referenced, in flight, recent, unknown, four orphan classes), 11 synthetic scenarios built through the real worker, a re-check before any action and fail-closed rules. After the reviews of Efe, Emirhan and Umut the keep set is the union over all applications, `ai_history` and `ai_last_result` are validated, a document whose age or current lease cannot be verified is held, and the report carries only validated identifiers. | [#187](https://github.com/bufubro-1/HireTrack/pull/187) | Open; waiting for Umut's re-review |
| 21 Nov | Reanalysis Phase A, slice 1 | Every published assessment records its input (`input` on the document, `resume.assessment_input` on the reference) in the fenced publication. | [#215](https://github.com/bufubro-1/HireTrack/pull/215) | Open; review requested from Emirhan |
| 21 Nov | Reanalysis Phase A, slice 2 | `POST /v1/applications/{id}/assessment/reanalysis`: recruiter only, a required `Idempotency-Key`, one atomic conditional admission with a durable audit intent, a 24-hour replay that does not depend on the display history, a 20-per-day limit, an active-state gate. | [#216](https://github.com/bufubro-1/HireTrack/pull/216), merged 21 Nov (`96a494c`) | Merged (the PM approved and merged it) |
| 21 Nov | Reanalysis Phase A, slice 3 | `latest_run` and `last_successful` in the assessment response with OpenAPI. After the PM's review the top level shows no content when the active run's input does not match its reference. A second finding (the status of a finished run whose document is missing or invalid) conflicts with 11 existing tests and was put to the PM as options A and B. | [#217](https://github.com/bufubro-1/HireTrack/pull/217) | Open; CHANGES_REQUESTED, decision pending |
| 21 Nov | Bounded live smoke harness | `tests/ai/live_smoke.py`: needs the recorded authorization URL and the key in the environment only; an offline gate (six kinds of 429 body and the default client's settings) must pass before any hosted request; discovery must return a JSON object named `models/<id>`; one Turkish and one English synthetic resume, at most 12 requests, a stop on the first 429; sanitized output only. | [#218](https://github.com/bufubro-1/HireTrack/pull/218), merged 21 Nov (`d45cb96`) | Merged; **no hosted request has been made** |
| 21 Nov | Status for the frontend | Phase A delivery state, the OpenAPI hand-off and the points the frontend client depends on, posted for Barkın. | [#92](https://github.com/bufubro-1/HireTrack/issues/92) | Posted |
| 19-21 Nov | Reviews | #177 (worker entrypoint; findings on 19 Nov, approved on `d224ea1` 21 Nov, merged), #184 and #209 (audit identity; #209 recorded as a comment), #210 (audit materializer, AI-producer side; approved), #214 (frontend history views; approved). Each states what was and was not run. | [#177](https://github.com/bufubro-1/HireTrack/pull/177), [#184](https://github.com/bufubro-1/HireTrack/pull/184), [#209](https://github.com/bufubro-1/HireTrack/pull/209), [#210](https://github.com/bufubro-1/HireTrack/pull/210), [#214](https://github.com/bufubro-1/HireTrack/pull/214) | Posted; #177, #184, #209, #210 and #214 are merged |
| 22 Nov | Free-tier Gemini key | Kaan reports having created a free-tier key in the project's Google AI Studio account (project `Default Gemini Project`, billing not set up, no other project used) and kept it out of the repository, the chat and the messages. Not verified from GitHub or from here; no key material was seen by the assistant. | [#99](https://github.com/bufubro-1/HireTrack/issues/99) | Reported by Kaan; Emirhan's confirmation pending |

## Test and review evidence

Commands run from `backend/` by the author's session on macOS aarch64 with CPython 3.12 (the earlier PRs also report Linux runs and CI). Mongomock or fake local servers unless stated. These are author-run results, not independent acceptance.

| Date | Command or check | Actual result | Limitation / open risk |
|---|---|---|---|
| 17 Nov | `python -m pytest tests/ai/test_gemini_budget.py -q` and `python -m pytest tests -q` (#166) | 54 passed; full suite 927 passed, 16 skipped; 14 of 14 mutations caught | The race test alone does not prove the lock (GIL); the lock is also tested directly |
| 17-19 Nov | #165, #167, #168 (as reported in the PR descriptions and their review records) | Transport and adapter 218 passed on Linux; watchdog and worker 114 passed; MongoDB builder 73 passed with 23 of 23 mutations caught | The real Gemini host and the real EC2/Atlas timing were not exercised |
| 19 Nov | `HIRETRACK_TEST_MONGO_URI=... python -m pytest tests/test_local_mongodb_watchdog.py -q` (#188) | 5 passed locally; CI `backend-mongodb` job passed on Ubuntu after the stderr fix | A local single-node MongoDB; no Atlas, no container restart policy |
| 21 Nov | `python -m pytest tests/ai/test_assessment_inventory.py -q` and `python -m pytest tests/ai -q` (#187 fixes) | 86 passed; 835 passed; 20 mutations of the new rules caught | Mongomock only; no real MongoDB or Atlas |
| 21 Nov | `python -m pytest tests/ai/test_input_provenance.py -q` and `python -m pytest tests -q` (#215) | 44 passed; 1470 passed, 35 skipped; 14 of 14 mutations caught | CI green on the head; not run against a real MongoDB |
| 21 Nov | `python -m pytest tests/requirements/test_del0304_reanalysis_admission.py -q` and `python -m pytest tests -q` (#216) | 61 passed; 1487 passed, 35 skipped; 35 of 35 mutations caught; a one-off check on a local MongoDB 7.0.48 with naive datetimes (admission, `$push` with `$slice`, replay, a stale snapshot) behaved as in mongomock | The one-off check is not a committed test |
| 21-22 Nov | `python -m pytest tests/requirements/test_del0304_assessment_history.py -q` and `python -m pytest tests -q` (#217) | 54 passed; 1692 passed, 35 skipped; 8 of 8 mutations of the active-input rule caught | #214's client was compared by hand, not run against this response |
| 21 Nov | `python -m pytest tests/ai/test_live_smoke.py -q` and `python -m pytest tests -q` (#218) | 55 passed; 1449 passed, 35 skipped; 15 of 15 mutations caught | No hosted request, with a real or a fake key, was made |

**NOT RUN:** any live Gemini request, model discovery on the real account, the worker against a hosted model, Atlas or `$vectorSearch`, the reanalysis operation on a real MongoDB as a committed opt-in test, the frontend client of #214 against a #217 response, and the CI jobs on the newest heads of #215 and #217 after later pushes.

## Carry-over work, blockers and decisions

| Topic | Owner | Next step / target date | Source or evidence |
|---|---|---|---|
| Live bounded smoke check (#99) | Kaan, Emirhan | Emirhan confirms the key, delivery channel, execution location, operator and outbound access in #99; both record a dated "authorized" comment; then Kaan runs the harness once. Not before the three PM gates. | PM decision of 19 Nov |
| Provider factory PR | Kaan | Update `feature/99-provider-factory` to `main` and open the PR; mention that `ProviderConfigurationError` messages are safe to log. | #99 settings decision |
| #217 top-level status of a finished run | Efe (decision), Kaan | Choose option A (existing top level, `latest_run` mirrors it) or B (the run's own status at both levels, which changes 11 existing tests). | #217 review of 21 Nov |
| #215 and #187 review | Emirhan; Umut | Independent re-review; #217 needs #215 on `main`. | #215, #187 |
| Reanalysis Phase A slice 4 | Kaan | Make the inventory know `ai_last_result` and the new `resume` fields and extend the audit materializer for the human `ai.reanalysis.requested` intent, after #187 and #210. | Contract sections 2.3, 3.5; cases 21 and 22 |
| Opt-in real-MongoDB tests for reanalysis | Kaan | Add them to the `backend-mongodb` job. | #216 evidence |
| Per-actor reanalysis quota | PM decision | A cross-application quota before live provider traffic under #99 and #98. | PM decision of 20 Nov |
| Phase B: embeddings and matching | Kaan, Emirhan | Gated on model access (#99), the reviewed Atlas index and runtime privileges. | Contract section 6 |
| Worker entrypoint follow-ups (#142) | Emirhan, Kaan | Exit 78 for a watchdog prerequisite error during an attempt; call `check_against(INITIAL_MVP_POLICY)` at start-up; the embedder decision; a worker-level backoff after a 429. Raised in the review of #177; none blocks it. | #177 review |
| Frontend delivery for the assessment history (#92) | Barkın | Integration against the #217 response once it is on `main`. | #92, #214 |

Items requiring shared approval stay in [`docs/decisions.md`](../../decisions.md).
Nobody else's work is recorded here as completed on their behalf: the merges, approvals and decisions above are the other owners' own.

## Dated corrections and additions

**22 November 2026.** These entries add to or correct the rows above; the rows themselves are kept as written.

| Topic | Correction or addition | Source or evidence |
|---|---|---|
| Ownership of #100 | On 21 November (20:51 UTC) the PM added `@OuzhanYldrtan` as co-assignee on #100 and handed over the remaining slices: the canonical audit materializer support for `ai.reanalysis.requested` (slice 4a), the retention inventory field-list alignment (slice 4b, after #187 and #215), Phase B semantic matching and the acceptance evidence for Phase A and B. Kaan keeps #186 and #216 (merged) and the close-out of #215 and #217. This supersedes the carry-over rows "Reanalysis Phase A slice 4" and "Phase B: embeddings and matching", whose owner is now `@OuzhanYldrtan` (with Emirhan for the Atlas index and privileges and Kaan for the model access under #99). Kaan confirmed receipt on #100 (reported by Kaan; not checked on GitHub when written). | [#100 handoff](https://github.com/bufubro-1/HireTrack/issues/100) |
| #217 | The PM approved #217 on `40ad2e0` on 21 November (22:02 UTC) and accepted option A for the top-level status of a finished run: the existing top-level behavior stays, `latest_run` mirrors it. The merge is held for the frontend hand-off review of `@magicontroll` and for #215. This supersedes the table row "CHANGES_REQUESTED, decision pending" and the carry-over row "#217 top-level status of a finished run". | [#217](https://github.com/bufubro-1/HireTrack/pull/217) |
| This report | PR #219 was merged on 21 November (22:03 UTC, `495de91`). | [#219](https://github.com/bufubro-1/HireTrack/pull/219) |
| Provider factory | The factory PR is open: head `10b7269`, CI green, review requested from `@Emoli22`. This supersedes "no PR yet". | [#220](https://github.com/bufubro-1/HireTrack/pull/220) |
| Opt-in real-MongoDB evidence for the reanalysis | Opened as #221 (head `14dbc1c`, CI green, review requested from `@umuterginkaya`). It supersedes "the reanalysis operation on a real MongoDB as a committed opt-in test" in the NOT RUN list once it is merged; until then it is open, not accepted. | [#221](https://github.com/bufubro-1/HireTrack/pull/221) |
| Worker entrypoint follow-ups | Posted on #142: a watchdog prerequisite error during an attempt should exit 78, the MongoDB timeout check is not called at start-up, the embedding stage never runs and there is no worker-level behavior after a 429. | [#142](https://github.com/bufubro-1/HireTrack/issues/142) |

| Date | Command or check | Actual result | Limitation / open risk |
|---|---|---|---|
| 22 Nov | `python -m pytest tests/ai/test_provider_factory.py -q` and `python -m pytest tests -q` (#220, `main` merged in) | 49 passed; 1643 passed, 35 skipped; 15 of 16 mutations caught (the survivor is equivalent: `SecretStr` already masks the key) | No hosted request; the factory was not run inside a worker |
| 22 Nov | `HIRETRACK_TEST_MONGO_URI=... python -m pytest tests/test_local_mongodb_reanalysis.py -q` (#221) | 13 passed, six consecutive runs; without the variable 1 passed and 12 skipped; 9 of 9 mutations of `app/reanalysis.py` caught against the real server | A local single-node MongoDB 7.0.48 on loopback; no Atlas, no EC2 timing. The CI result of the real-MongoDB job on this head was read as a job status, not test by test |

## End-of-week PR and main merge

**PR:** this report's PR (open at the time of writing).<br/>
**Human review and checks:** pending.<br/>
**Commit merged to main:** not merged yet.

**22 November 2026 addition:** the PR of this report, [#219](https://github.com/bufubro-1/HireTrack/pull/219), was merged on 21 November at 22:03 UTC (`495de91`). The correction above is in its own PR.
