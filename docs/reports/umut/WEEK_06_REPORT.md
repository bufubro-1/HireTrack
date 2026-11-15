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
