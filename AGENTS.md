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

| Question | Read first |
|---|---|
| Course deliverable, deadline, review, or evidence | [Syllabus](docs/CMPE331/syllabus.md), then [charter](docs/CMPE331/CHARTER.md) |
| Product scope, human decision rule, or acceptance | [Requirements](docs/REQUIREMENTS.md), [use cases](docs/requirements/USE_CASES.md), [requirements specification](docs/reports/REQUIREMENTS_SPECIFICATION.md) |
| Owner, current week, dependency, or unfinished work | [Personnel plan](docs/PERSONEL_PLAN.md), [week-one backlog](docs/WEEK_01_BACKLOG.md), [week-one closure](docs/reports/WEEK_01_CLOSURE_REPORT.md) when relevant |
| Data, roles, workflow, or API contract | [Analysis](docs/ANALYSIS.md), [OpenAPI](api/openapi.yaml) |
| Frontend integration | [Frontend integration](docs/FRONTEND_API_INTEGRATION.md), [frontend README](frontend/README.md) |
| AI and PDF processing | [AI/PDF boundaries](docs/ai/AI_PDF_BOUNDARIES.md), then the relevant requirements and API contract |
| Schedule or release dependency | [PERT/Gantt plan](docs/PERT_GANTT_PLAN.md), then the relevant weekly plan |

Treat the syllabus as the course-delivery constraint and the charter as the
product-scope boundary. Use the current personnel plan for task ownership and
the requirements and contracts for observable behavior. If sources disagree,
name the conflicting sections and request the responsible person's decision;
do not silently choose a convenient value or claim an unrecorded approval.

## Work and evidence

- Each team member keeps one dated Markdown report per active week in their own
  `docs/reports/<name>/` directory. Use the lowercase ASCII directory names
  `efe`, `oguzhan`, `barkin`, `kaan`, `umut`, and `emirhan`, and name each file
  `WEEK_XX_REPORT.md` (for example, `docs/reports/efe/WEEK_03_REPORT.md`).
  Create the directory and report when that member starts recording real work;
  do not prefill another person's accomplishments. Record the owner, period,
  planned and completed tasks, carried-over work, decisions needing other
  owners, blockers, test commands and actual results, and PR/Project acceptance
  evidence or the reason it is unavailable. Keep planned work separate from
  verified results. Preserve earlier weekly reports as historical records and
  put later evidence in the current report with a date and source link.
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
