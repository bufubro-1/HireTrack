# HireTrack — Individual contribution report

**Barkın Yılmaz (`@magicontroll`) · Frontend Engineer**

CMPE 331 teaching assistant meeting · Status as of 18 November 2026

I designed the candidate, recruitment, and interviewer screens and connected them to the HireTrack API. My work focused on making session expiry, authorization failures, and incomplete or uncertain results visible to users. Hiring decisions remain with authorized staff.

## Work completed

| Area | My contribution | Evidence |
| --- | --- | --- |
| Frontend design and demo | Built a 15-screen prototype and its UI specification. Implemented shared React screens, navigation, and loading, empty, and error states for the three personas. | [Week 2](WEEK_02_BARKIN.md), [Week 3](WEEK_03_REPORT.md), [UI specification](../../frontend/UI_SPEC_LITE.md) |
| Staff sign-in and requisitions | Connected staff sign-in, session expiry and role-aware navigation. Integrated requisition listing, draft creation, and publishing with the live API. | [#30](https://github.com/bufubro-1/HireTrack/issues/30), [merged PR #51](https://github.com/bufubro-1/HireTrack/pull/51) |
| Candidate application and PDF recovery | Connected application submission, signed PDF upload, and completion. Preserved the existing application when a target expired, a PUT response was lost, or the candidate replaced a rejected PDF. Kept upload credentials in memory. | [merged PR #56](https://github.com/bufubro-1/HireTrack/pull/56), [#91](https://github.com/bufubro-1/HireTrack/issues/91) |
| Recruiter application list and assessment | Connected server-side filters and cursor pagination, kept successful pages visible when a later request failed, and separated assessment retry from application detail. Fixed closed-requisition titles for hiring managers and validated detail responses before rendering. Displayed AI scores only for completed assessments with visible advisory labeling. | [merged PR #63](https://github.com/bufubro-1/HireTrack/pull/63), [#92](https://github.com/bufubro-1/HireTrack/issues/92), [Week 7](WEEK_07_REPORT.md) |
| Candidate status and administration | Built the code request, exchange, and candidate-safe status screens. Connected administrator account creation, role updates, and permission refresh. Verified both flows locally in a browser against FastAPI. The administrator frontend task is closed. | [merged PR #117](https://github.com/bufubro-1/HireTrack/pull/117), [merged PR #118](https://github.com/bufubro-1/HireTrack/pull/118), [#96 verification and closure](https://github.com/bufubro-1/HireTrack/issues/96#issuecomment-6978236636) |
| Human workflow and scorecards | Connected human pipeline transitions, hiring manager and interviewer assignments, and versioned scorecard draft, submission, review, and reopening. Updated the branch after review to preserve identical requests after lost responses, enforce interviewer assignment scope, and use server-provided transition permission. This work is submitted for re-review. | [#93](https://github.com/bufubro-1/HireTrack/issues/93), [#94](https://github.com/bufubro-1/HireTrack/issues/94), [open PR #111](https://github.com/bufubro-1/HireTrack/pull/111) |

**Verification.** On Windows, #111 at `cce0e2b` passed 144 frontend tests with Vitest and jsdom and 153 selected backend tests with FastAPI TestClient and synthetic `mongomock` data. GitHub CI passed the frontend test, lint and build job and the selected backend checks on that commit. For #95 and #96, the separate browser run used the frontend and FastAPI from `main` at `5cde0a1`, a loopback HTTP API, synthetic storage, and an in-memory code sender. A used code was rejected, cross-application reads were denied, and role changes survived a fresh directory read. The browser run did not test actual email delivery, real MongoDB, or a hosted release. [#111 CI](https://github.com/bufubro-1/HireTrack/actions/runs/44298956125) · [#96 verification record](https://github.com/bufubro-1/HireTrack/issues/96#issuecomment-6978236636)

## Remaining work

| Responsibility | Next action and dependency | Tracking |
| --- | --- | --- |
| Workflow and scorecards | Address re-review, preserve published weekly evidence, and agree with Efe and Oğuzhan on the shared application-assignment contract before integrating the two branches. Verify scoped browser journeys on the reviewed revision. | [PR #111](https://github.com/bufubro-1/HireTrack/pull/111), [PR #178](https://github.com/bufubro-1/HireTrack/pull/178) |
| Assessment history | Agree with Kaan and Efe on the response for the latest run and the dated last successful published result, then connect the UI without displaying an older result as current. | [#92](https://github.com/bufubro-1/HireTrack/issues/92), [#100](https://github.com/bufubro-1/HireTrack/issues/100) |
| Hosted browser verification | Work with Umut and Emirhan on the PDF upload and recovery, candidate email code, administration, and human workflow journeys once a trusted HTTPS environment and a pinned release are available. The hosted validation date is not confirmed. | [#91](https://github.com/bufubro-1/HireTrack/issues/91), [#95](https://github.com/bufubro-1/HireTrack/issues/95), [#106](https://github.com/bufubro-1/HireTrack/issues/106) |

Codex assisted with drafting, implementation, and regression checks. The linked PRs record human review and the scope of each result.
