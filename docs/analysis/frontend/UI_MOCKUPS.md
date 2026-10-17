# HireTrack — UI Mockup Gallery

**Date:** 17 October 2026. **Status:** Static documentation views derived from Barkın Yılmaz's [interactive prototype](../../../frontend/public/mockups/index.html) and [UI Spec Lite](UI_SPEC_LITE.md), which follows the [instructor's educational guide](../../UI_Spec_Lite_Guide(2).md); formal team review pending. These are **PlantUML Salt wireframes**, not browser screenshots, implemented pages, or live service results. All examples use fictional data.

The gallery covers all 15 prototype navigation views plus three important failure/uncertainty states. Editable source is [UI_WIREFRAMES.puml](UI_WIREFRAMES.puml). Each figure is embedded below so this Markdown file can be converted to a standalone PDF without relying on an interactive browser. The same gallery is included in the [Requirement Analysis Report](../../reports/REQUIREMENTS_ANALYSIS_REPORT.md) to keep the syllabus report self-contained.

| Persona | Views | Requirement/use case |
|---|---|---|
| Candidate | Open roles, role detail, application, review, confirmation, recovery | FR-02–FR-05 / UC-02 |
| Internal sign-in | Staff sign-in | FR-16 |
| Recruiter / relevant manager | Overview, requisition, applications, advisory assessment, pipeline, scorecard review | FR-01–FR-02, FR-06–FR-11, FR-14 / UC-01, UC-03, UC-04, UC-06 |
| Assigned interviewer | Assignments, scorecard, result, access-denied state | FR-12–FR-14 / UC-05 |

## Candidate experience

### 1. Open roles

![Open roles UI wireframe](../rendered/UI_CAREERS.svg)

Published openings only; search, location filtering, and loading/empty/error states are part of the [source specification](UI_SPEC_LITE.md).

### 2. Role detail

![Role detail UI wireframe](../rendered/UI_ROLE.svg)

Required and preferred qualifications remain distinct. Candidate membership is not required.

### 3. Application form

![Application form UI wireframe](../rendered/UI_APPLICATION.svg)

The form requests only minimum contact and a PDF. It does not expose an AI assessment.

### 4. Application review

![Application review UI wireframe](../rendered/UI_APPLICATION_REVIEW.svg)

Review and explicit submission are separate from data entry.

### 5. Confirmation

![Application confirmation UI wireframe](../rendered/UI_CONFIRMATION.svg)

The application begins in `Applied`; no real application is created by the prototype.

### 6. Submission or upload recovery

![Application recovery UI wireframe](../rendered/UI_APPLICATION_ERROR.svg)

A failed upload does not erase a previously created application. Retry must avoid a duplicate submission.

## Internal sign-in and recruiter experience

### 7. Staff sign-in

![Staff sign-in UI wireframe](../rendered/UI_LOGIN.svg)

There is no public internal-user registration.

### 8. Recruitment overview

![Recruitment overview UI wireframe](../rendered/UI_OVERVIEW.svg)

Counts and records are synthetic and scoped to the authorized user.

### 9. Job management

![Job requisition UI wireframe](../rendered/UI_REQUISITION.svg)

The example shows a recruiter-owned draft/publication layout; a hiring manager does not gain editing permission from this illustration.

### 10. Applications

![Applications list UI wireframe](../rendered/UI_APPLICATIONS.svg)

Job/stage filters apply only to authorized applications. Processing status is not a candidate ranking.

### 11. Candidate and advisory AI review

![Advisory assessment UI wireframe](../rendered/UI_ASSESSMENT.svg)

The example rating is fictional; criterion evidence and uncertainty must be visible. AI never makes a hiring decision.

### 12. Uncertain or failed AI result

![Uncertain assessment UI wireframe](../rendered/UI_ASSESSMENT_UNCERTAIN.svg)

No numeric rating appears when all criteria are unknown. Human review remains possible after AI failure.

### 13. Human pipeline review

![Human pipeline UI wireframe](../rendered/UI_PIPELINE.svg)

Only a recruiter or relevant hiring manager can request an allowed transition. The wireframe does not implement one.

## Interviewer and scorecard experience

### 14. Assigned interviews

![Assigned interviews UI wireframe](../rendered/UI_INTERVIEWS.svg)

Interviewers only see assigned work. Empty and denied states are explicit.

### 15. Scorecard form

![Interviewer scorecard UI wireframe](../rendered/UI_SCORECARD.svg)

Criterion names and rating scale are placeholders until the shared scorecard contract is approved.

### 16. Scorecard result

![Scorecard result UI wireframe](../rendered/UI_SCORECARD_RESULT.svg)

Submitting feedback leaves the application in `Technical Interview`; it does not create an offer or rejection.

### 17. Recruiter scorecard review

![Scorecard review UI wireframe](../rendered/UI_SCORECARD_REVIEW.svg)

The reviewer sees interviewer identity, time, ratings, and written evidence within scope.

### 18. Assignment or stage denial

![Scorecard denied UI wireframe](../rendered/UI_SCORECARD_DENIED.svg)

An unassigned interviewer or one facing a changed stage cannot submit or inspect protected candidate details.

## Review boundary

The companion [interactive prototype](../../../frontend/public/mockups/index.html) contains richer states and is owned by Barkın; these wireframes are static report renditions, not a replacement for his source or an assertion of additional approvals. Candidate AI results are excluded under Kaan W2-D04a. PDF numeric limits, AI provider details, and workflow rules are documented in the analysis report and their owner records; mockup labels must not be treated as API implementation evidence.
