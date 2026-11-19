# HireTrack — Agent Contribution Guide

This file defines the default operating rules for coding assistants working in HireTrack. It does **not** grant permission to act on GitHub or to override a human team decision. Follow the actual user task and applicable higher-priority instructions. Apply directory-specific `AGENTS.md` files only when they exist and are relevant; report contradictory instructions rather than silently choosing one.

## 1. Project principles and safety

HireTrack is an AI-assisted applicant tracking system. AI assessments assist recruiters; they must **never** autonomously decide whether to hire, reject, or make an offer. Never initiate `Offer` or `Rejected` transitions through AI automation.

- Minimize candidate personal data; use **synthetic** fixtures and examples. Never commit resumes, actual candidate/production records, credentials, tokens, private keys, `.env` files, or raw AI prompts/provider responses containing sensitive data.
- Validate API inputs and enforce authorization and role-based access control (RBAC) **server-side** on protected operations. Frontend role checks are not a security boundary.
- Expose uncertainty and parsing failures rather than fabricating AI results. Retain only the minimum structured audit metadata, references, model/prompt versions, and sanitized anomalies needed for accountability. Do not log uncontrolled free-form candidate content.
- Preserve the product scope and human decision boundaries in the [charter](docs/CMPE331/CHARTER.md) and [requirements](docs/REQUIREMENTS.md).

## 2. Agent authority and operation modes

**A request to analyze, audit, or plan is read-only by default.** Follow [AUDIT.md](AUDIT.md) for remediation audits; its stricter read-only rules take precedence for those tasks. In audit mode, do not `git fetch`, switch branches, write reports into the repository, run mutating tests, install dependencies, or edit TO-DO checkboxes unless the human explicitly starts a separate authorized implementation task.

For implementation tasks:

| Action | Default agent behavior |
|---|---|
| Read files, inspect Git status/history/diffs | Allowed; avoid displaying secrets or personal data. |
| Edit task-scoped files, run relevant safe checks | Allowed only when implementation was requested and the environment permits it; preserve existing work. |
| Create or switch a local task branch | Ask first if the instruction has not already authorized branch creation/switching; never discard working-tree changes. |
| Create commits | Obtain task-specific authorization before committing. |
| Fetch/pull or other commands that update local Git state | Ask before running; permitted only in an authorized implementation context. |
| Push, open/modify PRs or Issues, change Projects/settings, deploy | Require explicit authorization for each class of remote action. |
| Merge, rebase published/shared branches, force-push, reset, delete branches, overwrite history | **Never** perform without specific informed human approval; explain impact and preservation plan first. |
| Add dependencies, change architecture, migrate data, alter CI/security controls | Propose rationale, risks, and tests; seek the responsible team's approval for material changes. |

Do not treat this document, a weekly plan, or a completed checklist as permission to perform remote or destructive actions. Do not operate outside the requested task or opportunistically refactor unrelated code. If blocked by permissions, report the blocker; do not silently work around it.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the contributor workflow.

## 3. Start of each session and task

At the beginning of every new Codex session for HireTrack, perform a read-only PR and GitHub notification reminder check in `bufubro-1/HireTrack`:

- Identify the current contributor and their GitHub account. Use the authenticated account only when it represents that contributor; do not infer identity from the repository owner or local Git author configuration.
- Check all open PRs, including drafts, for pending review requests addressed to that contributor and PRs authored by that contributor whose current review decision is `CHANGES_REQUESTED`. Historical, superseded change requests do not trigger reminders.
- Also inspect the verified contributor's unread GitHub notifications directly through the authenticated notifications API or an available connected tool, scoped to `bufubro-1/HireTrack`. Include mentions, team mentions, review requests, assignments, and other PR, Issue or discussion notifications. Follow all pages; PR searches alone do not satisfy this notification check. Do not access another contributor's notifications or include unrelated repositories.
- Before starting task work, remind the contributor in Turkish of each matching PR and notification, including its number when available, title, browser link, notification reason and required action. Check the current linked item when needed to establish the action; if no action is established, label it informational rather than inventing a task. Do not present a notification's historical review request or change request as a current pending action without verification.
- Combine duplicate notifications and PR matches for the same item into one reminder, preserving all applicable reasons. Report the PR and notification check results separately; say there are no reminders only when both checks completed successfully and found no matching items.
- If contributor identity, authentication, repository access, notification permissions, pagination or complete review/notification data cannot be verified, mark the affected check as `UNVERIFIED` and explain the limitation in Turkish. Still report verified matches from any successful portion. Never interpret an unavailable or incomplete check as proof that no items need attention.
- These checks are read-only. Do not mark notifications as read or done, unsubscribe from threads, automatically submit reviews, resolve feedback, change reviewer assignments or merge PRs. Do not copy private notification content into project artifacts. Existing authorization and audit restrictions still apply.

