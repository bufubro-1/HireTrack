# HireTrack — Sunday Control and Next-Week Planning Prompt

## Usage and Authority

This file is the reusable operational instruction for PM Efe Emin Uzundemir.
Execute the process below when told **“Apply KONTROL.md”** (**“KONTROL.md'yi uygula”**).
Do not start the process if asked only to edit this prompt or the templates.
If an optional date or week is provided, use it; otherwise, evaluate the
Monday–Sunday period containing today according to `Europe/Istanbul` time.
Verify the project week number from the [personnel plan](docs/PERSONEL_PLAN.md);
do not confuse it with the ISO week number. If the date falls outside the plan period, ask the PM.

Integration branch: **`docs/weekly-pm-control`**. Preserve this branch; member work,
PM documents, and integrated checks are collected here first. Do not merge member PRs
or branches directly into `main`. `main` is updated only after the batch review
in the final section and the PM's explicit final approval.

Sequence: **establish current context → merge open PRs into integration branch → remaining member
branches → checks on integration branch → weekly closure and new plan/backlog
→ GitHub tracking → PM's final approval → merge integration PR into `main`.**
Pre-merge review evaluates whether a change can be accepted into integration, while post-merge
review evaluates whether weekly targets were met.

For this workflow, the PM has authorized merging and pushing branches, creating/updating issues,
closing evidenced items, updating relevant Project fields, and requesting reviewers from within
the team. Obtain per-PR PM approval as described below before merging open PRs. Directly merging
member branches without PRs after review is a workflow-specific exception granted by the PM
to the normal PR rule in [AGENTS.md](AGENTS.md). This exception does not approve missing tests
or shared product decisions. Team messaging/email, live deployment, PDF conversion, and external
course submissions are not included in this workflow. Never fabricate a review or approval on
behalf of someone else.

## 1. Establish Current Context

1. Check `AGENTS.md`, the working tree, the current branch, and the remote repository URL.
   Preserve the user's changes; do not include them in commits or merges. First protect
   any files prepared during this workflow with a commit containing only those files; if
   other changes exist, use a clean, separate worktree. Do not run automatic stash, reset,
   force push, or branch deletion.
2. Fetch `origin`; compare local/remote `main`, the integration branch, and relevant
   recent history. Do not recreate or reset the existing integration branch; preserve
   accumulated work. If a remote branch exists, reconcile divergence with a normal merge;
   otherwise, push the existing local branch to the same remote name with an explicit target.
   Merge current `origin/main` into the integration branch and run affected checks.
   Record the starting `main` and integration SHAs. If remote access is unavailable, you may
   perform a provisional review against the local baseline, but do not claim remote integration is complete.
3. From the [documentation index](docs/README.md), locate the current week's team plan, personal
   reports, backlog, and previous closure. Also inspect legacy-named reports; investigate
   relocated files if links are broken.
4. Derive owners, acceptance criteria, deliverables, and dependencies from the
   [personnel plan](docs/PERSONEL_PLAN.md), [shared decisions](docs/decisions.md),
   [syllabus](docs/CMPE331/syllabus.md), [charter](docs/CMPE331/CHARTER.md),
   [PERT](docs/CMPE331/pert_chart.plantuml), and
   [Gantt](docs/CMPE331/gantt_chart.plantuml). If documents conflict, use the dated
   authoritative decision if one exists; escalate unresolved conflicts to the responsible owner/PM.
5. List the remote branches `efe_feat`, `oguzhan_feat`, `barkin_feat`, `kaan_feat`,
   `umut_feat`, and `emirhan_feat` of the six members, as well as PRs targeting `main`
   and the integration branch. Do not ignore a missing branch; state its access/absence status.
   Inspect other branches only if referenced by a weekly deliverable or PR. Distinguish between
   previously merged work, closed-but-unmerged work, and still-open work.

## 2. Evaluate and Merge Open PRs First

1. Determine dependency order; for independent tasks, prioritize the critical path, blocker-unblocking
   impact, and pending reviews. Do not treat a Draft PR as ready.
2. For a member PR targeting `main`, first record its original target and diff; change the
   target of that same PR to `docs/weekly-pm-control` and verify the GitHub result.
   Do not lose existing discussions by opening a new PR. If you lack permission to retarget,
   hold the PR; do not bypass the restriction by merging into `main` or taking the PR-less branch path.
   After retargeting, re-read the diff and review/check status; do not count closed/outdated
   discussions as approval for the new target.
3. For each PR's current head SHA and target integration SHA, inspect the diff, relevant
   requirement/use case/API contract, test coverage, CI results, human reviews, and open
   discussions. Use the available code review skill when applicable. Report out-of-scope changes
   unrelated to requirements and significant findings with file/line references and expected behavior.
4. Run relevant checks for the modified area. Separate pre-existing failing acceptance
   scenarios from new regressions; do not recommend merging if required checks fail or are
   inconclusive. Verify that CI belongs to the current head. Check that CI triggers cover the
   integration target; do not treat a green result from the old `main` target as evidence for the
   new merge. Prepare an appropriate CI adjustment for review if triggers are missing; do not skip required checks.
5. Request reviewers from relevant team members using verified account mappings.
   Keep in mind that you cannot request a review on your own PR and GitHub may not allow
   authors to approve their own PRs. If an account or permission is uncertain, record it;
   do not send requests to guessed accounts.
6. Present the PR number, scope, current head and target, findings, test/CI results, missing
   reviews/decisions, and merge recommendation to the PM in a concise table. **Wait for an explicit
   PM decision for each PR; silence is not approval.** Do not re-request a decision the PM has
   already given for that commit in the same run. Proceed with independent reviews in the meantime.
7. Record the approval source with date and commit. Record a GitHub review only with the
   current identity and authority; do not misrepresent chat approval as an existing GitHub review.
   If platform approval or branch protection is missing, do not bypass it; report the blocker.
   Approval from other required owners is sought separately for shared decisions.
8. Re-read head and target before merging. If they changed, refresh the affected diff and
   checks, and refresh the PM decision for the new head. Merge a ready PR via GitHub into
   the integration branch only, using a merge commit. If this method is disabled, record the
   blocker without changing repository settings. Record the PR URL, original/final target,
   source SHA, and merge SHA. This record is not yet evidence of promotion to `main`.

## 3. Integrate Member Branches Without PRs

- After processing open PRs, compare remote branches again. Do not re-import changes already
  present on the integration branch; do not merge a branch that is strictly behind.
  If equivalent diffs exist due to squash/cherry-pick, verify content equivalence.
- Put each remaining branch through the same requirement, diff, and relevant test review.
  If there is a closed-and-unmerged PR, abandoned work, or content marked not ready, do not
  treat it as ready for direct merge; ask the PM for a scope decision.
- Merge an eligible member branch without an open PR into the clean integration branch using
  `git merge --no-ff`; do not ask for separate PR permission in this workflow.
  Test the result and push only a verified merge to the remote `docs/weekly-pm-control`
  branch with an explicit target; do not push to `main` at this stage.
  If the remote target has advanced, fetch and re-verify on the new base.
- On conflict, abort only the active merge in this workflow's clean worktree using
  `git merge --abort`. If post-merge checks fail, do not push the result; leave the attempt on a
  separate branch and continue on a clean integration branch from the last verified integration SHA.
  Do not affect user files or resolve conflicts by making product choices. Hold the branch with
  its rationale, owner, and next step.
- Do not delete member branches or automatically rewrite them with `main`. Weekly
  branch synchronization is the member's responsibility; note any gaps in the review output.

## 4. Acceptance and Evidence Verification on the Integration Branch

When integration finishes, fetch; separately record the reviewed integration SHA and the
remote `main` SHA at that moment. Run checks on the integration commit.
If any branches were held back, explicitly bound the scope of the report. Use the commands
and versions in the current CI configuration as the baseline; the current core check suite is:

- Backend, Python 3.12: `cd backend` followed by
  `python -m pytest tests/test_health.py tests/test_schema_validation.py tests/test_fixtures.py -q`.
- Frontend: `cd frontend` followed separately by `pnpm test`, `pnpm lint`, `pnpm build`.
- Document links and `git diff --check`; also check committed diffs between the starting
  `main` SHA and the reviewed integration SHA.

Run broader pytest/Behave, API/RBAC, AI/PDF, or performance checks if required by the week's
acceptance criteria or an evidence gap. Use timeouts; record missing tools, dependencies,
or environment state as `BLOCKED`/`TIMEOUT`. Report the command, date, commit, environment,
actual outcome, and limitations. A previous CI result is not a local re-run. If a regression
appears during integration, do not present the result as ready; present the offending merge
and a remediation proposal to the PM.

Evaluate each weekly target of the six members using this chain:

| Owner / task | Planned target | Actual deliverable | Evidence and commit | Acceptance status | Missing / blocker | Next step |
|---|---|---|---|---|---|---|

- Acceptance statuses: **completed, partial, blocked, unverified, not started**.
  Absence of evidence alone does not mean not started.
- File or commit existence, a merge, and green CI alone do not constitute acceptance.
  Distinguish work merged into the integration branch from work delivered to `main`; do not
  mark a target requiring `main` delivery as completed before the final merge.
  Fixture/schema passing is not evidence of a working endpoint or RBAC; a frontend
  mock is not live integration. For design tasks, evaluate required human review and approval
  evidence instead of tests.
- Preserve known FAIL/PENDING/undefined step counts; do not count a `404` response on a
  missing endpoint as an expected `401` pass. Label owner assertions separately from
  independent verification. Inaccessible Project or staging information is not proof of absence.
- Check the human decision boundary, candidate AI visibility, RBAC, data minimization, and
  audit requirements on the relevant work. Secrets, full connection URIs, real CVs,
  candidate data, or raw provider responses never enter reports or issues. AI must never
  initiate any `Offer` or `Rejected` transition.

## 5. Create Closure, New Plan, and Backlog

As PM, produce the documents below. Discover any existing file first; do not open a
second canonical document for the same week. On re-runs, append dated new evidence rather
than deleting or overwriting previous outcomes or historical reports. Do not write other
members' personal plans or accomplishments on their behalf. In documents created from templates,
recompute relative links for the target directory.

| Deliverable | Location | Minimum content |
|---|---|---|
| Closing week's team report | `docs/reports/closure/WEEK_XX_CLOSURE_YYYY-MM-DD.md` | Period/baseline SHA; target and evidence table for all six members; merge/review record; actual test results; decisions, deliverables, and carried-over tasks |
| Next week's PM team plan | `docs/reports/weekly_plan/WEEK_YY_PLAN.md` | Weekly objective; per-member deliverables; priority and execution order; dependencies, critical path, and delivery gates; backlog task IDs |
| Next week's backlog | `docs/reports/backlog/WEEK_YY_BACKLOG.md` | Completed [backlog template](docs/reports/WEEKLY_BACKLOG_TEMPLATE.md); acceptance/test details, effort, carried-over tasks, and GitHub links |

Prepare these documents on the integration branch first. State the starting `main` SHA,
the reviewed integration SHA, and the **awaiting promotion to `main`** status.
Once the final merge occurs, add the actual PR and `main` evidence with a date;
verify the subsequent documentation commit needed for this evidence and submit it via PR
for review. Never pre-populate a merge SHA before the merge actually takes place.

First plan tasks that unblock open decisions, pending reviews, and dependencies.
Combine next-week targets from the personnel plan with carried-over tasks;
do not re-list completed foundations as new tasks. Maintain the 15–20 hours per person
capacity, accounting for testing and review effort. Present tasks that do not fit as a
justified deferral proposal. Assign a single owner, concrete deliverable, measurable acceptance,
dependency, target date, and verification method to every task. Note that effort values are estimates.

Clarify the plan within existing ownership and schedule boundaries. If a scope, ownership,
capacity, or schedule change is needed, ask the PM with options and a recommendation; do not
treat a proposal as finalized before the required decision arrives. Do not close a shared
decision without evidence from the relevant owners. Track requirement/contract/test alignment
for approved decisions. Update the [decision queue](docs/decisions.md) and
[documentation index](docs/README.md); link plan targets and backlog details with shared IDs.
In the final week of the project, prepare a closure and open-items list rather than inventing
a new week outside the schedule.

## 6. Issue, Project, and Reviewer Tracking

- Find existing issue/Project items first. Preserve the original task ID, issue, and
  carry-over history; do not open a duplicate issue for the same task on re-runs.
  For new tasks, select an unused ID following the existing numbering scheme.
- Create missing issues for finalized backlog tasks; update owner, acceptance, dependency,
  target week, evidence, and blocker fields on existing issues. Do not delete what others
  wrote or historical evidence. Label proposals awaiting a decision as proposals; do not
  assign them as committed tasks.
- Map Project statuses using the vocabulary `Backlog`, `Ready`, `In Progress`, `In Review`,
  `Blocked`, `Done`. New work starts in `Backlog`, moves to `Ready` once prerequisites are
  satisfied, and becomes `Done` once acceptance evidence is complete.
  Close an issue only when acceptance criteria are met; a merge alone is insufficient.
  If a task requiring `main` delivery is ready on the integration branch, keep it in `In Review`;
  do not close the issue before the final merge into `main`.
- The Project management owner is Emirhan; record updates made on behalf of the PM with URL
  and date. Do not reconfigure fields or workflows. If access is unavailable, complete the
  local backlog, do not claim the Project was updated, and record the blocker and changes to
  be synced for Emirhan.
- Select reviewers only from Efe, Oğuzhan, Barkın, Kaan, Umut, and Emirhan who have verified
  accounts and are affected by the change. Do not resend existing review requests. Keep the
  request, the review outcome, and product acceptance separate.
- Protect PM documents on the integration branch with commits containing only files from this
  workflow, and include them in the final integration PR scope. On a permission or account
  blocker, report the ready local output and the missing handoff step.

## 7. Final PM Approval and Promotion to `main`

1. Update the existing open integration PR for `docs/weekly-pm-control` → `main`, or create
   one if none exists. Include the original member PRs, directly merged branches, held tasks,
   weekly documents, test/CI evidence, risks, and transition impact in the description; request
   reviews from relevant team members.
2. Present the total diff, reviewed integration head, target `main` SHA, and check outcomes
   to the PM. **Wait for explicit final approval meaning “merge this result into `main`.”**
   Approvals given for individual member PRs do not substitute for this batch approval.
   Do not push/merge into `main` or enable auto-merge before this approval arrives.
3. Re-verify target and head before the final merge. If `main` has advanced, merge it into
   the integration branch, refresh checks, and obtain final approval for the new head.
   Once mandatory CI and human review conditions are met, merge the GitHub PR with a merge
   commit. Do not delete the integration branch; if automatic branch deletion does not spare
   this branch, ensure a merge method that preserves it or report the blocker to the PM.
4. Verify the actual `main` merge SHA and CI results for that commit; run core checks on that
   commit if necessary. On regression, do not close the week as successful; present a fix/revert
   proposal to the PM. Link evidence to the dated record; only at this stage close issue/Project
   items awaiting `main` delivery if all other acceptance conditions are also satisfied.
5. In the next review cycle, preserve the same integration branch and merge current `origin/main`
   into it; do not reopen old PRs or completed tasks.

## Final Check and Handoff to the User

Verify relative links in new/modified documents and the `git diff --check` outcome.
Verify consistency across plan, backlog, issue, and Project statuses for the same task;
never report an unexecuted operation as a success. Verify remote operations by reading them
back after execution and add relevant links to the local record.

Present a concise summary to the user covering the integration SHA, `main` SHA, whether
promotion to `main` is pending or completed, merged/held items, acceptance status for all six
members, key test outcomes, next week's priorities, generated files, issue/review updates, and
remaining PM decisions. Do not stop with a mere plan proposal before completing safe and
independent tasks; when permission or a decision is required, state the reason and the specific
blocked action clearly.
