# HireTrack — Week 4 AI/PDF QA Report

**QA Owner:** Umut  
**Date:** 26 October 2026  
**Branch:** `umut_feat`  
**Scope:** AI/PDF test coverage review and boundary testing

## 1. Objective

Review the existing AI/PDF test suite, execute the tests locally, identify missing boundary scenarios, and extend QA coverage without modifying the AI implementation.

## 2. Existing Test Coverage

The existing AI/PDF suite contains 37 passing tests across five areas:

| Area | Tests | Result |
|---|---:|---|
| Personal data masking | 5 | PASS |
| PDF validation and extraction | 12 | PASS |
| AI provider and audit | 4 | PASS |
| OpenAPI schema compatibility | 9 | PASS |
| AI scoring and uncertainty | 7 | PASS |
| **Total** | **37** | **PASS** |

## 3. Additional QA Tests

Added `backend/tests/ai/test_pdf_qa_boundaries.py` with eight tests.

### File validation

- Empty file rejection
- Incomplete PDF signature rejection
- Acceptance at exactly 5,000,000 bytes
- Rejection at 5,000,001 bytes

### Text extraction boundaries

| Extracted text length | Expected status | Expected anomaly |
|---|---|---|
| 49 characters | FAILED | PDF_NO_TEXT |
| 50 characters | UNCERTAIN | PDF_LOW_TEXT_QUALITY |
| 199 characters | UNCERTAIN | PDF_LOW_TEXT_QUALITY |
| 200 characters | COMPLETED | None |

All eight additional tests passed.

## 4. Execution Evidence

**Environment:** Windows, Python 3.14.0, pytest 8.4.2

**Command:**

`.\.venv\Scripts\python.exe -m pytest tests/ai -q`

**Result:**

- 45 passed
- 0 failed
- 1 non-blocking StarletteDeprecationWarning
- Execution time: 2.32 seconds

The original 37 tests and eight additional QA tests passed together.

## 5. Coverage Limitations and Follow-up

The passing results verify the tested functions and synthetic PDF scenarios. They do not establish complete end-to-end AI/PDF acceptance.

Further review is recommended for:

- Correct Turkish character preservation in extracted text
- AI/PDF integration through actual API endpoints
- Real-world PDF layout and encoding variations using appropriately sanitized test documents
- Failure handling and access-control behavior at the API layer
- Python 3.12 CI execution and compatibility

The existing Turkish-language test should also be reviewed for possible character-encoding issues.

## 6. QA Conclusion

**Result: PASS for the executed AI/PDF test suite and additional boundary tests.**

The QA review added eight passing boundary tests and confirmed 45 passing AI/PDF tests in the local Python 3.14 environment.

This is a test-coverage improvement, not final approval of the complete AI/PDF workflow. Remaining integration and compatibility checks should be tracked separately.