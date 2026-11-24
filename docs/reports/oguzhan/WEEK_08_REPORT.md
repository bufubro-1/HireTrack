# Oğuzhan Yıldırtan — Week 8 work report

**Owner** Oğuzhan Yıldırtan

**Period** 23–29 November 2026

**Initial plan and update** 23 November 2026

The work starts from verified `main` `ff94e0396325e191cd720dbab91e8c756c4960dc` in an isolated checkout. Efe's handoff assigns audit materialization, retention verification, offline semantic matching and the workflow side of acceptance under #100. [Handoff #100](https://github.com/bufubro-1/HireTrack/issues/100#issuecomment-7069055186)

## Plan and progress

| Work | Result or next checkpoint |
| --- | --- |
| Phase A audit, slice 4a | Accept the approved human reanalysis intent in the canonical materializer. Preserve its BSON event ID, validated run ID and replay comparison. Checkpoint reached on 23 November. [Review #226](https://github.com/bufubro-1/HireTrack/pull/226) |
| Phase A inventory, slice 4b | PR #187 head `2df187f` already recognizes the Phase A fields. Prepared tests on a local combination with #215 for the history limit and last published result. Target publication after #187 merges and the combined test is rerun on the published base. |
| Phase B offline matching | Offline checkpoint reached on 23 November. Reduced-dimension normalization, embedding metadata, caller and job scope, and unavailable states are in [review #227](https://github.com/bufubro-1/HireTrack/pull/227). The live path depends on the accepted embedding-model access and reviewed Atlas index and permissions. |
| Cloud QA handoff | Confirmed expected human transitions, assigned interviewer access and scorecard outcomes in PR #223. Umut records actual outcomes in #106 after the authorized run. [Review](https://github.com/bufubro-1/HireTrack/pull/223#pullrequestreview-6018308264) |

## Verification

| Check | Actual result |
| --- | --- |
| Focused pytest for audit materialization, reanalysis admission and schema validation | 137 passed, including a real route request and replay followed by two materialization passes. The new integration test first failed because the original materializer rejected the event. |
| Full backend pytest from `backend/` | `python -m pytest tests -q -rs --tb=short -p no:cacheprovider` returned 1,705 passed and 42 opt-in skips in the temporary Python 3.12 environment. The initial restricted run could not bind the loopback listeners used by local server doubles. The run that permitted those listeners passed. |
| Compatibility with open audit-read PR #224 | Overlapping files merged cleanly in a temporary combined checkout. Targeted tests returned 123 passed. |
| Inventory pytest on local `main` and #187 overlay | `python -m pytest tests/ai/test_assessment_inventory.py -q -rs --tb=short -p no:cacheprovider` returned 123 passed. Removing protection via `ai_last_result` caused both new eviction cases to fail as intended. The upstream code was restored. |
| Offline matching in the separate #227 branch | 180 focused tests and 1,748 full backend tests passed, with 42 opt-in skips. Synthetic vectors and mocked provider responses exercised normalization, private document shape, job and caller scope, and unavailable states. |
| Workflow demo preparation | `python -m pytest tests/test_application_workflow.py tests/requirements/test_uc04_pipeline.py tests/requirements/test_uc05_scorecards.py -q --tb=short -p no:cacheprovider` returned 99 passed. These are local API checks. |
| Repository Ruff selection and Git whitespace check | Passed for the audit change. |

## 24 November update — inventory retention

After [#187](https://github.com/bufubro-1/HireTrack/pull/187), [#215](https://github.com/bufubro-1/HireTrack/pull/215) and [#217](https://github.com/bufubro-1/HireTrack/pull/217) merged, `main` `657b115` already recognized the Phase A inventory fields and exposed `last_successful`. The regression cases for [#100](https://github.com/bufubro-1/HireTrack/issues/100) admit 21 reanalyses through the API over 42 hours of synthetic time and close each run as failed in the fixture. The last published result stays available and referenced after its history entry is evicted. When two results were published, the earlier result becomes `orphan_replaced_run` after eviction. The tests compare the full inventory with the per-assessment recheck. Case 22 field compatibility is covered by the inventory suite merged in #187.

From `backend/`, `python -m pytest tests/ai/test_assessment_inventory.py tests/requirements/test_del0304_reanalysis_admission.py tests/requirements/test_del0304_assessment_history.py -q -rs --tb=short -p no:cacheprovider` returned 239 passed. With `ai_last_result` protection temporarily removed from the inventory, both new cases failed at the expected `referenced` assertion. Both passed after restoration. `python -m ruff check --select E9,F63,F7,F82 app tests` and `git diff --check` passed. The local checks used Python 3.13 and synthetic data. Independent acceptance remains pending.

## Workflow demo scenario

1. Open an existing synthetic application. As the recruiter, move it from `Applied` through `Screened` to `Technical Interview`. Show the change in the application and the recorded transition. A queued notification, when visible on the demo release, is evidence of an event awaiting dispatch.
2. Assign a synthetic interviewer. Use the assigned account to enter ratings and a written rationale, submit the scorecard, then verify the submission is read-only and the application is still in `Technical Interview`.
3. As the recruiter, open the advisory assessment and explain any uncertainty or unavailable result. When the demo release includes #226, use the approved synthetic fixture to show the same reanalysis request replayed with one run ID and one canonical audit record. Check that the application status, transition history, and status notifications stay the same during reanalysis.
4. Have the recruiter choose whether to move the application to `Offer` or `Rejected`. Record the release SHA and actual outcomes in #106 after the authorized run. Live semantic matching requires the approvals and verification recorded in #100.

All data and identities in these runs are synthetic. Independent review remains open. Hosted QA, live Gemini and Atlas search require the separately recorded operator and PM decisions. [Hosted QA #106](https://github.com/bufubro-1/HireTrack/issues/106) · [Model verification #99](https://github.com/bufubro-1/HireTrack/issues/99) · [Inventory PR #187](https://github.com/bufubro-1/HireTrack/pull/187)
