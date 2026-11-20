# Project Charter: HireTrack

## 1. Project Purpose and Objectives

HireTrack is an AI-assisted Applicant Tracking System (ATS) designed to streamline organizational recruitment workflows. The system enables organizations to manage job postings, collect candidate applications, analyze resumes against job requirements, and track applicants throughout a structured recruitment pipeline.

AI will assist recruiters by extracting candidate qualifications and generating job-fit evaluations, while final hiring decisions will remain under human control. The system will also support collaborative interview evaluations, automated applicant notifications, role-based access control, and auditable AI evaluation records.

## 2. Stakeholders & Roles

* **Product Owner:** Efe Emin Uzundemir
* **Software Engineering Team:**
    * **Oğuzhan Yıldırtan:** Workflow Engineer — Responsible for applicant workflow and state transitions, scorecard assignment rules, and event-driven notification mechanisms.
    * **Efe Emin Uzundemir:** Project Manager & Backend/Data Architect — Responsible for project coordination, RESTful API architecture, MongoDB data modeling, aggregation pipelines, authentication, authorization, and Role-Based Access Control (RBAC).
    * **Barkın Yılmaz:** Frontend Engineer — Responsible for the candidate application portal, HR recruitment board, interviewer evaluation interfaces, and client-side state management.
    * **Kaan Efe Taş:** AI Pipeline Engineer — Responsible for PDF resume processing, LLM-assisted candidate analysis, job-matching and scoring mechanisms, asynchronous AI processing, and AI output audit logging.
    * **Umut Ergin Kaya:** QA & Test Automation Engineer — Responsible for automated unit and integration testing, BDD functional test suites, test coverage monitoring, and mock service infrastructure.
    * **Emirhan Sandal:** DevOps & Cloud/Security Engineer — Responsible for GitHub Projects management, CI/CD pipelines, cloud deployment, object storage infrastructure, static code quality analysis, security configuration, and performance testing.
* **GH Repo/Project URL:** https://github.com/bufubro-1/HireTrack

All team members will be added to the repository as contributors using their individual GitHub accounts. Where possible, GitHub usernames will clearly correspond to real names. If a username does not clearly identify a contributor, the mapping between the GitHub username and the team member's real name will be documented in the repository README.

**Role decision (18 October 2026):** Efe Emin Uzundemir confirmed that he owns project management and Oğuzhan Yıldırtan owns workflow engineering. This aligns the charter with the [personnel plan](../PERSONEL_PLAN.md).

## 3. Project Scope

### Project domain

HireTrack operates in the **Human Resources Technology (HRTech)** and **Talent Acquisition** domain.

Possible customers include mid-sized technology companies, software consulting companies, fast-growing startups, and other organizations that require a structured and auditable recruitment process.

Key users of the system include:

* **Candidates / Applicants:** Submit applications, upload resumes, and receive recruitment status notifications.
* **HR Recruiters:** Create job postings, review applicants, manage recruitment pipelines, and review AI-assisted candidate evaluations.
* **Hiring Managers:** Review shortlisted candidates and participate in recruitment decisions.
* **Technical Interviewers:** Evaluate candidates through structured interview scorecards and provide technical feedback.
* **System Administrators:** Manage user roles, permissions, and system-level configuration.

### In-Scope

* **Job Requisition Management:** Creating, updating, and publishing job openings with customizable qualification requirements.
* **Candidate Application & Resume Ingestion:** Allowing applicants to submit their information and upload PDF resumes through a web-based application portal.
* **AI-Assisted Resume Analysis:** Extracting structured candidate information from resumes and comparing qualifications with job requirements.
* **Candidate Matching & Gap Analysis:** Producing AI-assisted qualification assessments and job-fit scores to support recruiter evaluation.
* **State-Driven Recruitment Pipeline:** Managing applicant status transitions such as Applied, Screened, Technical Interview, Offer, and Rejected through a controlled workflow.
* **Collaborative Interview Scorecards:** Providing structured evaluation forms for interviewers to score candidates and submit feedback.
* **Automated Applicant Notifications:** Sending status-related email notifications when important recruitment events or stage transitions occur.
* **Role-Based Access Control:** Restricting system functionality according to user roles such as recruiter, hiring manager, interviewer, and system administrator.
* **AI Output Auditing:** Recording AI-generated evaluations, parsing anomalies, and detected discrepancies for traceability and human review.

### Out-of-Scope

* **Live Video Interview Hosting:** HireTrack will not provide built-in video conferencing or streaming. External meeting platforms may be used instead.
* **Payroll & Post-Hire Onboarding:** Payroll management, employee onboarding, benefits administration, and employment contract management are excluded.
* **Multi-Tenant SaaS Billing:** Subscription management, payment gateway integration, and enterprise billing functionality are excluded.
* **Autonomous Hiring Decisions:** AI-generated assessments will only assist human decision-makers. HireTrack will not autonomously reject candidates or issue job offers.

