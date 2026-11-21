# HireTrack — Week 4 PM Team Plan

**Period:** October 26–November 1, 2026<br/>
**Coordination owner:** Efe Emin Uzundemir<br/>
**Baseline:** [personnel plan](../../PERSONEL_PLAN.md), [Week 3 closure](../closure/WEEK_03_CLOSURE_2026-10-25.md), [decision queue](../../decisions.md), [PERT](../../CMPE331/pert_chart.plantuml), and [Gantt](../../CMPE331/gantt_chart.plantuml)<br/>
**Delivery:** Planned on the integration branch; **awaiting promotion to main**. This plan is not an individual weekly report or completion statement for other members.

> **November 6, 2026 — dated AWS-DOC-01 addendum:** The goals, efforts, and
> statuses below are a historical record of the October 26–November 1 plan. The
> new cloud target is AWS, with service selection open. Current technical gates
> for W4-06 / Issue #26 and DEP-01 are tracked in the
> [AWS transition record](../../architecture/AWS_TRANSITION.md). Earlier GCP
> acceptance statements do not constitute AWS acceptance; effort/schedule impact
> will be re-measured. This addendum does not close tasks or rewrite historical
> statuses.

## Weekly Objective and Delivery Gates

Week 4 initiates the auth/RBAC and requisition foundation of the Core ATS. Open human decisions, audit safety carried over from PR #23, and Project access are addressed first. Live frontend/QA acceptance does not occur before the initial API contract and authorization rejections are finalized. Staging acceptance relies on API, Secret Manager/Atlas, and Firebase evidence from the same commit. Architecture, interface, and decision evidence is accumulated for the November 15 design report; PDF conversion and Learn submission remain with the human owner.

| Priority / Task | Single Owner and November 1 Output | Acceptance Gate | Effort Estimate |
|---|---|---|---|
| P0 [W4-01](https://github.com/bufubro-1/HireTrack/issues/31) | **Efe:** JWT/password hashing, role-resource access control, user/requisition APIs, and PM decision/review coordination | 401/403/422 and success API tests aligned with OpenAPI; human review. W2-D01/R08 resource scope decision is recorded. | 18 h |
| P0 [W4-02](https://github.com/bufubro-1/HireTrack/issues/29) | **Oğuzhan:** contract reconciling the six human transitions with auth/requisition scope; assignment and notification decision tracking | Efe/QA review, rejection matrix, and AI decision boundary; no implementation assumptions are made while W2-O02/R-04 remain open. | 15 h |
| P1 [W4-03](https://github.com/bufubro-1/HireTrack/issues/30) | **Barkın:** login, role screens, and requisition creation/publishing flow | Success, session expiry, authorization denial, empty/error, and published states are tested; live integration is accepted only against the working W4-01 API. | 17 h |
| P1 [W4-04](https://github.com/bufubro-1/HireTrack/issues/27) | **Kaan:** AI stage/job record and error states | Elimination of the free-text audit risk on top of the PR #23 integration baseline; synthetic error/retry, version, and reference audit tests plus human review of this work. | 15 h |
| P1 [W4-05](https://github.com/bufubro-1/HireTrack/issues/28) | **Umut:** auth/RBAC and requisition API acceptance tests, QA-W2-001 re-check | 401/403/422 and authorized responses against real endpoints; full pytest/Behave FAIL/PENDING/undefined counts are reported transparently. | 17 h |
| P0 [W4-06](https://github.com/bufubro-1/HireTrack/issues/26) | **Emirhan:** Cloud Run API, Firebase staging, Atlas secret/Project evidence | SHA-tagged deploy, least-privilege IAM, connected `ok/connected` health; Project item or access blocker. | 17 h |

These efforts include testing, review, and coordination, within the 15–20 hour per-person limit. Until net capacity is confirmed, any portion above 15 hours is a at-risk estimate. If actual effort exceeds the limit at the mid-week check, the PM resolves a scope/date adjustment with dependency impact; core objectives are not silently dropped.

## Dependency and Work Sequence

1. **October 26–27:** PR #23 `80c040f` was merged into the integration branch only as `751b456` on October 25 under the PM's PR-specific human review waiver; AI CI passed. The remaining free-text audit finding is resolved in W4-04 and submitted for its own human review. Decision owners for W2-D01/R08, W2-O02, W2-D02/D03, R-02, and R-04 record their dated positions. Project #2 access is verified by Emirhan.
2. **October 27–29:** Efe implements auth/RBAC–requisition endpoints with OpenAPI and resource scope; Oğuzhan binds the transition/assignment contract to this authorization foundation. Umut executes acceptance tests against the running API. A 404 does not count as an expected 401/403.
3. **October 29–November 1:** Barkın connects the login and requisition flow once the API is ready; Kaan verifies the synthetic AI job record/error task; Emirhan proves Cloud Run/Firebase staging, Secret Manager, and Atlas connectivity for the same commit. Live data or secrets never enter the repository or reports.
4. **November 1 check:** PR review, test, decision, Project, and staging evidence are evaluated for all six owners. Ready work is collected on the `docs/weekly-pm-control` integration branch; final promotion to `main` requires a separate explicit approval from the PM.

The critical path is the `A → B → C → D → F → H → I` line in PERT. To transition into the November 2 AI/PDF work, the interim delivery of package D's application contract is checked; if absent, dependencies and schedule are re-presented to the PM. The [backlog](../backlog/WEEK_04_BACKLOG.md) carries the test, carry-over, and GitHub records for the same task IDs.
