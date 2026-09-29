# Project Charter: HireTrack

## 1. Project Purpose and Objectives

HireTrack is an AI-assisted Applicant Tracking System (ATS) designed to streamline and improve organizational recruitment workflows. The system will enable organizations to manage job postings, collect candidate applications, analyze resumes against job requirements, and track applicants throughout a structured recruitment pipeline.

AI will be used to assist recruiters by extracting candidate qualifications and generating job-fit evaluations, while final hiring decisions will remain under human control. HireTrack will also support collaborative interview evaluations, automated applicant notifications, role-based access control, and auditable AI evaluation records.

## 2. Stakeholders & Roles

* **Product Owner:** Efe Emin Uzundemir

* **Software Engineering Team:**
   * **Efe Emin Uzundemir:** Backend & Data Architect — Responsible for RESTful API architecture, MongoDB data modeling, aggregation pipelines, authentication, authorization, and Role-Based Access Control (RBAC).
   * **Oğuzhan Yıldırtan:** Project Manager & Workflow Engineer — Responsible for project coordination, GitHub Projects management, applicant workflow and state transitions, and event-driven notification mechanisms.
  * **Barkın Yılmaz:** Frontend Engineer — Responsible for the candidate application portal, HR recruitment board, interviewer evaluation interfaces, and client-side state management.
  * **Kaan Efe Taş:** AI Pipeline Engineer — Responsible for PDF resume processing, LLM-assisted candidate analysis, job-matching and scoring mechanisms, asynchronous AI processing, and AI output audit logging.
  * **Umut Ergin Kaya:** QA & Test Automation Engineer — Responsible for automated unit and integration testing, BDD/Cucumber functional test suites, test coverage monitoring, and mock service infrastructure.
  * **Emirhan Sandal:** DevOps & Cloud/Security Engineer — Responsible for CI/CD pipelines, cloud deployment, object storage infrastructure, static code quality analysis, security configuration, and performance testing.

* **GH Repo/Project URL:** [To be filled after charter approval]

## 3. Project Scope

### Project Domain

HireTrack operates in the **Human Resources Technology (HRTech)** and **Talent Acquisition** domain.

Possible customers include mid-sized technology companies, software consulting companies, and growing startups that need a structured and auditable recruitment process.

Key users of the system include:
* Candidates / Applicants
* HR Recruiters
* Hiring Managers
* Technical Interviewers

### In-Scope

* **Job Requisition Management:** Creating, updating, and publishing job openings with customizable qualification requirements.

* **Candidate Application & Resume Ingestion:** Allowing applicants to submit their information and upload PDF resumes through a web-based application portal.

* **AI-Assisted Resume Analysis:** Extracting structured candidate information from resumes and comparing qualifications with job requirements.

* **Candidate Matching & Gap Analysis:** Producing AI-assisted qualification assessments and job-fit scores to support recruiter evaluation.

* **State-Driven Recruitment Pipeline:** Managing applicant status transitions such as Applied, Screened, Technical Interview, Offer, and Rejected through a controlled workflow.

* **Collaborative Interview Scorecards:** Providing structured evaluation forms for interviewers to score candidates and submit feedback.

* **Automated Applicant Notifications:** Sending status-related email notifications when important recruitment events or stage transitions occur.

* **Role-Based Access Control:** Restricting system functionality according to user roles such as recruiter, hiring manager, and interviewer.

* **AI Output Auditing:** Recording AI-generated evaluations, parsing anomalies, and detected discrepancies for traceability and review.

### Out-of-Scope

* **Live Video Interview Hosting:** HireTrack will not provide built-in video conferencing or streaming. External meeting platforms may be used instead.

* **Payroll & Post-Hire Onboarding:** Payroll management, employee onboarding, benefits administration, and employment contract management are excluded.

* **Multi-Tenant SaaS Billing:** Subscription management, payment gateway integration, and enterprise billing functionality are excluded.

* **Autonomous Hiring Decisions:** AI-generated assessments will only assist human decision-makers. HireTrack will not autonomously reject candidates or issue job offers.

## 4. Technology Stack

### Backend Stack

* **Language / Runtime:** Node.js with TypeScript
* **Web Framework:** Express.js
* **Database:** MongoDB Atlas
* **Authentication & Authorization:** JWT, BCrypt, Role-Based Access Control (RBAC)
* **Object Storage:** AWS S3 / Cloudflare R2
* **API Hosting:** Render / AWS App Runner
* **Email Service:** Resend / SendGrid
* **Testing:** Jest and Cucumber.js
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

### AI Stack

* **Large Language Model API:** OpenAI API / Google Gemini API
* **Document Processing:** pdf-parse
* **Structured Output Validation:** Zod
* **AI Audit Logging:** Structured AI evaluation and discrepancy records stored in MongoDB

## 5. Project Milestones

| Deliverable                    | Deadline           |
| --------------------------------| --------------------|
| Project Charter                | 02.10.2026 23:59   |
| Requirements Definition Report | 11.10.2026 23:59   |
| Requirement Analysis Report    | 18.10.2026 23:59   |
| Software Design Report         | 15.11.2026 23:59   |
| Software Testing Report        | 22.11.2026 23:59   |
| Codebase                       | 30.11.2026 23:59   |
| Presentation                   | TBA (see schedule) |