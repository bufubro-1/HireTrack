# Preliminary E-R Model — HireTrack

**Status:** Conceptual draft, independent of physical MongoDB collection design. `PK` and `FK` indicate logical identifiers and references, not approved SQL tables.

```mermaid
erDiagram
    INTERNAL_USER {
        string id PK
        string email
        string password_hash
        boolean active
    }
    ROLE {
        string name PK
    }
    USER_ROLE {
        string user_id PK, FK
        string role_name PK, FK
    }
    JOB_REQUISITION {
        string id PK
        string title
        string description
        string location
        string employment_type
        string status
    }
    QUALIFICATION {
        string id PK
        string job_id FK
        string kind
        string description
    }
    CANDIDATE {
        string id PK
        string full_name
        string email
        string phone
    }
    APPLICATION {
        string id PK
        string job_id FK
        string candidate_id FK
        string state
        datetime created_at
    }
    CANDIDATE_ACCESS {
        string id PK
        string application_id FK
        string purpose
        string token_hash
        datetime expires_at
        datetime used_at
    }
    RESUME_METADATA {
        string id PK
        string application_id FK
        string object_key
        string content_type
        integer size_bytes
        string validation_status
    }
    AI_PROCESSING {
        string id PK
        string application_id FK
        string stage
        string status
        string model_version
        string anomaly
    }
    CANDIDATE_PROFILE {
        string id PK
        string processing_id FK
        string skills
        string experience
        string education
    }
    AI_ASSESSMENT {
        string id PK
        string processing_id FK
        string profile_id FK
        string profile_summary
        string qualification_gaps
        string explanation
        number fit_rating
        string uncertainty
        boolean advisory_only
    }
    INTERVIEW_ASSIGNMENT {
        string id PK
        string application_id FK
        string interviewer_id FK
        datetime assigned_at
    }
    SCORECARD {
        string id PK
        string assignment_id FK
        string ratings
        string feedback
        datetime submitted_at
    }
    PIPELINE_TRANSITION {
        string id PK
        string application_id FK
        string actor_user_id FK
        string from_state
        string to_state
        datetime occurred_at
    }
    NOTIFICATION_EVENT {
        string id PK
        string transition_id FK
        string recipient_reference
        string delivery_status
        datetime occurred_at
    }
    AUDIT_RECORD {
        string id PK
        string actor_type
        string actor_reference
        string entity_type
        string entity_id
        string action
        datetime occurred_at
        string anomaly
    }

    INTERNAL_USER ||--o{ USER_ROLE : holds
    ROLE ||--o{ USER_ROLE : grants
    JOB_REQUISITION ||--o{ QUALIFICATION : specifies
    JOB_REQUISITION ||--o{ APPLICATION : receives
    CANDIDATE ||--o{ APPLICATION : submits
    APPLICATION ||--o{ CANDIDATE_ACCESS : scopes
    APPLICATION ||--o| RESUME_METADATA : links
    APPLICATION ||--o{ AI_PROCESSING : triggers
    AI_PROCESSING ||--o| CANDIDATE_PROFILE : derives
    AI_PROCESSING ||--o| AI_ASSESSMENT : produces
    CANDIDATE_PROFILE ||--o| AI_ASSESSMENT : informs
    APPLICATION ||--o{ INTERVIEW_ASSIGNMENT : has
    INTERNAL_USER ||--o{ INTERVIEW_ASSIGNMENT : receives
    INTERVIEW_ASSIGNMENT ||--o| SCORECARD : yields
    APPLICATION ||--o{ PIPELINE_TRANSITION : undergoes
    INTERNAL_USER ||--o{ PIPELINE_TRANSITION : initiates
    PIPELINE_TRANSITION ||--o| NOTIFICATION_EVENT : triggers
    APPLICATION |o--o{ AUDIT_RECORD : may_reference
    JOB_REQUISITION |o--o{ AUDIT_RECORD : may_reference
    INTERNAL_USER |o--o{ AUDIT_RECORD : may_act
```

## Logical constraints and storage boundary

- Each application belongs to one published requisition at submission and starts in `Applied`. Its later state changes are recorded separately with an authorized human actor and timestamp. The precise allowed transition graph remains a workflow-owner decision.
- A scorecard belongs to an interviewer assignment, not merely to an application; this makes the assignment-based authorization rule explicit. One assignment has at most one submitted scorecard in this draft; revision/version policy remains open.
- `USER_ROLE`, `QUALIFICATION`, and `CANDIDATE` may be embedded or referenced in MongoDB. In particular, the present API embeds candidate contact and qualification arrays. These logical entities show relationships, not a physical collection mandate.
- `CANDIDATE_ACCESS` is the logical projection of the week-two `candidate_access` design: upload and email-verified own-read are distinct purposes for one application. Store only token/code hashes and expiry/use metadata, not raw secrets or tokens. Exact lifetimes and retry limits await Emirhan's security review.
- `CANDIDATE_PROFILE` contains only the skills, experience, and education needed by FR-06. `AI_ASSESSMENT` includes an explanation, qualification gaps, uncertainty, and advisory status; its detailed schema is still Kaan's decision. Only minimal structured outputs and version/reference metadata should persist.
- `AUDIT_RECORD` uses polymorphic `entity_type`/`entity_id` references and may also include safe input/output references and service identity. It is append-only by requirement; the diagram does not imply a foreign key to every audited entity.
- PDF bytes are **not** an E-R entity stored in MongoDB. `RESUME_METADATA.object_key` refers to GCS, the selected provider. GCS region, access policy, and signed-target details still need Emirhan's review. Received bytes are verified before the application links or processes the file.
