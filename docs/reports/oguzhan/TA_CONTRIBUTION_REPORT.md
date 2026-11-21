# HireTrack — Individual contribution report

**Oğuzhan Yıldırtan (`@OuzhanYldrtan`) · Workflow Engineer**

CMPE 331 teaching assistant meeting · 18 November 2026

My work focused on how applications move through the hiring pipeline, which users can take each action, and what the system records after a decision. The project gives hiring authority to authorized staff and uses AI assessments and interview scorecards as advisory inputs. [Project charter](../../CMPE331/CHARTER.md)

## Work completed

| Area | My contribution and evidence |
| --- | --- |
| Workflow requirements and acceptance criteria | I documented the five application states and the workflow event inventory. I recorded acceptance of the six allowed transitions and wrote the Week 3 transition contract with actor and application scope, 25 state pairs (six allowed, 19 denied), and seven synthetic acceptance examples. [Initial workflow analysis](https://github.com/bufubro-1/HireTrack/commit/02ce3fd23f213aaf72d73f30458727c3c0c696b1) · [PR #20](https://github.com/bufubro-1/HireTrack/pull/20) · [PR #25](https://github.com/bufubro-1/HireTrack/pull/25) |
| Workflow and scorecard review | I reviewed transition permissions, assessment visibility, scorecard version history, and whether submitting a scorecard leaves application state unchanged. The Week 6 report is merged. I recorded the Week 7 findings and frontend dependencies in PR #169, which remains open. The 16 November local run on `c6446ab` passed 95 synthetic API tests with FastAPI TestClient and mongomock. [PR #113](https://github.com/bufubro-1/HireTrack/pull/113) · [PR #169](https://github.com/bufubro-1/HireTrack/pull/169) |
| Interviewer queue | I implemented the proposed server-side `scope=assigned` option for the application list, updated OpenAPI, and added regression tests. The scope covers both interviewer-only and recruiter/interviewer accounts and rechecks current assignments on each page. Local synthetic checks on PR head `f2d957e` passed 283 tests. Three tests requiring an isolated real MongoDB were skipped. GitHub Actions backend and frontend checks passed. [Issue #173](https://github.com/bufubro-1/HireTrack/issues/173) · [PR #178](https://github.com/bufubro-1/HireTrack/pull/178) · [CI run](https://github.com/bufubro-1/HireTrack/actions/runs/44297832474) |
| Audit and notification intents | I verified that an authorized human transition stores the new state, an audit intent, and one pending notification in the same write. Replay and denied or competing attempts produced no extra intents. Scorecard submission and the AI worker left the human transition history and notification intents unchanged. I published a sanitized example and reproducible evidence from 146 local synthetic tests on `5cde0a1`, using mongomock and a stub for candidate access code delivery. [Issue #174 evidence](https://github.com/bufubro-1/HireTrack/issues/174#issuecomment-6977596732) |

## Remaining work

- **Interviewer integration.** Confirm the list contract with Efe and Barkın in PR #178 and verify the queue against the integrated API. The current UI also sends the assigned scope on application detail and scorecard reads. Confirm the contract for those two calls with the API owner before treating the complete screen as verified. Share the reviewed revision with Umut for independent acceptance. [PR #178](https://github.com/bufubro-1/HireTrack/pull/178) · [Frontend PR #111](https://github.com/bufubro-1/HireTrack/pull/111) · [QA #105](https://github.com/bufubro-1/HireTrack/issues/105)
- **Week 7 handoff.** Follow up on the remaining review of PR #169 and keep browser and AWS acceptance evidence tied to the revision actually tested. [PR #169](https://github.com/bufubro-1/HireTrack/pull/169)
- **Audit and notification handoff.** Confirm with Efe whether downstream consumers need a direct decision reference on the notification intent. Efe owns downstream materialization and delivery, Emirhan reviews runtime and security, and Umut owns independent acceptance. [Audit #89](https://github.com/bufubro-1/HireTrack/issues/89) · [Delivery #90](https://github.com/bufubro-1/HireTrack/issues/90) · [Issue #174](https://github.com/bufubro-1/HireTrack/issues/174)

## AI assistance

I used Codex to assist with drafting, implementation, and test evidence. The linked records identify the reviewed revisions, test environments, and pending acceptance.
