# Umut — Week 06 work report

**Owner:** Umut (`@umuterginkaya`)<br/>
**Period:** 9–15 November 2026<br/>
**Initial plan date:** 13 November 2026 (plan agreed in chat before implementation)<br/>
**Last updated:** 13 November 2026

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

## Dated continuation — 13 November 2026: DEL-09-02 (#105)

The #119 sections above retain their publication-time evidence. Subsequent
read-only GitHub verification found PR #120 MERGED; no new human acceptance or
review approval is inferred from that state. PR #64 was also merged, and its five
UC07 BDD scenarios now pass under the actual CI selection.

With explicit user authorization, fetched current main and created the separate
`feature/105-acceptance-coverage` worktree at
`a6dc0c6365a09fb2736b0ecafc69196f4d704331`. The task is UC01–UC08 / FR-01–18 /
NFR-02–07 coverage; production API and notification changes remain their owners'
work. Test-first baseline: full pytest 519 passed / 5 skipped; selected BDD
21 passed / 26 skipped; full BDD 21 passed / 26 error, with 80 undefined steps.

Implemented existing-API BDD steps and retained unmet assertions. Selected BDD is
now 43 passed / 4 skipped; full BDD remains 43 passed / 2 failed / 2 error with
7 undefined steps (exit 1). Full pytest is 520 passed / 5 skipped (exit 0), including
the new candidate token/privacy probe in the CI-selected UC02 suite. Ruff and
diff whitespace checks passed. Source hashes, exact commands, skip reasons,
baseline frontend CI evidence and full UC/FR/NFR mapping are in
[DEL-09-02 acceptance coverage](DEL0902_ACCEPTANCE_COVERAGE.md).

**Status: PARTIAL.** Efe owns filtering/pagination #86 and notification dispatch
#90; recruiter read scope requires an explicit decision recorded in
[the decision queue](../../decisions.md#del-09-02--uc06-recruiter-read-scope-13-november-2026).
Real MongoDB/browser/SES/S3 acceptance remains unverified. No test/requirement
assertion was weakened and no production/CI/dependency change was made.

At verification time, no #105 commit, push, PR, Issue update or acceptance checkbox
change had been made. The user subsequently authorized commit, push and a draft PR
with `@bufubro-1` requested as reviewer, explicitly disclosing the remaining full
Behave failures. Independent human review, acceptance and merge authorization
remain pending. The published draft PR will carry the source commit and this evidence.

## Dated addendum — 15 November 2026: #105 / PR #123 corrections

Addressed both requested BDD corrections locally: revoked interviewers now
actually POST an existing scorecard's submit route and leave the complete
application unchanged; unassigned draft denial has separate coverage. The
notification event projection has its own named privacy scenario; actual
message-content privacy retains its original pending assertions under #90.
Updated the completed-assessment fixture to reference its current assessment ID.

User-authorized local integration of verified main `c5cb9ea` produced merge
`a5e56ab`; test/evidence corrections remain uncommitted. Existing #107 work in
the main checkout and unrelated template edits were preserved. No push, PR/Issue
update, acceptance checkbox, dependency or production behavior change occurred.

Fresh actual-CI Behave selection: 44 PASS / 5 skipped, including all five UC07
scenarios. Full Behave: 44 PASS / 2 FAIL / 3 error, 11 undefined steps, no skips.
Full merged pytest in the existing runner image: 818 PASS / 12 skipped (browser,
isolated MongoDB, missing boto3); no live-service acceptance is implied.
Ruff passed. Frontend image check: 75 PASS / 2 FAIL; lint/build passed separately.
Failures, exact commands, source hashes, requirement mapping and accountable
remaining #86/#89/#90/#106 gates are recorded in the
[dated coverage correction](DEL0902_ACCEPTANCE_COVERAGE.md#dated-correction--15-november-2026-pr-123-review-follow-up).
#105 remains PARTIAL, with independent human review and full acceptance pending.

After verification, the user authorized committing/pushing these #105 corrections
and publishing the updated evidence through existing PR #123. The PR records
the published revision and subsequent CI state; no issue closure or main merge
is authorized. The unrelated PR-template edit is excluded from this delivery.
