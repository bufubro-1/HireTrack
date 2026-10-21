# HireTrack Contribution Guide

## Project boundary

HireTrack is an AI-assisted applicant tracking system. AI assessments support
recruiters; they must never make hiring, rejection, or offer decisions. Keep
candidate data minimal, protect secrets, validate API input, and enforce RBAC
on protected operations. Show uncertainty and parsing failures to users; retain
minimal structured inputs and outputs or references, versions, and anomalies
needed to audit AI results without storing unnecessary personal data.

## Start every task with current context

1. Check the working tree before changing files. Fetch `origin` when available,
   compare the task branch with `origin/main`, and inspect recent commits and
   diffs relevant to the task. Preserve another person's uncommitted work.
2. Find the current owner, weekly outcome, carried-over work, acceptance
   evidence, and blockers in [PERSONEL_PLAN.md](docs/PERSONEL_PLAN.md) and the
   relevant backlog. A commit, merged branch, or file's presence alone does not
   prove that a task met its acceptance criteria.
3. Read the applicable course requirement in
   [syllabus.md](docs/CMPE331/syllabus.md), then check the sources below before
   proposing an implementation. Read the relevant sections for this task; do
   not copy every document into a new report.

## Source guide

The [documentation index](docs/README.md) lists the current document locations.

