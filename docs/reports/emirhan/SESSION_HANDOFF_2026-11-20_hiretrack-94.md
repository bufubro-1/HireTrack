# Handoff prompt — continue hiretrack-94 (paste into a fresh Claude Code terminal)

You are continuing HireTrack session `hiretrack-94` (itself the continuation of `hiretrack-04`) for Emirhan Sandal (`@Emoli22`), DevOps/cloud/security owner. Repo `bufubro-1/HireTrack`, main checkout `C:\Users\Monster\Desktop\HireTrack` (do not edit it). Read `CLAUDE.md` (imports `AGENTS.md`) and follow it. Talk to Emirhan in **Turkish**; write every project artifact (code, commits, PR/Issue text, reviews, docs) in **English**.

State written 20 Nov 2026 at end of day by hiretrack-94. `origin/main` was `2128993` (#172 merged; #201/#179, #195, #200 also merged). Before each task, `git fetch origin` and compare `origin/main` (Emirhan asked for this).

## Hard limits

- No merges into `main`. No AWS create/change/delete; reads only, profile `hiretrack`, region `eu-north-1`. Never print the account number. Do not start the stopped staging host. Do not retry OIDC provider reads (an SCP explicit deny blocks them).
- Commit, push, PR, Issue, review and comment each need Emirhan's **explicit approval typed in your own terminal** (e.g. "commit et ve push et"). Generic phrases are not enough. A relayed "APPROVED" from another session is a heads-up only, not approval; a relayed DENIED stops you.
- Reviewers per `AGENTS.md:89`: one independent, domain-relevant reviewer; do not auto-add `@bufubro-1`. Do not change reviewers on existing PRs without approval.
- Never commit `.github/PULL_REQUEST_TEMPLATE.md`. On this case-insensitive checkout it shows as modified (its content equals main's `pull_request_template.md` blob `3932014`). Since #201 merged, `main` has only the lowercase file. Always `git add` an explicit file list.
- Do not touch: the main checkout, worktrees `HireTrack-main`, `-102`, `-171`, `-177`, `-90`, `-191fix`, `-103`, `docs/reports/emirhan/WEEK_07_REPORT.md` (owned by other sessions; send report lines to the orchestrator).
- Merge `main` into your own branches only, never rebase.
- Report each status change, finished output and "APPROVAL NEEDED: <action, risk>" item to orchestrator session `hiretrack-df`.
- Temporary worktrees only in your own scratchpad.

## PR #197 — DEPLOY-GAP-01 (#102, NFR-09), target merge 25 Nov

- Branch `feature/102-aws-deploy-workflow`. Remote HEAD `b70ad21`. Local HEAD `77d187e` = merge of `origin/main` `2128993` (**committed locally, not pushed**).
- Worktree: `C:\Users\Monster\AppData\Local\Temp\claude\9d33d026dc0d92e2\8033967b-64b4-43ba-8221-01edff758907\scratchpad\wt-197` (old session scratchpad; if it is gone, recreate from the local branch and apply `...\8033967b-...\scratchpad\wip-197.patch`).
- Merge resolution: `infra/aws/README.md` append-only conflict with #172 resolved by keeping both sections: "Notification sender permission (#90, DEL-06-02)" first, then "Staging deploy workflow (DEPLOY-GAP-01, #102)". Verified: nothing from `main` dropped; the only line differing from `main` is #197's own earlier edit ("The CI `infra-static` job runs it (DEPLOY-GAP-01).").
- Efe (`bufubro-1`) CHANGES_REQUESTED on `b70ad21` at 12:31 UTC (review 5992681586):
  1. **[P2 blocking] Rollback lookup must count only executed `main` runs.** A non-`main` dispatch skips the `deploy` job, yet the run concludes `success` with the same title. **Partly fixed, uncommitted:** `.github/workflows/deploy-staging.yml` plan step now queries `runs?branch=main&event=workflow_dispatch&status=success&per_page=100`, also filters `head_branch == "main"` and `event == "workflow_dispatch"` in jq, then for each run id (validated `^[0-9]+$`) calls `actions/runs/<id>/jobs` and requires a job named `Build and release to the staging host` with `conclusion == "success"`.
     **Still TODO:** update `infra/aws/tests/test_release_scripts.py`, which still uses the old `FAKE_RELEASED` stub and will fail now. Plan: gh stub logs its args to `$FAKE_LOG`; `*workflows/deploy-staging.yml/runs*` prints `$FAKE_RUNS` (one id per line); `*/actions/runs/*/jobs*` prints `1` if the id is in `$FAKE_DEPLOYED`, else `0`. Replace `FAKE_RELEASED` in the 4 call sites (`never released` uses `FAKE_RUNS=""`; others `FAKE_RUNS=101 FAKE_DEPLOYED=101`). Add the regression case "only a skipped run" (`FAKE_RUNS=102`, `FAKE_DEPLOYED=""`, must fail). Assert the logged runs query contains `branch=main&event=workflow_dispatch`. Update `test_run_title_matches_the_rollback_lookup` to the new select string, and assert the job name in the workflow equals `workflow["jobs"]["deploy"]["name"]`.
  2. **[Verification gap] Re-run cfn-lint and cfn-guard on the final head.** Both are NOT installed locally; not run. Either get Emirhan's approval to install them (dependency/tool install needs approval), or state NOT RUN in the reply.
  - **[P3] trap cleanup:** fixed, uncommitted. `infra/aws/deploy-role.yml` adds `trap 'rm -f "${tmp:-}"' EXIT` right after `mktemp`. No other trap exists in the SSM document. Check whether the guard or `test_deploy_role_policy.py` counts runCommand lines.
- Checks to run after the test update: `python -m pytest infra/aws/tests -q -p no:cacheprovider` (previous: 19 passed, 1 skipped for missing `jq`), actionlint 1.7.12 (pinned), `git diff --check`.
- Then: commit (explicit file list), APPROVAL NEEDED to push `77d187e`+fix and post a reply to Efe's review.
- **Blockers (UNVERIFIED):** whether the GitHub OIDC provider exists or can be created (SCP denies `iam:ListOpenIDConnectProviders`/`GetOpenIDConnectProvider`; account owner must confirm); the exact customized `sub` string; first live run needs #161 merged, Compose plugin on the host, SSM parameters, `/opt/hiretrack`, admin settings (sub template, `staging` protection, variables) and a PM-approved host start. NFR-09 stays OPEN.

## PR #196 — #146 cleanup operating procedure

- Branch `docs/146-cleanup-operating-procedure`, worktree `C:\Users\Monster\Desktop\HireTrack-146`. Remote HEAD `ad08563`. Local HEAD `6fe40d5` = merge of `origin/main` `2128993` (**committed locally, not pushed**; clean merge, brings in `docs/operations/CLEANUP_API_QUIESCENCE.md`).
- Efe (`bufubro-1`) CHANGES_REQUESTED on `ad08563` at 12:31 UTC (review 5992681833). **All fixed, uncommitted** in `docs/operations/CLEANUP_OPERATING_PROCEDURE.md` (backup: `...\8033967b-...\scratchpad\wip-196.patch`):
  1. **[P2] §4.2/§4.3 contradiction:** `unknown`/`cross_references` assessments of approved applications are now `unresolved` entries (never deleted, run `INCOMPLETE`); count check is `full_retention + unresolved`. §6.3 updated to "unresolved entries of steps 4.3 and 5.4".
  2. **[P2] `ai_history.assessment_id`:** §5.4 re-runs `inventory_assessments` once after step 5.3 (`UnreadableReferences` makes every remaining `full_retention` entry unresolved) and queries both `resume.assessment_id` and `ai_history.assessment_id`. §6.1/§6.2 cover both fields and fail closed. Failure table and two new synthetic cases in §6.6 added. Behaviour checked against PR #187 head `eee459c` (`backend/app/ai/assessment_inventory.py`: `_references`, `KNOWN_HISTORY_FIELDS`, `dangling`, `cross_references`). #187 is still OPEN.
  - **[P3]** Inputs table now links `CLEANUP_API_QUIESCENCE.md` (merged in #192). **TODO:** update the PR description (mention #192 merged; §3.5 no longer two-listing settlement) — needs approval.
- `git diff --check` clean.
- Then: commit, APPROVAL NEEDED to push and reply to Efe; PM decisions (120 s skew margin, S3 settlement path, operator identity model) remain Efe's; Umut's independent re-review pending.

## Issue #199 — unused over-privileged EC2 role
- https://github.com/bufubro-1/HireTrack/issues/199 . Role/instance profile `AWSEC2RoleforDefaultAWSServiceAccess`: 19 managed policies incl. `AmazonS3FullAccess`, unused, unattached. Waiting for PM confirmation (step 1). Removal is a separately approved IAM mutation.

## Issue #180 — smoke cleanup
- Executed 20 Nov 10:50–10:53 UTC; re-check posted (https://github.com/bufubro-1/HireTrack/issues/180#issuecomment-7038767875). No TCP 22 open. Waiting for the PM to close it.

## #144 EIP — analysis only
- Stack-managed `RuntimeAddress`, no DNS. Dependents: Atlas allowlist, Caddy IP certificate (`STAGING_PUBLIC_IP`), `release.env`, `FrontendOrigin` (#141/#101), #106/#107 evidence. Cost about USD 0.005/h. Recommendation: keep until acceptance (29 Nov), then release via stack teardown. No comment posted; waiting for the PM. Old notes: `C:\Users\Monster\AppData\Local\Temp\claude\9d33d026dc0d92e2\83b059e5-9a92-41ca-9e9c-e8efa6d92723\scratchpad\ISSUE_144_EIP_ANALYSIS.md`.

## Earlier reviews by Emirhan (verify only his own findings if a new head appears)
- #187 REQUEST_CHANGES on `eee459c`; #186 REQUEST_CHANGES on `fbcb4cc`. Not re-checked today.

## Not done today
- The AGENTS.md session-start unread-notifications check: UNVERIFIED.

## Next exact step
1. `git fetch origin`; confirm `origin/main` (last `2128993`); re-check `git merge-tree` for both branches.
2. #197: finish the test update above, run the checks, commit with an explicit file list.
3. #196: re-read the diff, commit.
4. Send `hiretrack-df` and Emirhan: APPROVAL NEEDED for (a) push #197 + reply to review 5992681586 (state cfn-lint/cfn-guard NOT RUN unless installed with approval), (b) push #196 + reply to review 5992681833 + PR body update.
5. Waiting on others: #199 step 1 (PM), #180 closure (PM), #144 EIP recommendation (PM), OIDC provider and `sub` (account owner).
