# SonarQube analysis and mitigation

Course testing deliverable [#76](https://github.com/bufubro-1/HireTrack/issues/76), quality tracking [#103](https://github.com/bufubro-1/HireTrack/issues/103), project review [#213](https://github.com/bufubro-1/HireTrack/issues/213).
Post-fix verification scanned [`e701465`](https://github.com/bufubro-1/HireTrack/commit/e701465d33033f7564b899fa29692e8617a60560) at **10:21 Europe/Istanbul (07:21 UTC) on 24 November 2026**, using the exact same pinned SonarQube Community Build and SonarScanner CLI container digests as the `d4566d3` baseline scan.

## Executed analysis

- Local **SonarQube Community Build 26.11.0.134175** (`sonarqube@sha256:7b2296713a92b8ea0dd7a083a25faadc59376c9a1e6daf2744a89711c54ea1ba`) and **SonarScanner CLI 8.5.0.16571** (`sonarsource/sonar-scanner-cli@sha256:8bb84373f00346f9a579adb7ccb2999f8cd050ab7167fa9ae08a16069de03c84`).
- Indexed **77 files** across `backend/app` (49 Python files) and `frontend/src` (27 TypeScript/TSX files + 1 CSS file), excluding `**/__pycache__/**`, `**/*.test.*`, and `**/*.spec.*`.
- Scanner exit **0**, quality gate status **`PASSED` (`OK`, `caycStatus: compliant`)**. Full sanitized API export: [sonar-evidence.json](sonar-evidence.json).
- Required directly by the [PM tool decision](https://github.com/bufubro-1/HireTrack/issues/103#issuecomment-7015114970) and [CMPE331 syllabus](../../CMPE331/syllabus.md).

## Before / after remediation comparison

| Metric | Baseline (`d4566d3`) | Post-fix (`e701465`, after PR [#235](https://github.com/bufubro-1/HireTrack/pull/235)) | Rating |
|---|---:|---:|---|
| Non-comment lines of code (NCLOC) | 10,825 | **10,984** | — |
| Bugs | 0 | **0** | **A (`1.0`)** |
| Vulnerabilities | 1 (`BLOCKER`) | **0** | **A (`1.0`)** *(was E `5.0`)* |
| Security hotspots | 0 | **0** | **A** |
| Code smells | 4 (`MAJOR`) | **4** (`MAJOR`) | **A (`1.0`)** |
| Duplicated lines density | 3.9% | **3.8%** | — |
| Quality gate status | OK | **OK (`PASSED`)** | — |

---

## Resolved BLOCKER vulnerability (`python:S6437`)

- **Baseline finding:** `python:S6437` (*"Credentials should not be hard-coded"*, `BLOCKER` security vulnerability) at [`backend/app/recruitment.py:102`](../../../backend/app/recruitment.py#L102). The login endpoint previously passed a module-level static bcrypt dummy digest (`_DUMMY_HASH`) to `bcrypt.checkpw` when an account was missing, inactive, or had a malformed stored hash.
- **Implemented mitigation (PR [#235](https://github.com/bufubro-1/HireTrack/pull/235), TDD Red → Green):**
  - Replaced the static `_DUMMY_HASH` literal with `@lru_cache(maxsize=1) def _dummy_hash() -> bytes: return bcrypt.hashpw(secrets.token_bytes(32), bcrypt.gensalt())`, generating a fresh cryptographically random digest once per worker process with the same default work factor (12) used by `create_user`, then discarding the random input immediately.
  - Added TDD unit/API tests in [`backend/tests/test_recruitment_read.py`](../../../backend/tests/test_recruitment_read.py) (verified 2 failing before fix → 15/15 passing after fix) confirming absence of the static literal, process caching, regeneration across cache clears, and constant-work `401 Invalid credentials` handling across unknown, inactive, malformed-hash, and missing-hash accounts.
- **Closure proof:** Verified in the `e701465` SonarQube re-scan: **`vulnerabilities: 0`**, **`security_rating: 1.0` (A)**, and 4/4 green jobs in [GitHub CI run 45345224234](https://github.com/bufubro-1/HireTrack/actions/runs/45345224234).

---

## Remaining non-blocking findings (4 code smells)

All four remaining issues are identical `MAJOR` maintainability findings (`typescript:S8786` — *"Simplify this regular expression to reduce its runtime, as it has super-linear performance due to backtracking"*) on client-side email-format validation regexes:

| File & line | Rule | Disposition |
|---|---|---|
| [`frontend/src/Application.tsx:63`](../../../frontend/src/Application.tsx#L63) | `typescript:S8786` | Non-blocking (`sqale_rating: A`). Client-side UI hint only; server-side validation enforces Pydantic `EmailStr` with `max_length=254`. Follow-up: replace with a linear-time email check in a shared frontend helper (`@magicontroll`). |
| [`frontend/src/CandidateStatus.tsx:68`](../../../frontend/src/CandidateStatus.tsx#L68) | `typescript:S8786` | Same disposition as above. |
| [`frontend/src/LiveUsers.tsx:96`](../../../frontend/src/LiveUsers.tsx#L96) | `typescript:S8786` | Same disposition as above. |
| [`frontend/src/Staff.tsx:32`](../../../frontend/src/Staff.tsx#L32) | `typescript:S8786` | Same disposition as above. |

Runtime code coverage is documented separately in [Code Coverage and Execution Evidence](../coverage/CODE_COVERAGE.md).
