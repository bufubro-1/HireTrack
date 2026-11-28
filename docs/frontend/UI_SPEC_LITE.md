# ApplicationName: HireTrack

Description:
An AI-assisted applicant tracking system for discovering job openings, submitting applications, reviewing candidates, and collecting interview evidence. AI assessments are advisory; authorized people make all hiring, offer, and rejection decisions.

This English UI Spec Lite document follows the [instructor-provided educational guide](<UI_Spec_Lite_Guide(2).md>). It is a readable input for AI-assisted mockup tools and a specification of the current design proposal. It describes intended UI actions; each screen's Notes identifies prototype limitations and unresolved decisions. The existing [interactive mockup](../../frontend/public/mockups/index.html) uses fictional data and makes no network submissions or persistent writes.

Actors:
- Candidate: browses published openings and submits an application.
- Recruiter: manages openings, reviews authorized applications, and initiates permitted human transitions.
- Hiring Manager: reviews relevant applications and interview evidence; initiates transitions only within authorized scope.
- Interviewer: reviews assigned interviews and provides structured evidence.
- Administrator: manages internal access and permitted opening operations; account-management screens are outside this mockup package. Administrator status does not grant pipeline-transition permission.

Style:
- Desktop-first, responsive web interface.
- Light Theme; simple, functional, and consistent.
- White Cards and Panels on a pale background, dark readable text, restrained teal primary actions.
- Sidebar navigation for the design-review canvas; production navigation is restricted by role.
- Clearly labeled controls, visible focus, semantic headings, keyboard access, and readable error messages.
- English design copy. The product retains English-default and Turkish-language support; employer-authored content is not automatically translated.
- No unrelated candidate data, raw prompts, credentials, or hidden AI decisions.

Owner: Barkın Yılmaz — Frontend Engineer. Original date: 16 October 2026. Week 4 alignment: 1 November 2026. Status: UI specification prepared; shared contract and formal team acceptance remain pending.

References: [Requirements](../REQUIREMENTS.md), [use cases](../requirements/USE_CASES.md), [analysis](../ANALYSIS.md), [API contract](../../api/openapi.yaml), [design brief](MOCKUP_BRIEF.md), and [weekly delivery summary](../reports/barkin/WEEK_02_BARKIN.md).

---

# Screen: Open roles

## Purpose
Help candidates find published job openings and choose a role to inspect.

## Layout
Sidebar and Single Column. Header above a short introduction; search Toolbar above vertically stacked job Cards; Footer below the content. On narrow screens, review navigation wraps above the content.

## Components
- Header and introductory Label.
- Search Box for job titles or skills.
- Dropdown for location.
- Label showing the opening count.
- Card per role: title, employment type, location, qualification Labels, and View role Button.
- Panel for loading, empty, and service-error states.
- Design-review Dropdown for inspecting these states.

## Actions
- Search roles by title or skill.
- Select a location filter.
- Open a role's details.
- Clear filters or retry after an error where supported by the product.

## Navigation
Entry screen for public candidates. View role leads to Role detail. Review Sidebar links expose other prototype screens, without granting product access.

## User Flow
Open roles → inspect or search openings → choose a role → view Role detail.

## Notes
FR-03; UC-02. Mockup fragment: `#careers`. Search and state inspection work on synthetic cards. Location filtering and the count are illustrative, not connected to a backend. The detail links use one fixed Frontend Engineer example. No draft or closed opening should appear in the live public list.

---

# Screen: Role detail

## Purpose
Explain a role's responsibilities and qualifications before the candidate starts an application.

## Layout
Sidebar and Two Columns. Main Panel contains the role description and qualification lists; a secondary Card contains the application entry. Stack the columns on smaller screens.

## Components
- Back to all roles Button.
- Header with job title, location, and employment Label.
- Panel for description, required qualifications, and preferred qualifications.
- Application-entry Card and Start application Button.

## Actions
- Read role information.
- Return to the opening list.
- Start an application for the displayed role.

## Navigation
Open roles → Role detail → Application. Back returns to Open roles.