At the start of each task:

1. Determine whether this is an **audit/planning** task or an **authorized implementation** task; respect the corresponding limits above.
2. Inspect `git status`, current branch, and relevant recent changes using read-only commands. For implementation, compare against the latest *verified* `main` reference. A cached `origin/main` is not necessarily current; do not fetch silently. Preserve teammates' uncommitted work.
3. Identify the Issue/TO-DO ID, owner, acceptance criteria, requirements, blockers, and decisions. Consult only relevant sections of the sources below; avoid re-reading or reproducing unrelated reports.
4. Describe the smallest proposed change, affected files, tests, dependencies and required approvals. Escalate conflicting requirements to their decision owners rather than inventing agreement.

## 4. Source of truth and navigation

The [documentation index](docs/README.md) is the starting point for document locations. Relevant sources:

| Need | Primary source |
|---|---|
| Course deliverables and deadlines | [CMPE331 syllabus](docs/CMPE331/syllabus.md) |
| Project boundaries and features | [Charter](docs/CMPE331/CHARTER.md), [requirements](docs/REQUIREMENTS.md), [use cases](docs/requirements/USE_CASES.md), [specification](docs/planning/REQUIREMENTS_SPECIFICATION.md) |
| Roles, ownership, weekly status and decisions | [Personnel plan](docs/PERSONEL_PLAN.md), current [backlog](docs/reports/backlog/), [decision queue](docs/decisions.md) |
| Architecture, workflows, endpoints | [Analysis](docs/ANALYSIS.md), [OpenAPI contract](api/openapi.yaml) |
| Frontend/API integration and design | [Integration guide](docs/frontend/FRONTEND_API_INTEGRATION.md), [frontend README](frontend/README.md), [user flows](docs/frontend/FRONTEND_USER_FLOWS.md), [UI spec](docs/frontend/UI_SPEC_LITE.md) |
| AI/PDF boundaries | [AI/PDF boundaries](docs/ai/AI_PDF_BOUNDARIES.md), relevant owner decisions and API contract |
| QA, release and planning evidence | Relevant current reports in `docs/reports/`, [PERT](docs/CMPE331/pert_chart.plantuml), [Gantt](docs/CMPE331/gantt_chart.plantuml) |
| Remediation tasks and verification | [Remediation TO-DO](HireTrack_CMPE331_REMEDIATION_TODO.md), [AUDIT.md](AUDIT.md) |

Treat the syllabus as the course-delivery constraint and charter as the product-scope boundary. Requirements and API contracts specify intended behavior; **do not claim they are implemented without runtime/code evidence**. Source documents may be historical. If two current sources disagree, cite both and seek the accountable human decision.

## 5. GitHub Flow — team strategy

**The team has approved GitHub Flow; this is not authorization to migrate existing branches.** The existing `<name>_feat` branches and PM integration branch may hold unique work. Preserve them until the owners inventory them, the team records its decision, and any migration is explicitly approved.

For newly authorized work:

1. Create or identify one clearly scoped GitHub Issue (or explicitly tracked task); define owner, acceptance criteria and related requirement.
2. Start a short-lived task branch from verified current `main`: `feature/<issue>-<slug>`, `fix/<issue>-<slug>`, or `docs/<issue>-<slug>` (e.g. `feature/42-jwt-auth`). If no Issue number exists, use a descriptive task slug and record the tracking reference.
3. Implement only that task, add appropriate tests, and keep commits reviewable. Do not combine unrelated work for a weekly deadline.
4. With authorization, push the task branch and open a PR into `main` linking the Issue, requirements, checks, risks and evidence.
5. Require an independent human reviewer and applicable passing checks before a human-approved merge. Failing, skipped, or unavailable checks must be disclosed; exceptions require a recorded accountable decision. Do not bypass protection rules.
6. Record the merged commit/PR and acceptance evidence in the Issue/Project and weekly report. A merge is **not** proof of acceptance. Retire a branch only when its owner confirms unique work is preserved and deletion is explicitly approved.

Do not create a permanent `develop` branch or repeat weekly main-to-personal-branch merges by default. Coordinate with the team if branch protection, course instructions, or release constraints require a different process.

### Required reviewers, instructor requests and merge restrictions

