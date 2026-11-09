# Barkın — Week 4 frontend report

Owner: Barkın Yılmaz. Period: 26 October–1 November 2026. Actual plan/start: 1 November 2026.

## Plan before implementation

Task: W4-03 / [Issue #30](https://github.com/bufubro-1/HireTrack/issues/30). Sources: [weekly plan](../weekly_plan/WEEK_04_PLAN.md), [backlog](../backlog/WEEK_04_BACKLOG.md), [personnel plan](../../PERSONEL_PLAN.md), [OpenAPI](../../../api/openapi.yaml), [UI specification](../../frontend/UI_SPEC_LITE.md), [syllabus](../../CMPE331/syllabus.md), [decisions](../../decisions.md).

Baseline: clean personal branch and local main synchronized to `57c334d`; task branch `feature/30-frontend-auth-requisitions` created from verified origin/main on 1 November. Earlier 44-test regression passed during synchronization. Repository GitHub Flow differs from the supplied personal-branch guide; user explicitly authorized the proposed task branch. No existing branches are deleted or migrated.

| Work | Planned output | Acceptance/check |
|---|---|---|
| API readiness review | Inspect draft PR #35 `45c4134` without merging or approving | Record frontend boundary and unverified integration |
| Protected requisitions | List, create draft and publish using existing shared form; EN/TR states | Success, empty, retry, 401 logout, 403 denial, 422 validation, pagination tests |
| Session and request lifetime | Abort on leaving; prevent stale sessions from completing UI actions | Expiry/denial and cancellation tests; no token storage |
| Evidence | Actual tests/lint/build and integration limitations | Existing 44 regressions retained; human review pending |

## Dated progress

1 November: PR #35 is open/draft and overlaps Issue #30 with an initial inline UI. Frontend review found missing 401 session invalidation, undifferentiated mutation errors and no mutation cancellation. This increment uses the existing shared job form instead. Backend PR remains unchanged; integration/conflict reconciliation is needed before merging either overlapping Staff change. No backend review approval is claimed.

## Checks and acceptance

1 November, final local checks: `pnpm test` **56/56 PASS across 8 files** (44 existing + 11 live-flow + 1 mockup state test); `pnpm lint` **PASS**; `pnpm build` **PASS** (TypeScript + Vite); `git diff --check` **PASS**. One test invocation from the repository root found no package manifest; rerunning from `frontend/` passed. No dependency installation or version change.

The 11 new tests cover token-authenticated pagination, revoked-session 401 logout, local manager denial and server 403, Turkish error/retry/empty states, create/reset without browser storage, 422 field retention, publish/refetch, mutation cancellation on navigation, repeated cursor rejection, live-mode login and rejected-password clearing. Axios responses are synthetic; these are frontend contract tests, not server integration evidence.

Implementation: `frontend/src/requisitions.ts` isolates authenticated API calls, memory-session checks and error categories. `LiveRequisitions.tsx` implements protected list/create/publish screens; `JobManagement.tsx` shares existing field validation and accessible form rendering. `Staff.tsx` routes live sessions to these screens and retains pending messages for unimplemented candidate/staff features. 403 removes mutation controls. No edit/close API action is exposed because the draft backend slice does not implement those endpoints. Unknown network outcomes prompt list inspection before retry; no automatic mutation retries.

No live API, MongoDB, live-mode browser integration, staging, deployment or end-to-end acceptance is claimed. Backend main currently exposes health/system routes, not the required auth/requisition endpoints. Login and server errors expose no raw API payloads. Tokens remain in memory; mutation requests are aborted when leaving and stale-session responses are discarded. Aborting a request does not prove that the server rolled back a mutation.

### Focused PR #35 frontend review (not approval)

At `45c4134`, P2 findings in `frontend/src/Staff.tsx`: list failure handling retains revoked credentials on 401, and create/publish use uncancelled requests plus one generic mutation error. Impact: a revoked session remains displayed until its local expiry; navigation can leave mutation outcomes unclear; 403/422 cannot be distinguished. Missing verification: 401 revocation, mutation cancellation, denied/invalid publication paths. This local frontend increment addresses these UI issues; PR #35 remains unchanged and needs reconciliation with Efe. Backend/security review is outside this focused review.

## Dependencies and handoff

- Efe/Umut: reviewed W4-01 response contract and server authorization; PR #35 remains draft.
- Efe/Emirhan: login rate limits, provisioning, password byte-limit compatibility and staging gates remain open.
- Efe/Oğuzhan: manager resource-scope decision remains open; live requisition mutations are limited to recruiter/administrator in this increment, consistent with the draft backend. No hiring decisions.
- Human review and Project linkage with Emirhan pending. No external message, Project update or PR approval sent.
- PR/main: [PR #51](https://github.com/bufubro-1/HireTrack/pull/51) opened on 1 November after explicit user authorization for commit/push/PR and review handoff. Main not merged.

## Final local design checks — 1 November

Mockup login and requisition selectors now illustrate authentication errors/expiry and draft/publication outcomes. UI Spec Lite updated in its original seven-section screen structure; future product designs remain identified as proposals. Added a regression for these states. Publication follows draft saving; prototype actions never send or persist data.

Browser review: English mockup requisition form checked at desktop/default layout and 390px; Turkish React demo job-management view checked at 390px. Found and fixed mockup grid-item intrinsic-width overflow: before document scroll width 580px at viewport 390px, after 375px (vertical scrollbar excluded). Desktop layout screenshot inspected after viewport reset. These checks do not establish visual coverage of live API-only screens; that remains part of backend integration acceptance. Temporary viewport override reset.

Final verification caught unsupported `exact` options in two Testing Library login queries; corrected and rebuilt successfully, then reran all 56 tests. This is an example of type checking catching an AI-generated test error.

### Remaining handoff

**1 November handoff update:** [FRONTEND_HANDOFF.md](../../frontend/FRONTEND_HANDOFF.md) records owner, technology/routes, default demo/live distinction, current branch/PRs, test evidence and explicit continuation gates. [Draft PDF](../../../output/pdf/UI_SPEC_LITE.pdf) exported from current Markdown: 16 pages (metadata + 15 screens), all screens retain the seven required sections. Generated with `python frontend/scripts/export_ui_spec.py`; rendered all 16 pages with PDFium and visually inspected both contact sheets. PDF text check found all 15 Purpose sections. No external course submission, teacher acceptance or final live-design approval claimed.

GitHub recheck on 1 November: #51 at `4731434` is open/non-draft with no submitted human reviews; #35 at `45c4134` is open/draft with no submitted reviews. [CI run 41340797759](https://github.com/bufubro-1/HireTrack/actions/runs/41340797759) passed both frontend and backend-foundation checks at `4731434`. No review feedback exists to address yet. Backend PR is not merged and no account/environment was supplied for approved real-API testing; live end-to-end acceptance remains blocked on that dependency. Documentation-only handoff update follows on the same task branch, without main merge.

1. Completed with user authorization on 1 November: implementation commit `b15be0b` pushed to `feature/30-frontend-auth-requisitions`; PR #51 opened into main. Review requested successfully from Efe (`bufubro-1`) and Umut (`umuterginkaya`). Review requests are not approvals; CI at final head remains to be checked. Project not updated.
2. Efe and Barkın reconcile overlapping Staff routes in PR #35: retain this extracted LiveRequisitions/requisitions client/shared JobForm, remove the inline LiveRequisitions proposed by #35. Backend/CI changes are not included here and remain with Efe. Do not merge both inline and extracted implementations blindly.
3. Run approved backend with synthetic staff account and test data, then validate login → draft → publish → public listing, revocation/expiry and denied roles with Umut; review live UI in EN/TR and narrow/desktop sizes. No actual credential or data should be added to this report.
4. Independent human review, CI at the final combined head and Emirhan's Project/staging evidence are required before formal closure. No automatic merge or review approval.
