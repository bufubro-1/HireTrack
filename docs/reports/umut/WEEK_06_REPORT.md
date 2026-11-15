# Umut — Week 06 work report

**Owner:** Umut (`@umuterginkaya`)<br/>
**Period:** 9–15 November 2026<br/>
**Initial plan date:** 13 November 2026 (plan agreed in chat before implementation)<br/>
**Last updated:** 15 November 2026

**Branch baseline:** With explicit user authorization, fetched `origin/main` and
created `fix/119-persistence-privacy-tests` in a separate worktree at
`fff646b5b6dbe6d301cdef19e8419287fe17418b`. No personal-branch merge was performed.
Existing PR-template edits were preserved and are excluded from this task.

## Plan before implementation

| Task / requirement | Steps and expected output | Acceptance criteria | Dependency / decision | Planned checks |
|---|---|---|---|---|
| [#119](https://github.com/bufubro-1/HireTrack/issues/119); FR-18, NFR-07 | Reproduce the privacy assertion collision, replace the short marker, share assertions and add synthetic contamination coverage | Deterministic timestamp/ObjectId cases pass; deliberate email, full phone and resume leaks fail the shared assertions | Related #105 and #98; tests only, existing pytest framework | Persistence tests, AI suite, focused Ruff check and diff review |

This plan does not establish human acceptance.

## Dated progress

| Date | Task | Actual output | Evidence | Status |
|---|---|---|---|---|
| 2026-11-13 | #119 | Shared whitelist/forbidden-field/content assertions; controlled clock and IDs; four clean metadata cases, three legacy-assertion reproductions, six contamination cases | [PR #120](https://github.com/bufubro-1/HireTrack/pull/120); commands below | Published for review; independent human review pending |

The incident timestamp is exactly
`datetime(2026, 11, 13, 12, 29, 8, 953247, tzinfo=UTC)`.
Tests control both metadata values, cover timestamp-only, ObjectId-only and combined
collisions, and verify native datetime/ObjectId types. Before the fix, the shared
original assertion rejected those clean documents. The revised helper searches for
the full synthetic email and phone, retaining the raw-resume marker and field checks.
Each contamination case first validates a fresh clean document, then inserts one
synthetic marker into an allowed top-level field or `profile.skills` and requires
the same helper to raise `AssertionError`.

## Test and review evidence

Environment: Windows, CPython 3.14.0 (64-bit), pytest 9.2.0. Reused the existing
interpreter `C:/Users/Msi/Desktop/HireTrack/backend/.venv/Scripts/python.exe`;
no dependencies were installed. CI uses Python 3.12; these are fresh local results,
not CI or deployment evidence.

Source: base commit `fff646b5b6dbe6d301cdef19e8419287fe17418b` plus uncommitted
task changes. The RED phase contained the regression tests with the original
`"532"` assertion still in the shared helper. The GREEN phase replaced that check
with full contact markers. No production files changed between phases.
The final test file's Git blob hash is
`d4ef83f1a2590944c759cc25d1e2a1cf0d484c6f` (`git hash-object`); this identifies
the tested source independently of the subsequent publication commits.
After verification, the unchanged test file was committed as `aa84845` and
published in PR #120 with explicit user authorization. The results above were
executed before committing; the recorded blob identifies the tested contents.

For the following test commands, the working directory was
`C:/Users/Msi/Desktop/HireTrack-119/backend`. `$taskPython` denotes the existing
interpreter path above; the commands were executed using that full path.

| Date | Command / phase | Actual result | Limitation |
|---|---|---|---|
| 2026-11-13 | `& $taskPython -m pytest tests/ai/test_persistence.py -q` — RED | FAIL, exit 1: 6 failed, 27 passed | Expected failures reproduce clean metadata rejection; not a final result |
| 2026-11-13 | `& $taskPython -m pytest tests/ai/test_persistence.py -q` — GREEN | PASS, exit 0: 33 passed; no skips | One existing Starlette deprecation warning |
| 2026-11-13 | `& $taskPython -m pytest tests/ai -q` — GREEN | PASS, exit 0: 254 passed; no skips | Same warning; local synthetic coverage only |
| 2026-11-13 | `& $taskPython -m ruff check --select E9,F63,F7,F82 backend/tests/ai/test_persistence.py` from worktree root | PASS, exit 0 | Focused syntax/undefined-name rules |
| 2026-11-13 | `git diff --check` from worktree root | PASS, exit 0 | Whitespace check only |

Diff review: task changes contain synthetic data only. Public APIs, production
persistence, RBAC, human recruitment decisions, native storage types, dependencies
and CI configuration are unchanged. No production privacy defect was observed in
these tests. Review evidence does not establish broader privacy or end-to-end acceptance.

## Carryover, blockers and decisions

| Topic | Owner | Next step | Evidence |
|---|---|---|---|
| Independent review and acceptance | Umut / PM | Review PR #120; `@bufubro-1` requested as reviewer | [PR #120](https://github.com/bufubro-1/HireTrack/pull/120) |
| GitHub evidence | Umut | Verification evidence is published in PR #120, linked to #119 | Issue checkboxes and Project status unchanged |
| Compatibility | Reviewer / CI | Verify Python 3.12 CI on an authorized PR | Local tests used Python 3.14 |

## End-of-week PR and main integration

**PR:** [#120](https://github.com/bufubro-1/HireTrack/pull/120), opened into `main` with user authorization; required reviewer `@bufubro-1` requested.<br/>
**Human review and checks:** Local results above; independent human review pending.<br/>
**Merged commit:** None. Explicit human merge authorization remains required.

AI assistance: Codex implemented the agreed test changes and ran local checks.
Human acceptance has not been recorded. No historical report or remediation
acceptance checkbox was changed.

## Suggested PR text

**Title:** Fix flaky persistence privacy assertions (#119)

Replace the ambiguous phone fragment check with full synthetic contact markers.
Add deterministic timestamp/ObjectId collision coverage and verify that the shared
privacy assertions reject email, phone and raw-resume contamination in top-level
and nested content. Supports FR-18 and NFR-07; production behavior is unchanged.

Validation: persistence tests 33 passed; AI suite 254 passed; focused Ruff and
`git diff --check` passed locally on Python 3.14. Python 3.12 CI and independent
human review remain pending. Related issue: #119. Required reviewer: @bufubro-1.

## Dated addendum — 15 November 2026: DEL-10-01 preparation

Tracking: [#107](https://github.com/bufubro-1/HireTrack/issues/107), owner
@umuterginkaya; parent [#77](https://github.com/bufubro-1/HireTrack/issues/77).
Requirements: UC-01–UC-08, AWS-04/05, NFR-07. Earlier entries above retain their
original execution/review context and are not fresh November 15 results.

Plan agreed before work: prepare the freeze acceptance procedure, identify
release/test/rollback entry gates, run available early regression and preserve
all failures/skips. The user authorized fetching current main and opening
`docs/107-freeze-acceptance`. Verified baseline:
`a6cba4ab7dc675ad6ac47e299ec8a4fc4a70aea5`. Existing PR-template edits were
preserved. No application/test source, dependency, CI or architecture change.

Output: [freeze acceptance procedure and checkpoint](DEL10_FREEZE_ACCEPTANCE.md),
including the release identity record, complete regression commands, deployed
journeys, archive/rollback comparisons and actual early results. This is
preparation; 27 November freeze / 28–29 November final acceptance remain NOT RUN.

Fresh checks executed by Codex used the existing Windows Python 3.14 environment
and existing local Docker QA image with Python 3.12.16 / Node 22.13.0 /
pnpm 11.28.5. Current backend app/tests were mounted read-only. All 43 frontend
build/test input files matched the runner image byte for byte before execution.
Detailed commands, versions, counts, image IDs, retained skips and scope limits
are in the linked checkpoint; no historical result was substituted for a run.

- Full host pytest: exit 0, 772 passed / 10 skipped; four missing-boto3 SDK skips
  remain unverified. No dependency was installed.
- Full Behave: exit 1, 21 scenarios passed / 26 error, 80 undefined steps.
  Coverage gaps remain with #105/#123; they block complete release regression.
- CI tag selection: exit 0, 21 scenarios passed / 26 skipped, including all five
  UC-07 scenarios. This does not replace the full Behave result.
- Real local MongoDB: 5 passed; local browser/API/MongoDB: 1 passed. Storage
  remains explicit doubles; neither run establishes real S3/provider/cloud acceptance.
- Frontend first full run: 74 passed / 3 failed in `JobManagement.test.tsx` under
  concurrent workload; unchanged focused rerun: 5 passed. Lint/build passed.
- Full frontend retry after competing jobs ended: exit 1, 76 passed / 1 failed;
  create/publish/close still exceeded the unchanged 5s timeout. Scheduling
  diagnostic with `pnpm exec vitest run --maxWorkers=1 --no-file-parallelism`:
  exit 0, all 77 passed. Default `pnpm test` remains an unresolved local failure;
  no test/configuration change or root-cause fix is claimed. Barkın investigates,
  Umut reproduces and verifies before freeze.
- Final documentation verification: `git diff --check` passed. The stdlib check
  documented in the checkpoint passed for 2 documents / 5 local links, whitespace
  and fenced blocks. A separate comparison preserved the full earlier report
  prefix except its last-updated date, verified the unchanged PR-template blob
  `393201429f31a60ee3b8d86ad5cabe0e77020799`, and found no backend/frontend/CI diff.

Blockers: Efe supplies the frozen source/archive/release under #77; Umut supplies
reviewed #76 evidence and complete coverage; Emirhan supplies verified same-source
runtime access and actual #104 rollback proof with component owners. Existing
#106 entry-gate evidence is a dated blocked observation. No cloud tests or human
acceptance were performed here. Route the final #107/#77 evidence and subsequent
review links to the owner's actual execution-week report.

Security/privacy: synthetic fixtures only; no raw resumes/provider responses,
credentials or signed URLs in the report. Server RBAC and advisory-only AI
boundaries are unchanged. Synthetic MongoDB was stopped with its volume retained;
Docker Desktop remains running. No commit, push, Issue/PR/reviewer/Project change,
release, deployment, data deletion or course submission was performed.
Independent human review is pending; a future authorized non-PM PR requires
@bufubro-1. Suggested PR text is in the linked checkpoint.