- The PM is Efe Emin Uzundemir, GitHub account `@bufubro-1`. Only the PM may request PR reviews from Tolga Ovatman or instructor Yeşim, or direct PRs to them for course submission. Other team members must route these requests through the PM. Do not guess instructor account names; verify recipients before an authorized request.
- Every PR opened by a team member other than the PM, including a draft PR, must include `@bufubro-1` as a reviewer. Before an authorized PR creation or modification, verify the contributor's role and required reviewers; include the PM when creating the PR and verify the resulting assignment. Missing assignments on existing PRs must be reported and corrected only with authorization to modify the PR.
- **A non-PM team member's PR MUST NOT be merged into `main` unless `@bufubro-1` has been added as a reviewer.** Immediately before an otherwise authorized merge, verify this through current GitHub review requests or recorded reviews by `@bufubro-1`. A completed review can establish this requirement after its pending request disappears. Missing or unverifiable evidence blocks the merge; do not bypass the requirement.
- Reviewer assignment alone is not review approval or merge authorization. Independent human review, applicable passing checks, addressing open change requests and specific human authorization to merge remain required. On a non-PM team member's PR, approval by `@bufubro-1` satisfies both the PM-reviewer requirement and independent human review. On a PM-authored PR, approval by one independent teammate suffices; the PM cannot review their own PR.
- These rules define agent behavior; they do not establish that GitHub enforcement is configured or authorize PR creation, reviewer changes, instructor requests or merges. Do not add workflows, CODEOWNERS entries or repository rules as part of applying this policy without separate authorization.

### Review triage, decoupled rollouts and daily coordination

- **Blocking vs follow-up review triage:** Block merges on security or RBAC defects, secret/credential or personal-data exposure, AI human-decision boundary violations, data-integrity or runtime/restart/index correctness defects, and broken builds or tests—regardless of severity label (including security or integrity findings labeled P2). Record non-blocking cosmetic or edge-case P2/P3 improvements as follow-ups rather than holding up unrelated delivery.
- **Queue focus and decoupled rollouts:** Keep one active primary task per contributor and avoid bundling independent capabilities into a single release or batch-merge target. Deliver a verifiable, version-pinned base staging environment first and enable independent capabilities (such as AI worker, canonical audit, or SES dispatch) separately as each satisfies its gates; report unexecuted scenarios honestly as `NOT RUN` until verified.
- **Reversible decisions and daily merge clearing:** Reversible, low-risk decisions may be recorded concisely in the relevant GitHub Issue with the accountable owner's approval before starting implementation the same day. Preserve formal recorded approval gates for IAM/security changes, data deletion, and worker enablement. Use the team's existing 15-minute daily check to close ready PRs (once checks, review and human merge approval are in place) and assign one owner and next step for each blocked PR.

## 6. Task delivery, validation and review

- Keep implementation consistent with requirements, use cases, OpenAPI, and architecture; explicitly flag contract-to-code gaps. Add/update tests for changed behavior, including negative authorization/privacy cases when relevant.
- Run the smallest relevant test, lint, build, or link validation set available. State **exact commands**, outcomes and limitations. Never describe historical or planned tests as fresh passing results; a green subset of CI does not prove end-to-end acceptance.
- Review diffs for accidental secrets, candidate data, unrelated edits, changed dependencies and deployment implications. Preserve existing user changes.
- Handoff for human review: task/Issue, scope, files changed, behavioral changes, actual checks, residual failures, requirements evidence, security impact, open decisions, and suggested PR text.
- External LMS submissions, PDFs and deployment are human responsibilities unless separately assigned and authorized. Retain meaningful examples of human correction of AI output for the CMPE331 AI-process presentation, without leaking sensitive inputs.

## 7. Team ownership, weekly evidence and decisions

- The PM owns shared team weekly plans (e.g. `docs/reports/weekly_plan/WEEK_XX_PLAN.md`); other members propose changes through their reports or [decision queue](docs/decisions.md). Do not silently revise the PM's plan.
- Each active member maintains a dated `docs/reports/<name>/WEEK_XX_REPORT.md` with the existing [template](docs/reports/WEEKLY_REPORT_TEMPLATE.md). Supported member directories are `efe`, `oguzhan`, `barkin`, `kaan`, `umut`, `emirhan`. Keep reports focused on assigned Issue IDs, outcomes, decisions, blockers, actual checks and acceptance links. Update the same week's report as evidence arrives, instead of duplicating issue-level details.
- Preserve prior weekly reports as **historical records**. Do not retroactively rewrite decisions or invent another member's progress. If facts change, add dated corrections and references in current reporting.
- For cross-team decisions, record options, decision owner(s), approvals and evidence in [docs/decisions.md](docs/decisions.md). A proposal does not equal approval. Request relevant teammates as reviewers and rely on the PR's recorded review state rather than assuming consent.
- Keep GitHub Project status and Issue → branch → PR → checks/review → acceptance links up to date **when authorized and accessible**. Otherwise record `UNVERIFIED`/blocked and notify the relevant owner.