## 4. Technology Stack

### Backend Stack

* **Language / Runtime:** Python
* **Web Framework:** FastAPI
* **Database:** MongoDB Atlas
* **Authentication & Authorization:** JWT, Passlib/Bcrypt, Role-Based Access Control (RBAC)
* **Cloud Provider:** Amazon Web Services (AWS); provider decision dated 6 November 2026
* **Object Storage:** Private object storage on AWS; S3 is an option pending service and upload-contract review
* **API Hosting:** AWS; EC2 or ECS with Fargate remains an open service decision
* **Secrets & Operational Logs:** AWS capabilities required; specific services, region, IAM design and budget remain open
* **Email Service:** Resend / SendGrid
* **Testing:** Pytest and Behave
* **Static Code Quality:** SonarCloud
* **Performance Testing:** k6
* **CI/CD:** GitHub Actions

### Frontend Stack

* **Framework:** React with TypeScript
* **Build Tool:** Vite
* **Styling:** Tailwind CSS
* **UI Icons:** Lucide Icons
* **State Management:** Zustand
* **Kanban Drag-and-Drop:** @hello-pangea/dnd
* **HTTP Client:** Axios
* **Frontend Hosting:** AWS; hosting service, HTTPS and SPA routing configuration remain open

### AI Stack

* **Large Language Model APIs:** OpenAI API and/or Google Gemini API will be used for AI-assisted resume analysis, extraction of candidate qualifications, comparison of candidate profiles with job requirements, and generation of structured evaluation outputs.
* **Document Processing:** PyMuPDF / pypdf will be used to extract textual content from uploaded PDF resumes before AI processing.
* **Structured Output Validation:** Pydantic will be used to validate and enforce the expected structure of AI-generated outputs.
* **AI Audit Logging:** AI-generated evaluations, parsing anomalies, discrepancies, and relevant processing metadata will be stored in MongoDB for traceability and human review.
* **AI-Assisted Development:** The team may use tools such as ChatGPT, OpenAI Codex, GitHub Copilot, and Google Gemini during software development. These tools may assist with requirement analysis, architecture discussions, code generation, refactoring, debugging, testing, and technical documentation.
* **AI-Assisted Testing:** Generative AI tools may be used to propose unit tests, BDD scenarios, mock data, edge cases, and test cases based on the system requirements.
* **AI-Assisted Code Review:** AI tools may assist developers in identifying possible bugs, duplicated logic, maintainability issues, and common security problems. All AI-generated suggestions will be manually reviewed before being incorporated into the project.
* **Responsible AI Usage:** AI-generated code will not be accepted without developer review and testing. Developers remain responsible for understanding the code they commit, and sensitive information such as passwords, API keys, credentials, and private user data will not be intentionally shared with public AI services.

**Historical hosting decision (18 October 2026; superseded for future planning on 6 November):** Efe Emin Uzundemir approved Cloud Run as the API hosting baseline in the Week 3 planning review. This records the prior platform choice, not a connected Atlas deployment or staging acceptance.

**AWS transition decision (6 November 2026 — AWS-DOC-01):** The user directed the move from GCP to AWS and confirmed that individual AWS service choices remain open. The [AWS transition record](../architecture/AWS_TRANSITION.md) defines ownership, options, risks and acceptance gates. Efe coordinates; Emirhan prepares cloud/security and cost proposals, with the relevant API, frontend, AI and QA owners reviewing the impact. MongoDB Atlas, AI/email provider decisions, product scope and human hiring authority remain unchanged. The existing manual GCP workflow and GCS-specific OpenAPI upload draft are retained dependencies, not evidence of AWS readiness. Code, CI, live resources, data migration and GCP shutdown are separate work. This decision does not claim team review, deployment or product acceptance.

**Execution schedule update (6 November 2026 — AWS-PLAN-02):** The user targets AWS setup completion today and reports implementation underway. The [project plan](../PROJECT_PLAN.md) now schedules AWS-01 setup/current-version staging for 6 November, AWS-02 upload integration through 13 November and AWS-03–05 testing, demo/rollback and final delivery through 30 November. PERT/Gantt and the personnel/WBS plans reference the same tasks. These are delivery targets, not completed deployment or product acceptance; service choices still require Efe/Emirhan's recorded decisions. Course deadlines and product scope remain unchanged.

## 5. Project Milestones

| Deliverable | Deadline |
|---|---|
| Project Charter | 02.10.2026 23:59 |
| Requirements Definition Report | 11.10.2026 23:59 |
| Requirement Analysis Report | 18.10.2026 23:59 |
| Software Design Report | 15.11.2026 23:59 |
| Software Testing Report | 29.11.2026 23:59 |
| Codebase | 30.11.2026 23:59 |
| Presentation | TBA (see sched.) |

**Schedule update (19 November 2026):** The Software Testing Report deadline was postponed from `22.11.2026 23:59` to `29.11.2026 23:59` per PM confirmation.
