# Test-Driven Development (TDD) Evidence

Course testing deliverable [#76](https://github.com/bufubro-1/HireTrack/issues/76) · Project review checklist [#213](https://github.com/bufubro-1/HireTrack/issues/213) (Section D — TDD evidence) · Pinned baseline [`e701465`](https://github.com/bufubro-1/HireTrack/commit/e701465d33033f7564b899fa29692e8617a60560).

## 1. TDD Policy and Course Alignment

The [CMPE331 syllabus](../../CMPE331/syllabus.md) requires *"a considerable amount of Test Driven Development usage: in minimum you should turn in some functional tests together with your requirements specifications."* HireTrack also codified test-first development as an engineering workflow requirement in [`AGENTS.md` §11](../../../AGENTS.md) (*"For behavior changes, use test-first development; for defects, use systematic debugging before proposing fixes"*).

HireTrack's TDD practice is documented across two verifiable layers in Git and GitHub history:
1. **Requirements-first acceptance & BDD Red-to-Green lifecycle (Weeks 1–8):** Failing use-case acceptance tests and Gherkin BDD scenarios were committed weeks before application routes existed and progressively turned green as each vertical slice shipped.
2. **Feature & defect Red-Green-Refactor PR cycles (Weeks 6–8):** Individual feature and bug-fix PRs across backend, AI worker, frontend, and security recorded failing tests first, followed by minimal implementations and regression/mutation checks.

---

## 2. Requirements-First Acceptance & BDD Progression (Red → Green)

| Date | Commit | Artifact / Milestone | TDD Role |
|---|---|---|---|
| 2026-10-06 | [`2cf631b`](https://github.com/bufubro-1/HireTrack/commit/2cf631b) | `test: add failing use case acceptance tests` (`backend/tests/requirements/`) | **RED:** Authored executable failing use-case acceptance tests alongside the Requirements Definition Report before backend implementation began. |
| 2026-10-14 | [`4455f14`](https://github.com/bufubro-1/HireTrack/commit/4455f14) | `test: add Week 2 BDD scenarios and QA traceability` (`backend/tests/bdd/features/`) | **RED:** Added Gherkin BDD specifications for UC-01 through UC-08 during Requirements Analysis prior to route/service implementation. |
| 2026-10-16 | [`9c8d47e`](https://github.com/bufubro-1/HireTrack/commit/9c8d47e) | `test: add reusable QA fixtures and OpenAPI schema validation` | **RED/Contract:** Locked synthetic fixtures and OpenAPI schema validation before API handlers existed. |
| 2026-10-31 | [`45c4134`](https://github.com/bufubro-1/HireTrack/commit/45c4134) | `feat: add authenticated requisition slice` | **GREEN (Slice 1):** Implemented JWT auth and job requisition endpoints, passing UC-01 and NFR-03 tests. |
| 2026-11-08 | [`19d3ee7`](https://github.com/bufubro-1/HireTrack/commit/19d3ee7), [`aa0401a`](https://github.com/bufubro-1/HireTrack/commit/aa0401a) | Application intake, verified PDF resume upload, advisory assessment, and human workflow APIs | **GREEN (Slices 2–4):** Turned UC-02 through UC-06 automated requirements tests green. |
| 2026-11-11 | [`922ad05`](https://github.com/bufubro-1/HireTrack/commit/922ad05) | `test(qa): implement UC07 role management BDD scenarios` | **RED → GREEN:** Added executable UC-07 admin/RBAC BDD scenarios alongside admin user/role APIs. |
| 2026-11-21 | [`26f7026`](https://github.com/bufubro-1/HireTrack/pull/206) | PR [#206](https://github.com/bufubro-1/HireTrack/pull/206) — Activate UC-08 notification confidentiality & retry BDD scenarios | **GREEN (Full BDD):** All **55/55 Behave scenarios (204/204 steps)** passing across UC-01 through UC-08. |

---

## 3. Verifiable Feature & Bug-Fix Red-Green-Refactor PR Trail

Every PR below explicitly documented its failing-before-fix (Red) verification and post-implementation (Green) test suite in its PR record or review history:

| PR | Merge Commit | Date | Contributor | Domain | Recorded Red → Green Evidence |
|---|---|---|---|---|---|
| [#185](https://github.com/bufubro-1/HireTrack/pull/185) | [`a7b61aa`](https://github.com/bufubro-1/HireTrack/commit/a7b61aa) | 2026-11-19 | `kaant7` | AI Worker / S3 | Pinned exact-version S3 read contract with failing tests before fixing the worker never to query an unrecorded object version. |
| [#194](https://github.com/bufubro-1/HireTrack/pull/194) | [`2beed3f`](https://github.com/bufubro-1/HireTrack/commit/2beed3f) | 2026-11-19 | `magicontroll` | Frontend | Wrote failing Vitest cases reproducing terminal resume-upload retries before implementing retry termination. |
| [#214](https://github.com/bufubro-1/HireTrack/pull/214) | [`1e7a5b5`](https://github.com/bufubro-1/HireTrack/commit/1e7a5b5) | 2026-11-21 | `magicontroll` | Frontend | Authored failing contract/UI tests for dated assessment history views (`latest_run` / `last_successful`) before implementing client views. |
| [#215](https://github.com/bufubro-1/HireTrack/pull/215) | [`ff94e03`](https://github.com/bufubro-1/HireTrack/commit/ff94e03) | 2026-11-22 | `kaant7` | AI / Backend | Test-first provenance tracking recording exact input references on every published assessment document. |
| [#216](https://github.com/bufubro-1/HireTrack/pull/216) | [`96a494c`](https://github.com/bufubro-1/HireTrack/commit/96a494c) | 2026-11-21 | `kaant7` | AI / Backend | Test-first atomic idempotent reanalysis admission (`POST /v1/applications/{id}/assessment/reanalysis`). |
| [#218](https://github.com/bufubro-1/HireTrack/pull/218) | [`d45cb96`](https://github.com/bufubro-1/HireTrack/commit/d45cb96) | 2026-11-21 | `kaant7` | AI / QA | Built bounded live Gemini smoke harness with an offline HTTP 429 stop-gate verified test-first. |
| [#224](https://github.com/bufubro-1/HireTrack/pull/224) | [`a7ec703`](https://github.com/bufubro-1/HireTrack/commit/a7ec703) | 2026-11-23 | `bufubro-1` | Backend / Audit | Added failing authorization, scope, and fail-closed `503` tests for `GET /v1/applications/{id}/audit-records` before implementing the route. |
| [#226](https://github.com/bufubro-1/HireTrack/pull/226) | [`3b9a6ab`](https://github.com/bufubro-1/HireTrack/commit/3b9a6ab) | 2026-11-23 | `OuzhanYldrtan` | Backend / Audit | Integration test first failed because the original canonical audit materializer rejected `ai.reanalysis.requested`; passed after materializer update (137 focused tests). |
| [#217](https://github.com/bufubro-1/HireTrack/pull/217) | [`23f7374`](https://github.com/bufubro-1/HireTrack/commit/23f7374) | 2026-11-24 | `kaant7` | AI / Backend | 21 new or strengthened test cases verified failing before implementing unverified-input suppression (`active_input_unverified`), plus 8 behavioral mutations confirmed caught. |
| [#235](https://github.com/bufubro-1/HireTrack/pull/235) | [`e701465`](https://github.com/bufubro-1/HireTrack/commit/e701465) | 2026-11-24 | `bufubro-1` | Security / Auth | Wrote 2 failing unit/API tests (`test_recruitment_read.py`, 2 failed / 12 passed in Red run) asserting absence of static `_DUMMY_HASH` and runtime dummy bcrypt verification across unknown, malformed, missing, and inactive paths; turned green (15/15) by replacing static literal with `@lru_cache` runtime generator (`python:S6437` fix), alongside OWASP API Top 10 negative security tests (19/19). |

---

## 4. Reproducible Verification Scope

- All TDD evidence above is backed by immutable Git history and GitHub PR records; no retrospective test-first claims were invented for legacy exploratory work where tests followed code.
- Current test counts at pinned baseline `e701465` are tracked in [Code Coverage and Execution Evidence](../coverage/CODE_COVERAGE.md) and mapped to UC-01–UC-08 / FR-01–FR-18 / NFR-01–NFR-09 in the [Traceability Matrix](../coverage/TRACEABILITY_MATRIX.md).