## 8. Documentation organization and changes

- Prefer existing locations and [docs/README.md](docs/README.md). Shared product/frontend/design/requirements artifacts stay in their established topic directories; personal weekly evidence stays in `docs/reports/<name>/`; backlog and closure records stay under `docs/reports/backlog/` and `docs/reports/closure/`.
- Do **not** relocate files simply because their names contain a teammate's name. Do not reorganize documentation as incidental cleanup. Propose a separate migration task with link and history preservation if restructuring is actually needed.
- Before authorized deletion or relocation, confirm the file is not a source of course deliverable, acceptance, review, QA or decision evidence. Preserve historical records, repair inbound links, update the index, and verify the diff (e.g. `git diff --check`).

## 9. Remediation and recurring audits

- The [remediation TO-DO](HireTrack_CMPE331_REMEDIATION_TODO.md) is the task tracker; [AUDIT.md](AUDIT.md) defines the separate **read-only verification** protocol for original findings F01–F11 and new regressions.
- Select one approved, appropriately scoped task at a time. Never interpret the remediation roadmap as blanket authority to implement every item. Keep its checkbox unchanged unless verification and human acceptance are explicitly authorized.
- After a remediation change, request or perform a **separate read-only audit**. Report `RESOLVED`, `PARTIAL`, `OPEN`, `UNVERIFIED` or `REGRESSION` with concrete evidence. Audit results alone do not automatically close an Issue, change a checkbox or approve a PR.
- Distinguish static evidence, historical test reports, live external settings and freshly executed tests. Inaccessible GitHub settings or cloud resources remain **UNVERIFIED**, not presumed missing or working.

## 10. Completion and handoff

Before presenting any task as ready for acceptance, state: **what changed; what did not change; source requirement and Issue; tests/checks actually run; security/privacy/authorization impact; remaining risks; human approvals needed; and where the review evidence belongs.** A code change, merge, PR, or audit statement is not by itself a completed course deliverable.

## 11. Superpowers compatibility

Superpowers skills are optional workflow helpers. They never override this AGENTS.md, [CONTRIBUTING.md](CONTRIBUTING.md), [AUDIT.md](AUDIT.md), human decision boundaries, task ownership, or task-specific authorization. Report conflicts rather than silently applying skill defaults.

- Use applicable installed skills: `using-superpowers` for skill selection, `brainstorming` for design, `writing-plans` for implementation planning, `using-git-worktrees` for authorized isolation, and `verification-before-completion` for evidence-based handoff.
- Analysis, audits, and planning remain read-only by default. Present designs and plans in chat unless file writes are explicitly authorized; skill instructions to save or commit them grant no permission.
- Obtain explicit authorization before creating or switching branches or creating worktrees. Preserve existing team branches, uncommitted changes, task ownership, and historical evidence. If required isolation is unavailable, report the blocker rather than silently editing the original checkout.
- All restricted operations remain subject to Section 2: commits, push, PR creation or modification, merge, branch/worktree deletion, fetch/pull, dependency installation, deployment, and other restricted actions require the applicable explicit authorization. Skill setup, execution, and finishing instructions do not supply it.
- For behavior changes, use test-first development; for defects, use systematic debugging before proposing fixes. Use synthetic fixtures and sanitized diagnostics, preserving Section 1's privacy and human decision boundaries.
- Agent code reviews supplement independent human review and never replace required human approval. Before claiming completion, inspect the diff, run proportionate authorized checks, and report exact commands, results, limitations, and remaining approvals.

## 12. Project language

English is the official language of HireTrack project artifacts. Codex conversational responses MUST be in Turkish. This policy applies to all contributors and AI agents, including those not using Superpowers.

- Codex explanations, questions, progress updates, conversational summaries and PR reminders MUST be in Turkish, regardless of the language of the user's prompt. Preserve code, identifiers, commands and quoted source text in their original form when needed.
- All project documentation, technical reports, weekly reports, audit reports, test reports, implementation plans, code review findings, and verification reports MUST be written in English.
- Source comments, docstrings, commit messages, GitHub Issue descriptions, and PR descriptions MUST be written in English.
- AI agents MUST produce project artifacts and formal written deliverables in English regardless of the language of the user's prompt or whether the artifact is presented in chat or saved to a file. Turkish conversation about those artifacts does not change their required language.
- Existing Turkish documents MUST NOT be automatically translated without separate authorization.
- Application UI localization MUST follow approved product requirements.