## User Flow
Read description → compare required and preferred qualifications → choose Start application.

## Notes
FR-02–FR-03; UC-02. Fragment: `#job`. The mockup uses a fixed published sample role. No candidate registration screen is assumed. The live product must handle unknown or unpublished roles; the mockup is not an access check.

---

# Screen: Application

## Purpose
Collect the minimum contact information and PDF resume selection needed for one application.

## Layout
Wizard, step 1 of 3, with Two Columns. Contact/resume Panel on the left; role context and next-step guidance on the right. Collapse to Single Column on small screens.

## Components
- Header, Back to role Button, and progress Labels.
- Required full-name Textbox and email Textbox.
- Optional phone Textbox.
- File Upload presentation with PDF filename and Change PDF Button.
- Required-field Labels and inline error Labels.
- Review application Button.
- Design-review Dropdown for default and validation-error examples.

## Actions
- Enter contact details and select or replace a PDF in the intended product.
- Inspect field-validation examples.
- Continue to review or return to the role.

## Navigation
Role detail → Application → Application review. Back returns to Role detail.

## User Flow
Enter name and email → optionally enter phone → choose PDF → correct validation errors if present → review application.

## Notes
FR-03–FR-05; UC-02. Fragment: `#application`. The prototype does not open or read files. Review uses fixed sample values; typed text is not transferred or saved. Live contact constraints follow CandidateContact in OpenAPI. PDF limits and upload security/finalization must be aligned by their owners; the mockup does not silently settle conflicting documents. AI results are not shown to candidates.

---

# Screen: Application review

## Purpose
Let the candidate verify contact information and the selected resume before an explicit submission.

## Layout
Wizard, step 2 of 3, with Two Columns. Summary Card on the left; submission guidance Card on the right.

## Components
- Header and progress Labels.
- Panel listing role, full name, email, optional phone, and PDF filename.
- Edit details and Submit application Buttons.
- Status/error Panel for submitting, submission failure, and upload failure.
- Check submission and retry or Retry resume upload Button in recovery examples.
- Design-review Dropdown to inspect submission states.

## Actions
- Review details and return to the Application screen to edit.
- Explicitly submit in the intended product.
- Wait while submission is in progress; prevent duplicate action.
- Recover from failure without blindly creating a second application.
- Retry only the upload when the application already exists.

## Navigation
Application → Application review → Confirmation. Edit details returns to Application.

## User Flow
Review summary → edit if needed → submit once → wait → inspect confirmation or recover from the relevant failure.

## Notes
FR-03–FR-05; UC-02. Fragment: `#application-review`. Values are fixed fictional content. Submit opens only an illustrated confirmation. Retry Buttons show notices, not requests. The live service's application-scoped upload authorization must remain private and must not be displayed here. Retry/idempotency details remain shared-contract work.

---

# Screen: Confirmation

## Purpose
Confirm receipt and communicate the next step without implying an AI hiring decision.

## Layout
Wizard, step 3 of 3, followed by a centered Single Column Card.

## Components
- Header and progress Labels.
- Success Label and Application received heading.
- Role Label and Applied stage Label.
- Next-step Panel.
- Explore other roles Button.
- Visible prototype-only notice.

## Actions
- Read the confirmation and expected follow-up.
- Return to the public role list.

## Navigation
Application review → Confirmation → Open roles.

## User Flow
Receive successful submission result → see Applied stage → understand human review and notifications → optionally browse other roles.

## Notes
FR-03, FR-05, FR-09; UC-02. Fragment: `#submitted`. This is a synthetic success layout, not proof of a saved application or uploaded file. Parsing/AI failure must not delete an accepted application. No email, database write, or recruitment decision occurs in the prototype.

---

# Screen: Staff sign in

## Purpose
Provide entry to the internal recruitment workspace using an administrator-provisioned account.

## Layout
Single Column with a centered login Card. The design-review Sidebar remains separate from product authentication.

## Components
- Header and short introduction.
- Work-email Textbox and password Textbox.
- Preview job-management and assigned-interviewer navigation Buttons; authentication-state selector.
- Internal-account guidance Label.

