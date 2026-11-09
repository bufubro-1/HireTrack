# Preliminary E-R Model — MongoDB-Aligned

**Status:** Draft logical document-relationship model; not a SQL schema or implemented Atlas collection set. **Source of truth:** [MongoDB collection design](../../ANALYSIS.md), Section 3.2. Each entity box below represents **one planned collection**. An `application_id`, `job_id`, or `interviewer_id` is an application-validated reference, not a MongoDB foreign key.

**6 November 2026 — AWS-DOC-01:** Object references below are logical, not a new
API field or approved AWS version format. AWS service and verified-object
binding decisions remain open; the retained OpenAPI draft still uses GCS.
See the [transition record](../../architecture/AWS_TRANSITION.md). Existing
rendered exports retain the October snapshot.

```plantuml
@startuml ER_MODEL
!pragma layout smetana
hide circle
entity "internal_users" as users {
  * _id : ObjectId
  --
  email : normalized string
  password_hash : string
  roles[] : embedded role names
  active : boolean
}
entity "job_requisitions" as jobs {
  * _id : ObjectId
  --
  title, description, location
  employment_type, status
  required_qualifications[] : embedded
  preferred_qualifications[] : embedded
}
entity "applications" as apps {
  * _id : ObjectId
  --
  job_id : reference
  candidate : embedded contact
  state : pipeline state
  interviewer_assignments : provisional references
}
entity "resume_metadata" as resumes {
  * _id : ObjectId
  --
  application_id : reference
  object_key : private object reference
  MIME, size, SHA-256, validation_status
}
entity "candidate_access" as grants {
  * _id : ObjectId
  --
  application_id : reference
  purpose, token_hash, expires_at, used_at
}
entity "ai_processing" as processing {
  * _id : ObjectId
  --
  application_id : reference
  run_id, stage, attempt, status
  model_version, prompt_version, schema_version
  anomaly_code, timestamps
}
entity "ai_assessments" as assessments {
  * _id : ObjectId
  --
  application_id : reference
  candidate_profile : embedded
  criteria[], gaps, fit_rating, rating_basis
  stages[], uncertainty, anomaly_code
  model_version, prompt_version, schema_version
}
entity "scorecards" as scorecards {
  * _id : ObjectId
  --
  application_id : reference
  interviewer_id : reference
  ratings, feedback, submitted_at
}
entity "notification_events" as events {
  * _id : ObjectId
  --
  application_id : reference
  recipient_ref, trigger, status, time
}
entity "audit_records" as audit {
  * _id : ObjectId
  --
  entity_type, entity_id : polymorphic reference
  actor_ref, action, time, anomaly_code
  service_name, model/prompt/schema versions
  embedding_model_version, masked_counts
}
jobs ||--o{ apps : job_id
apps ||--o{ resumes : application_id
apps ||--o{ grants : application_id
apps ||--o{ processing : application_id
apps ||--o{ assessments : application_id
apps ||--o{ scorecards : application_id
apps ||--o{ events : application_id
users ||--o{ scorecards : interviewer_id
@enduml
```

## Document and storage boundaries

| Concept | MongoDB design |
|---|---|
| Candidate | Minimal contact embedded in each `applications` document; no candidate account or collection. The conceptual [domain model](DOMAIN_MODEL.md) represents a person, not physical identity reuse. |
| Role | Fixed role names embedded in `internal_users.roles[]`; no `roles` or junction collection. |
| Job qualification | Required/preferred arrays embedded in `job_requisitions`; no qualification collection. |
| AI profile | Kaan's [minimal structured schema](../../ai/PROFILE_ASSESSMENT_SCHEMA.md) is embedded in `ai_assessments` under the chosen ten-collection data draft. No `candidate_profiles` collection is introduced. |
| Interview assignment | Reference on `applications` in the approved draft; exact Oğuzhan-owned shape remains open. There is no approved assignment collection. |
| Pipeline transition | Current state on `applications`, actor/action/time in append-only `audit_records`; notification trigger in `notification_events`. No transition collection is approved. |
| Resume PDF | Bytes live only in private object storage; AWS service selection is open. `resume_metadata.object_key` is a protected external reference, not a MongoDB blob or another entity. Verified-object identity must survive the separately reviewed upload-contract adaptation. |

The diagram draws direct references where the collection design names them. Audit references are polymorphic (`entity_type`/`entity_id`) and intentionally not drawn as fixed foreign-key edges. A single application may have zero or more historical processing attempts, assessments, access grants, and notification events; any uniqueness or retention rule requires owner review. MongoDB does not enforce these relationships automatically. No raw secret, prompt, provider response, or PDF bytes are persisted in the modeled collections.

Kaan's W2-D06 processing model uses one record per stage attempt and a shared
`run_id`. The assessment's `fit_rating` is calculated from criterion results;
unknown-only evidence has no rating. Structured-profile embeddings support
Atlas Vector Search, but this draft asserts neither a created vector index nor
a separate collection. Final vector-field placement and retention require
Efe/Emirhan implementation review.