| Question | Read first |
|---|---|
| Course deliverable, deadline, review, or evidence | [Syllabus](docs/CMPE331/syllabus.md), then [charter](docs/CMPE331/CHARTER.md) |
| Product scope, human decision rule, or acceptance | [Requirements](docs/REQUIREMENTS.md), [use cases](docs/requirements/USE_CASES.md), [requirements specification](docs/planning/REQUIREMENTS_SPECIFICATION.md) |
| Owner, current week, dependency, or unfinished work | [Personnel plan](docs/PERSONEL_PLAN.md), [week-one backlog](docs/reports/backlog/WEEK_01_BACKLOG.md), [week-one closure](docs/reports/closure/WEEK_01_CLOSURE_REPORT.md) when relevant |
| Data, roles, workflow, or API contract | [Analysis](docs/ANALYSIS.md), [OpenAPI](api/openapi.yaml) |
| Frontend integration | [Frontend integration](docs/frontend/FRONTEND_API_INTEGRATION.md), [frontend README](frontend/README.md) |
| Frontend flows or design | [User flows](docs/frontend/FRONTEND_USER_FLOWS.md), [mockup brief](docs/frontend/MOCKUP_BRIEF.md), [UI Spec Lite](docs/frontend/UI_SPEC_LITE.md) |
| AI and PDF processing | [AI/PDF boundaries](docs/ai/AI_PDF_BOUNDARIES.md), [Kaan's decision record](docs/reports/kaan/WEEK_02_DECISIONS.md), then the relevant requirements and API contract |
| Workflow or QA evidence | [Oğuzhan's workflow record](docs/reports/oguzhan/WEEK_02_WORKFLOW.md), [Umut's QA traceability](docs/reports/umut/WeekTwoTraceability.md) |
| Schedule or release dependency | [PERT network](docs/CMPE331/pert_chart.plantuml), [Gantt chart](docs/CMPE331/gantt_chart.plantuml), then the relevant weekly plan |

Treat the syllabus as the course-delivery constraint and the charter as the
product-scope boundary. Use the current personnel plan for task ownership and
the requirements and contracts for observable behavior. If sources disagree,
name the conflicting sections and request the responsible person's decision;
do not silently choose a convenient value or claim an unrecorded approval.

## Weekly branch cycle

- At the start of each week, before creating that week's personal report, each
  member fetches `origin` and merges the current `origin/main` into their own
  existing `<name>_feat` branch (for example, `efe_feat` or `barkin_feat`).
  Resolve conflicts on the personal branch, preserve uncommitted work, and run
  the checks affected by the merge. Record the `origin/main` commit and the
  sync result in the new weekly report. If the sync is blocked, notify the PM
  and record the blocker in the previous report; do not start the new week's
  tasks on an outdated branch.
- Push the personal branch and open or update its pull request into `main` as
  work becomes ready for review. Request review from the relevant team members
  and complete the applicable checks. After the week's tasks meet their
  acceptance criteria, merge the branch into `main` through the reviewed PR.
  Record the PR and resulting `main` commit in the weekly report. Leave
  unfinished or unapproved work open with its blocker; a branch merge alone
  does not close the week's tasks.

## Weekly reports

- Only the PM creates team weekly plans, such as `docs/WEEK_XX_PLAN.md`, and
  incorporates changes to them. Other members propose plan changes in their
  own weekly report or the shared decision record; they do not publish a
  competing team plan.
- Each team member keeps one dated Markdown report per active week in their own
  `docs/reports/<name>/` directory. Use the lowercase ASCII directory names
  `efe`, `oguzhan`, `barkin`, `kaan`, `umut`, and `emirhan`, and name each file
  `WEEK_XX_REPORT.md` (for example, `docs/reports/efe/WEEK_03_REPORT.md`).
  Use the [weekly report template](docs/reports/WEEKLY_REPORT_TEMPLATE.md)
  for the required fields.
  The member directories are already present. Before starting that week's
  tasks, each member writes a detailed plan in their own report: owner, period,
  task breakdown, expected outputs, acceptance criteria, dependencies,
  decisions needed, and planned checks. Label this work as planned. As work
  proceeds, update the same report with dated completed work, carried-over
  tasks, blockers, test commands and actual results, and PR/Project acceptance
  evidence or the reason it is unavailable. Do not prefill another person's
  accomplishments or mark planned work complete without evidence. Preserve
  earlier weekly reports as historical records and put later evidence in the
  current report with a date and source link.

## Shared decisions and reviews

- When work needs a decision from more than one member, update the
  [shared decision queue](docs/decisions.md). Record the question, affected task or requirement,
  proposal or options, members whose approval is needed, owner, due date,
  current status, and the final decision with dated approval evidence when
  available. Keep proposed choices distinct from approved decisions. Review
  open shared decisions before starting routine weekly tasks and prioritize
  resolving decisions that block dependent work. Do not implement an
  unresolved shared choice as if it were approved.
- When a change needs review, open a pull request and request review from the
  relevant team members. Only the six members named above may be requested as
  reviewers; select the members affected by the change. Give open review
  requests priority alongside shared decisions before starting routine new
  work. Record the PR, requested reviewers, review outcome, and any access
  blocker in the relevant weekly report. Do not claim review or approval until
  it is recorded in the PR.

## Document locations and cleanup

- Keep files under `docs/` whose filenames contain a team member's name in
  that member's `docs/reports/<name>/` directory, including named plans,
  runbooks, and diagram sources. Use the lowercase ASCII directory names above
  for matching. Preserve historical filenames when moving existing files and
  update all relative links and path references to their new locations.
- Put weekly member status, decision, QA, and workflow records with an
  explicit owner in that member's `docs/reports/<name>/` directory, even when
  the filename omits the name. Keep frontend flow and design deliverables,
  integration guidance, and the UI specification guide in `docs/frontend/`;
  the member's personal weekly report stays in their own report directory.
  Keep the requirements specification in `docs/planning/`, the requirements
  analysis report in `docs/CMPE331/`, shared team status reports in
  `docs/reports/`, backlog records in `docs/reports/backlog/`, closure reports
  in `docs/reports/closure/`, and analysis model sources in `docs/analysis/`.
  Preserve historical report content and update links when relocating
  documents.
- Before deleting a document, check whether it is a current source, an
  instructor guide, or historical acceptance, review, decision, or test
  evidence. Age alone does not make a document redundant. Remove only files
  confirmed to be unnecessary or duplicated, and update the documentation
  index and incoming links. After moving or deleting documents, check local
  links and run `git diff --check`.

## Delivery and evidence

- Keep changes focused. For normal team work, use a feature branch and a pull
  request into `main` with human review, as the syllabus requires. Record the
  related task or requirement, owner, source documents, and any blocker.
- Keep requirements, use cases, API behavior, and tests aligned. Add or update
  automated tests for behavior changes and run the relevant tests and linters.
  A planned failing acceptance test is not evidence that the feature works.
- For the relevant course phase, check the syllabus deliverables before review:
  Markdown report and diagrams where required, functional tests tied to the
  specification, applicable non-functional cases, and review evidence. The
  human owner handles PDF conversion and external course submission unless
  that work is explicitly assigned and authorized.
- Record test commands and results, decisions, open risks, and failed or
  unavailable checks. Do not mark work complete on prose alone. Preserve
  historical week reports; put new evidence or carried-over work in the
  current plan or report with a clear date and owner.
- Link acceptance and test evidence to the GitHub Project item when access is
  available. If Project access is blocked, record the blocker and notify the
  owner named in the personnel plan; do not claim the item was updated.
- Do not commit resumes, real candidate or production data, credentials,
  tokens, `.env` files, or raw AI prompts and provider responses. Use synthetic
  test data. Never let AI initiate `Offer` or `Rejected` transitions.

## Review handoff

Before requesting review, confirm the change fits the charter, the applicable
syllabus requirements, and the current task's acceptance criteria. Use a clear
commit message. Summarize behavior, linked requirements, documentation,
validation results, known limitations, and any migration or deployment impact
in the pull request. Keep evidence of important AI-generated errors that human
review or tests caught when it is relevant to the course presentation.