## Actions
- Enter internal credentials and sign in in the intended product.
- Open the fictional recruiter workspace without submitting credentials in the prototype.

## Navigation
Staff entry → Staff sign in → authorized role workspace. Interviewer navigation is assignment-scoped in the intended product.

## User Flow
Open staff entry → enter credentials → submit → wait for authentication → enter the authorized workspace or correct an error.

## Notes
FR-16; NFR-03. Fragment: `#login`. The mockup does not authenticate; do not enter real passwords. No public signup or password-reset flow is invented. The selector illustrates default, signing-in, invalid-credential, expired-session, access-denied and service-error states. React live login routes recruiter/administrator to job management. The intended overview remains a later live integration; demo overview is available.

---

# Screen: Recruiter overview

## Purpose
Summarize open roles and application-review work for authorized internal users.

## Layout
Sidebar and Dashboard. Four metric Cards above a recent-applications Table; supporting guidance Panel below.

## Components
- Header and Create opening Button.
- Cards for published openings, applications, awaiting screening, and technical interviews.
- Recent-applications Table with candidate, role, stage, AI-processing status, date, and review action.
- View all applications Button.

## Actions
- Inspect counts and recent records.
- Open an individual candidate review.
- Open all applications or opening management.

## Navigation
Staff sign in → Recruiter overview → Job management, Applications, or Candidate and AI review.

## User Flow
Inspect workload → select an application or opening task → continue to its detailed screen.

## Notes
FR-11; UC-06. Fragment: `#overview`. Counts and records are fictional and independent of the candidate-entry form. Relevant hiring-manager and operational access must be checked by the server. The overview does not rank candidates or make decisions.

---

# Screen: Job management

## Purpose
Define an opening and distinguish required from preferred qualifications before publication.

## Layout
Sidebar and Two Columns. Requisition form Panel on the left; publication-checklist Card on the right.

## Components
- Header.
- Textboxes for title, location, and employment type.
- Multiline Textboxes for description and required/preferred qualifications.
- Save draft Button in the form; separate Publish job action in the Draft saved preview.
- Publication-checklist Labels showing Draft → Published → Closed.

## Actions
- Enter and revise opening details.
- Save a draft or publish an opening in the intended product.
- Review publication prerequisites.

## Navigation
Recruiter overview → Job management. Review Sidebar returns to Overview or Applications.

## User Flow
Enter role details → separate required and preferred qualifications → check the content → save draft → inspect saved draft → explicitly publish.

## Notes
FR-01–FR-02; UC-01. Fragment: `#requisitions`. Prototype Buttons display notices only. A state selector illustrates draft form, loading, empty, saved draft, published, session expiry, access denial, validation rejection and uncertain network outcome. No automatic mutation retry occurs. Current live API slice limits management to recruiter/administrator; hiring-manager resource access remains subject to shared review. Draft/published/closed listing, editing, and closing exist in the separate React demo but are not all illustrated on this single mockup canvas; do not mistake the canvas for full feature coverage. Live editing/closing are not exposed in the Week 4 frontend increment. A 401 ends the React session, 403 hides management controls, and 422 preserves entered form values. Cancellation does not guarantee server rollback. Backend validation and permission enforcement remain required.

---

# Screen: Applications

## Purpose
Help recruiters and relevant hiring managers find applications within their authorized scope.

## Layout
Sidebar and Single Column. Filter Toolbar and result count above a Table. Empty-result Panel replaces the absence of matching rows.

## Components
- Header and advisory guidance Panel.
- Role and stage Dropdowns.
- Newest-first Label and result-count Label.
- Table of candidate identity, application reference, role, stage, AI-processing state, receipt date, and review Button.
- No matching applications Panel and Clear filters Button.

## Actions
- Filter by role and stage.
- Read the resulting count.
- Clear filters after an empty result.
- Open the selected candidate's detail.

## Navigation
Recruiter overview → Applications → Candidate and AI review. Candidate-detail Back returns here.

