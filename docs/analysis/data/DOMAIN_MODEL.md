# Domain Model — HireTrack

**Status:** Conceptual requirements-analysis model, not a physical collection schema. **Sources:** [requirements](../../REQUIREMENTS.md), [use cases](../../requirements/USE_CASES.md), and [analysis baseline](../../ANALYSIS.md).

**6 November 2026 — AWS-DOC-01:** Private object storage is a target capability;
the AWS service and upload-contract adaptation remain open in the
[transition record](../../architecture/AWS_TRANSITION.md). This model does not
change API schemas or claim deployment. Existing rendered exports are historical.

```plantuml
@startuml DOMAIN_MODEL
!pragma layout smetana
hide methods
class InternalUser {
  id
  roleNames
  active
}
class JobRequisition {
  id
  status
  qualifications
}
class Candidate {
  minimumContact
}
class Application {
  id
  state
  submittedAt
}
class CandidateAccess {
  purpose
  tokenHash
  expiry
}
class ResumeMetadata {
  objectKey
  validationStatus
}
class AIProcessing {
  status
  version
  anomaly
}
class AIAssessment {
  profile
  fitAndGaps
  uncertainty
  advisoryOnly
}
class InterviewAssignment {
  interviewerReference
}
class Scorecard {
  ratings
  feedback
}
class NotificationEvent {
  trigger
  deliveryStatus
}
class AuditRecord {
  actorReference
  action
  entityReference
  time
}
JobRequisition "1" -- "0..*" Application : receives
Candidate "1" -- "0..*" Application : submits
Application "1" -- "0..*" CandidateAccess : scopes
Application "1" -- "0..*" ResumeMetadata : has verified references
Application "1" -- "0..*" AIProcessing : has attempts
Application "1" -- "0..*" AIAssessment : has advisory results
Application "1" -- "0..*" InterviewAssignment : has
InternalUser "1" -- "0..*" InterviewAssignment : receives
Application "1" -- "0..*" Scorecard : receives
InternalUser "1" -- "0..*" Scorecard : submits
Application "1" -- "0..*" NotificationEvent : may trigger
Application "1" -- "0..*" AuditRecord : referenced by
@enduml
```

## Interpretation

- `Candidate` is a conceptual person, not an internal account or MongoDB collection. Only minimum contact is embedded in each `applications` document. Role names and qualifications are embedded arrays in their owning documents.
- `CandidateAccess` covers distinct application-scoped upload and own-read grants; only hashes and expiry/use facts persist, not raw secrets or codes. A candidate cannot read an application by ID alone.
- `ResumeMetadata` refers to verified PDF bytes in private object storage, outside MongoDB. The chosen AWS service must preserve verified-object identity through extraction; the current GCS API draft still needs adaptation. Failed upload, extraction, or assessment preserves the application and records a safe anomaly.
- `AIAssessment` is advisory. It never initiates `Offer`, `Rejected`, or any other transition. Only an authorized recruiter or relevant hiring manager can change application state.
- `InterviewAssignment` is a business relationship; its precise stored reference format remains Oğuzhan's decision. `AuditRecord` is polymorphic and also covers jobs, roles, AI processing, scorecards, and transitions despite the abbreviated diagram.

The [E-R model](ER_MODEL.md) identifies the actual ten MongoDB collection boundaries. Conceptual classes here must not be read as additional collections.
