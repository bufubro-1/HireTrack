# Kaan - Week 5 report

**Owner:** Kaan Efe Taş, AI Pipeline<br/>
**Period:** 2-8 November 2026<br/>
**First plan date:** 11 November 2026 (written after the week ended; see note below)<br/>
**Last update:** 11 November 2026<br/>
**Working branch:** none; no Kaan-authored branch or commit exists for this week

**Retrospective note.** This report was created on 11 November, after the week
ended. The plan section below is reconstructed from
[PERSONEL_PLAN.md](../../PERSONEL_PLAN.md) and is not an original dated plan.
Nothing here is backdated: every entry names the evidence it relies on, and work
without evidence is not listed as done.

**Start-of-week branch state.** No start-of-week sync was recorded. The team
moved to GitHub Flow (task branches from `main`), and no personal branch was
used this week. The previous task branch `feature/27-ai-job-record` was merged
into `main` on 6 November as PR #50 (`a6c1c31`).

Sources: [week 4 report](WEEK_04_REPORT.md), [decision record](WEEK_02_DECISIONS.md),
[decision queue](../../decisions.md), [AWS transition record](../../architecture/AWS_TRANSITION.md).

## Plan (reconstructed, not an original plan)

| Task / requirement | Planned work and expected output | Acceptance criterion | Dependency / shared decision | Planned check |
|---|---|---|---|---|
| PyMuPDF extraction with status/error record (FR-05, NFR-06) | PERSONEL_PLAN week 5: "implement PyMuPDF text extraction with `BackgroundTasks` status/error recording". | Extraction, attempt records and error codes exist and are tested. | W2-D06; PR #23 and PR #50 already delivered the extraction function, attempt records and retry policy. | Pytest |
| Verified-object reading and interruption recovery (AWS-02) | Added to week 5 by the 6 November plan update: read the verified object, recover from interruption. | Same verified object is processed once; interruption is visible and recoverable. | AWS-SHARED-04/06 (open), Efe's upload completion contract | Pytest, later staging test |
| Review of assigned pull requests | Review PR #33 and PR #49 as assigned reviewer. | Review submitted on GitHub. | - | PR review record |

This section shows the plan only; it is not evidence of completion.

## Progress and completed work

| Date | Task | Output | PR / Project / decision link | Status |
|---|---|---|---|---|
| 6 Nov | W4-04 stage attempt records, retry policy and bounded audit fields | Merged into `main` by Efe as PR #50 (`a6c1c31`) together with PR #34's audit fix. Delivered in week 4; merged this week. | [PR #50](https://github.com/bufubro-1/HireTrack/pull/50) | Merged; independent human review was waived by the PM for this PR (see decision queue); acceptance still open |
| week 5 (date not recorded) | PR #33 review (documentation: PR #32 merge evidence) | Review submitted by Kaan (statement of 11 Nov); the text compared the documentation against repository facts and found it consistent. | [PR #33](https://github.com/bufubro-1/HireTrack/pull/33) | Review sent; GitHub record not checked from this environment |
| week 5 (date not recorded) | PR #49 review (authentication and requisition API) | Review submitted by Kaan (statement of 11 Nov). Findings raised: Docker image installs unpinned `requirements.txt` while CI tests the hashed lock file; validation-error handler covers only login and user creation; embedded `_audit` array does not match the `audit_records` schema; login rate limit and token revocation open; `GET /users` has no pagination. | [PR #49](https://github.com/bufubro-1/HireTrack/pull/49) | Review sent; PR already merged; GitHub record not checked from this environment |
| week 5 | PyMuPDF extraction with `BackgroundTasks` status/error record | **No Kaan-authored work.** The extraction function and attempt model were delivered in weeks 3-4. Efe wrote the lease-based worker (`resume_processing.py`) on branch `feature/w6-live-applications-assessment`, which is not yet in `main`. | Efe's [W5 handoff](https://github.com/bufubro-1/HireTrack/blob/feature/w6-live-applications-assessment/docs/reports/efe/W5_REVIEW_HANDOFF.md) | Covered by Efe's implementation, review pending; not Kaan's output |

## Tests and review evidence

| Date | Command or check | Actual result | Limit / open risk |
|---|---|---|---|
| 1 Nov (historical) | `python -m pytest tests/test_health.py tests/test_schema_validation.py tests/test_fixtures.py tests/ai -q`, Python 3.12.1 | 173 PASS (from the week 4 report) | Historical; not rerun this week. |
| 2-8 Nov | any Kaan-run check | None | No test run by Kaan this week. |

**Not verified.** The behaviour of Efe's worker on `feature/w6-live-applications-assessment`
was read, not run. Whether the two reviews are visible on GitHub was not checked
from this environment.

## Carried-over work, blockers and decisions

| Topic | Owner | Next step / target date | Source or evidence |
|---|---|---|---|
| Response to PR #55 (AWS-SHARED-06 as follow-up owner; -04 and -05 AI-side input) | Kaan | By 13 Nov 2026 | [PR #55](https://github.com/bufubro-1/HireTrack/pull/55) |
| Structured profile and assessment stages, embedding, anomaly records | Kaan | Week 6 | PERSONEL_PLAN week 6 |
| Relation between Efe's lease-based worker and `processing.py`/`runner.py` (two retry/status implementations) | Kaan + Efe | Decide before week 6 integration | [W2-D06](WEEK_02_DECISIONS.md) |
| Gemini adapter, model name, rate-limit check, language detection | Kaan | Week 6-7 | W2-D08 |
| Week 5 and week 6 weekly plans do not exist in `main` | Efe (PM) | Efe to publish | [decision queue](../../decisions.md) |

## Weekend PR and merge

**PR:** none for this week; no Kaan-authored change was pending<br/>
**Independent review and checks:** not applicable<br/>
**Commit merged into `main`:** none this week (PR #50 merged on 6 Nov, delivered in week 4)

Shared decisions are tracked in [decisions.md](../../decisions.md). This report
does not record another member's work as completed.