## User Flow
Open applications → choose filters → inspect matching records → select a candidate or clear filters.

## Notes
FR-11; UC-06. Fragment: `#candidates`. Filtering works on four fixed synthetic records. Each row opens its corresponding sample identity/state. Newest-first is the sample ordering, not an AI ranking feature. Failed/uncertain processing never implies an unsuitable candidate.

---

# Screen: Candidate and AI review

## Purpose
Combine candidate/application context with advisory assessment information for human review.

## Layout
Sidebar and Two Columns. Profile, assessment, and human-review Panels in the main column; application context and traceability Cards in the secondary column. Expandable metadata Panel uses a native disclosure control.

## Components
- Back to applications Button and candidate/role/application Header.
- Current-stage Label.
- Profile Panel.
- Advisory assessment Panel with an illustrative fit-rating Label, explanation, gaps, and uncertainty where appropriate.
- Processing-state Label and design-review Dropdown.
- Contact, resume-reference, and traceability Panels.
- Processing metadata disclosure and Review pipeline actions Button.

## Actions
- Review role-specific profile and assessment evidence.
- Inspect Completed, Pending, Processing, Failed, and Uncertain layouts.
- Expand minimal processing metadata.
- Continue to human pipeline review or return to applications.

## Navigation
Applications or Pipeline → Candidate and AI review → Pipeline. Selected candidate context is preserved in these detail links.

## User Flow
Select candidate → verify role and stage → inspect evidence and uncertainty → manually review remaining questions → choose whether to inspect permitted human actions.

## Notes
FR-06–FR-08, FR-18; UC-03. Fragment: `#assessment`, with an optional synthetic candidate parameter. The 82/100 example is fictional, not computed model output or a hiring recommendation. Failed/uncertain examples display no numeric rating. State inspection changes a visual example, not the record. Candidates have no access to internal AI output. No raw prompt, token, or provider response appears.

---

# Screen: Pipeline

## Purpose
Show application stages and let an authorized human inspect a permitted transition before acting.

## Layout
Sidebar with a five-column board, followed by a transition-review Panel. The board scrolls horizontally on narrow screens; no drag interaction is assumed.

## Components
- Header and human-control guidance Panel.
- Columns for Applied, Screened, Technical Interview, Offer, and Rejected.
- Candidate Cards with role and processing Labels.
- Candidate and target-stage Dropdowns.
- Optional reason Textbox.
- Review proposed change Button and live preview Label.

## Actions
- Open a candidate from a stage Card.
- Choose the candidate and an allowed target for inspection.
- Enter optional context and review the proposed change.

## Navigation
Candidate and AI review → Pipeline → Candidate and AI review. The review Sidebar also opens the board directly.

## User Flow
Inspect current stage → select candidate → choose a permitted target → review context and change summary → require an explicit authorized human action in the eventual product.

## Notes
FR-09–FR-11, FR-15; UC-04. Fragment: `#pipeline`. Layout follows the current workflow proposal: Applied → Screened/Rejected; Screened → Technical Interview/Rejected; Technical Interview → Offer/Rejected; Offer and Rejected terminal. Only recruiter/relevant hiring-manager actors may initiate transitions; server scope checks are authoritative. Prototype review never moves Cards, sends notifications, saves reasons, or creates decisions/audit events. Draft workflow review does not establish final team approval.

---

# Screen: Assigned interviews

## Purpose
Show interview work assigned to the current interviewer without exposing unrelated candidates.

## Layout
Sidebar and Single Column with assignment Cards and an assignment-state Panel.

## Components
- Header and evidence-only guidance Panel.
- Assignment Card with candidate, role, application reference, stage, interviewer identity, assignment status, and scorecard status.
- Open scorecard Button.
- No assignments and Access restricted Panels.
- Design-review Dropdown for Assigned, No assignments, and Access denied.

## Actions
- Inspect assigned work.
- Open a scorecard for an active assignment.
- Inspect empty and denied states.

## Navigation
Authorized interviewer workspace → Assigned interviews → Interview scorecard.

