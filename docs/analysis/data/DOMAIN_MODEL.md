# Domain Model — HireTrack

**Status:** Preliminary requirements-analysis model. **Sources:** [requirements](../../REQUIREMENTS.md), [use cases](../../requirements/USE_CASES.md), and [analysis baseline](../../ANALYSIS.md).

```mermaid
classDiagram
    direction LR
    class InternalUser {
        id
        email
        active
    }
    class Role {
        name
    }
    class JobRequisition {
        id
        title
        status
        requiredQualifications
        preferredQualifications
    }
    class Candidate {
        id
        contactDetails
    }
    class Application {
        id
        state
        createdAt
    }
    class CandidateAccess {
        purpose
        tokenHash
        expiresAt
        usedAt
    }
    class ResumeMetadata {
        objectKey
        contentType
        sizeBytes
        validationStatus
    }
    class AIProcessing {
        id
        stage
        status
        anomaly
    }
    class CandidateProfile {
        skills
        experience
        education
    }
    class AIAssessment {
        id
        fitRating
        qualificationGaps
        explanation
        uncertainty
        advisoryOnly
    }
    class InterviewAssignment {
        assignedAt
    }
    class Scorecard {
        ratings
        feedback
        submittedAt
    }
    class PipelineTransition {
        fromState
        toState
        reason
        occurredAt
    }
    class NotificationEvent {
        recipient
        deliveryStatus
        occurredAt
    }
    class AuditRecord {
        actorType
        action
        entityReference
        occurredAt
        anomaly
    }

    InternalUser "*" -- "*" Role : assigned
    JobRequisition "1" -- "*" Application : receives
    Candidate "1" -- "*" Application : submits
    Application "1" -- "*" CandidateAccess : scopes
    Application "1" -- "0..1" ResumeMetadata : has validated resume
    Application "1" -- "*" AIProcessing : triggers
    AIProcessing "1" -- "0..1" CandidateProfile : derives
    AIProcessing "1" -- "0..1" AIAssessment : produces
    CandidateProfile "1" -- "0..1" AIAssessment : informs
    Application "1" -- "*" InterviewAssignment : has
    InternalUser "1" -- "*" InterviewAssignment : interviewer
    InterviewAssignment "1" -- "0..1" Scorecard : results in
    Application "1" -- "*" PipelineTransition : records
    InternalUser "1" -- "*" PipelineTransition : initiates
    PipelineTransition "1" -- "0..1" NotificationEvent : may trigger
    Application "1" -- "*" AuditRecord : referenced by
```

## Interpretation

- `Candidate` is a conceptual person/contact entity, not an internal user account. The current application API embeds candidate contact details; the model does not require a separate candidate collection.
- `CandidateAccess` represents the upload secret and later email-verified own-read grant as distinct purposes scoped to one application. Only a token/code hash and expiry/use metadata persist; raw secrets, codes, and candidate access tokens are not logged or audited.
- `InternalUser` represents recruiters, hiring managers, interviewers, and administrators. Only authenticated recruiters or hiring managers may initiate a `PipelineTransition`; AI services and administrators cannot. Role membership alone does not remove application-level scope checks.
- PDF bytes reside in GCS, the selected object store. `ResumeMetadata` contains only a secure reference and validation/processing facts. Declared metadata is checked before upload initiation; received bytes must be verified before linking or processing. A failed upload need not create linked resume metadata. AI processing may have multiple attempts, but each attempt produces at most one assessment.
- Assessments are advisory and cannot initiate transitions. A failed extraction or assessment preserves the application and exposes a processing anomaly. An interviewer must have an assignment before submitting a scorecard.
- `AuditRecord` refers to affected entities and actors without copying raw resumes, prompts, provider responses, credentials, or unnecessary candidate identifiers. Job, role, scorecard, processing, and transition actions are also auditable even though only the application association is drawn to keep the diagram readable.

The [draft E-R model](ER_MODEL.md) translates these concepts into relational-style entities for analysis, not a mandate to replace MongoDB.
