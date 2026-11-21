# HireTrack — Week <week number> Backlog

**PM / prepared by:** Efe Emin Uzundemir<br/>
**Week / period:** <project week; Monday–Sunday dates><br/>
**Created / last updated:** <actual dates><br/>
**Plan status:** <draft / finalized by PM; dated decision source><br/>
**Baseline / current main:** <remote commit SHA and verification date><br/>
**Reviewed integration:** <branch name, commit SHA, and verification date><br/>
**Promotion to main:** <awaiting approval / completed; actual PR and merge SHA><br/>
**Team plan:** <link to the relevant week's plan><br/>
**Previous closure / backlog:** <source links><br/>
**GitHub Project:** <verified URL or access blocker>

## Usage and Status Rules

Create `docs/reports/backlog/WEEK_XX_BACKLOG.md` from this template; recalculate
relative links for the target directory. Replace template placeholders with
actual information; instead of fabricating unknowns, record the uncertainty, its
owner, and the resolution step. The six-person capacity rows in the template are
examples, not assigned tasks or work declarations.

- The PM team plan holds the week's objective, priorities, and sequence of work;
  this backlog holds task details. Link them using the same task IDs. It does
  not replace personal reports; members update their own [weekly reports](WEEKLY_REPORT_TEMPLATE.md).
- For new tasks, choose an unused ID in the current scheme (`W<week>-<sequence>`).
  Preserve the original ID and issue link for carry-over tasks; if you assign
  separate IDs to subtasks, specify their relationship to the parent task. Do
  not confuse requirement and decision IDs with task IDs.
- Each task must have a single owner; list contributors and review owners
  separately. Priority: `P0` blocks delivery/critical path, `P1` main goal of
  the week, `P2` work to do if capacity remains. Effort is an estimate and
  includes testing/review.
- Status: `Backlog`, `Ready`, `In Progress`, `In Review`, `Blocked`, `Done`.
  New work starts as `Backlog`; planned work whose prerequisites are met becomes
  `Ready`. `Done` requires acceptance and necessary review/test evidence. A
  merge, fixture pass, or owner statement alone is not completion. Work
  requiring `main` delivery remains `In Review` if only merged into the
  integration branch; it is not closed before final PM approval and merge into
  `main`.
- If a GitHub update could not be performed, record the local status and the
  last verified remote status separately. Do not infer the absence of a
  Project/issue from the absence of a local record.

## 1. Weekly Task List

| Task ID / Title | Requirement / UC | PERT Package | Owner | Contribution / Review | Priority | Estimated Effort (h) | Target Date | Dependency / Decision ID | Status | Issue / Project |
|---|---|---|---|---|---|---|---|---|---|---|
| <ID — concrete work> | <FR/NFR/UC or PM/course work and source> | <A–I or justified N/A> | <single person> | <relevant members> | <P0/P1/P2> | <estimate> | <date> | <ID or none> | Backlog | <URL or blocker> |

## 2. Task Cards

Duplicate the card below for each task; use the same ID as in the list.

### <Task ID> — <Title>

**Source and objective:** <weekly goal / requirement link and need addressed><br/>
**Expected output:** <concrete code, document, decision, test, or environment evidence><br/>
**Work steps:** <actionable steps and scope boundary><br/>
**Participation:** <owner; contributors and required review owners><br/>
**Entry condition:** <dependency / decision and closure evidence; or none>

**Acceptance criteria:**

- <Observable outcome; success and error/authorization behavior where applicable.>
- <Relevant human review, contract alignment, or delivery evidence.>

| Planned Check | Environment / Prerequisite | Expected Outcome | Actual Date / Commit | Actual Outcome / Evidence | Verification Boundary |
|---|---|---|---|---|---|
| <test command / document or human review> | <version / dependency> | <measurable acceptance> | Not run yet | Awaiting evidence | <API, fixture, mock, or live environment distinction> |

**Integration PR / review / merge:** <actual URL, target branch, head/merge SHA, and review evidence><br/>
**Main delivery:** <pending or final integration PR, actual merge SHA, and date><br/>
**Project synchronization:** <item URL; verified status and date or access blocker><br/>
**Open risk / blocker:** <ID, owner, and next step; or none><br/>
**Acceptance result:** <pending / partial / accepted; decision owner, date, and evidence>

## 3. Carry-Over and Deferred Work

| Original Task / Issue | Origin Week | Carry-Over / Deferral Reason | Owner | Remaining Output | Included This Week? | Next Step / Target Date | Source Evidence |
|---|---|---|---|---|---|---|---|
| <original ID / URL> | <week> | <missing acceptance, blocker, or capacity> | <person> | <unfinished portion> | <yes / no; rationale> | <step and date> | <previous closure / decision> |

## 4. Blockers and Shared Decisions

| Blocker / Decision ID | Question and Current Proposal | Affected Tasks | Resolution Owner | Required Approval Owners | Target Date | Status / Decision Evidence |
|---|---|---|---|---|---|---|
| <original ID> | <issue; proposal is not approval> | <task IDs> | <person> | <relevant members> | <date> | <open / dated approval link> |

The primary record for shared decisions is the [decision queue](../decisions.md);
link to the relevant entry here. Do not treat an unapproved option as a
finalized implementation requirement.

## 5. Per-Person Capacity

| Member | Weekly Capacity (h) | Task IDs | Total Planned Effort | Remaining / Overage | Capacity Decision / Deferral |
|---|---|---|---|---|---|
| Efe | 15–20; net capacity to be confirmed | <IDs> | <hours> | <hours> | <including PM, testing, and review> |
| Oğuzhan | 15–20; net capacity to be confirmed | <IDs> | <hours> | <hours> | <rationale> |
| Barkın | 15–20; net capacity to be confirmed | <IDs> | <hours> | <hours> | <rationale> |
| Kaan | 15–20; net capacity to be confirmed | <IDs> | <hours> | <hours> | <rationale> |
| Umut | 15–20; net capacity to be confirmed | <IDs> | <hours> | <hours> | <rationale> |
| Emirhan | 15–20; net capacity to be confirmed | <IDs> | <hours> | <hours> | <rationale> |

If net capacity is unknown, plan conservatively against 15 hours; do not count
the additional 5 hours as guaranteed capacity. Allocate contribution/review
effort to the relevant person as well, and do not double-count the same effort.
Do not finalize an overage without a PM decision.

## 6. Dated Change and GitHub Tracking Log

| Date | Task / PR | Local Change | Issue / Project Action and Verified Outcome | Reviewer Request / Outcome | Access Blocker / Next Step |
|---|---|---|---|---|---|
| <actual date> | <ID / URL> | <previous → new status; rationale> | <URL, actual outcome, or not performed> | <verified account and date / N/A> | <owner / step> |

The Project management owner is Emirhan; track actions taken on behalf of the PM
in this log. A reviewer request, a review result, and acceptance are not the
same thing. Do not duplicate the same issue or request on re-runs. Secrets, real
candidate data, and raw AI responses must never be written into any field.