## User Flow
Open assigned work → verify candidate and assignment context → open the associated scorecard.

## Notes
FR-12; UC-05. Fragment: `#interviews`. Only Sample Candidate C is illustrated. Interview dates, meeting links, and unrelated reviewers' feedback are not invented. Real assignment verification belongs to the server. Prototype navigation is not authentication and grants no access rights.

---

# Screen: Interview scorecard

## Purpose
Capture structured, job-relevant interview evidence and written limitations without making a hiring decision.

## Layout
Sidebar and Two Columns. Evaluation Panel in the main column; assignment context and guidance Cards in the secondary column.

## Components
- Back to assigned interviews Button and application Header.
- Field group with criterion Labels and Rating pending Labels.
- Required written-feedback Textbox.
- Optional uncertainty/limitations Textbox.
- Preview submission check Button and Preview submission result Button.
- Status/error Panel and design-review Dropdown.

## Actions
- Enter fictional written evidence and limitations in the prototype.
- Inspect default, validation, submitting, submitted, submission-error, assignment-denied, and stage-changed states.
- Review the illustrative result.
- Return to assignments.

## Navigation
Assigned interviews → Interview scorecard → Scorecard result. Back returns to Assigned interviews.

## User Flow
Verify active assignment and stage → assess agreed criteria → write supporting feedback → inspect validation → explicitly submit in the intended product → view result or recover from an error.

## Notes
FR-13; UC-05. Fragment: `#scorecard`. Efe/Oğuzhan must define the criterion names, numerical scale, and required ratings; no arbitrary 1–5 scale is implemented. A removed assignment or changed stage blocks submission in the illustrated state. Text remains while inspecting failure states on the current page, but navigation/reload discards it. Nothing is sent or persisted; result navigation uses a fixed example.

---

# Screen: Scorecard result

## Purpose
Confirm that interview evidence belongs to the correct application and interviewer, without implying a pipeline change.

## Layout
Sidebar and centered Single Column confirmation Card.

## Components
- Header and success Label.
- Application, interviewer, and fictional submission-time Labels.
- Stage-preservation guidance Panel.
- Back to assigned interviews Button.
- Prototype-only notice.

## Actions
- Read the submission-result context.
- Return to assigned work.

## Navigation
Interview scorecard → Scorecard result → Assigned interviews.

## User Flow
Receive submission result → verify application/interviewer context → see that Technical Interview remains unchanged → return to assigned work.

## Notes
FR-13, FR-18; UC-05. Fragment: `#scorecard-result`. The screen is a fictional success state, not a saved record or notification. No hiring decision occurs. Editing, resubmission, and revision policy await shared agreement; no silent overwrite is assumed.

---

# Screen: Recruiter scorecard review

## Purpose
Let authorized recruiters and relevant hiring managers inspect submitted interview evidence alongside other application information.

## Layout
Sidebar and Two Columns. Interview evidence Panel on the left; authorized-review guidance Card on the right.

## Components
- Candidate/role/application Header.
- Interviewer, submission-time, and Submitted Labels.
- Structured-rating rows with pending-rubric and Not assessed Labels.
- Written-feedback and limitations Panels.
- Missing-evidence guidance Panel.
- View this candidate Button.

## Actions
- Read submitted evidence and its author/time context.
- Distinguish unassessed criteria from a zero rating.
- Return to the same candidate's profile and advisory AI review.

## Navigation
Authorized recruitment review → Recruiter scorecard review → Candidate and AI review for DEMO-03. The mockup review Sidebar provides direct access to this sample layout.

## User Flow
Verify candidate and interviewer → read ratings/placeholders and written evidence → inspect limitations → compare with the role/resume → make any later decision through a separate authorized human workflow.

## Notes
FR-14; UC-05. Fragment: `#review`. The fixture matches Sample Candidate C. There is no average score, threshold, automatic offer/rejection, or access to another reviewer's form from the interviewer screens. Administrator assignment/review scope, final rubric, and correction policy remain unresolved shared decisions.
