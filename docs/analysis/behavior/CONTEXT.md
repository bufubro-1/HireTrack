# HireTrack — Context Data Flow Diagram

**Notation:** External entities are rectangles, numbered processes are ovals, data stores are cylinders, and arrows carry **data**, not execution order. The context process is decomposed in [Level 1](LEVEL_1.md).

**6 November 2026 — AWS-DOC-01:** Private object storage is a target capability;
AWS service selection and the retained GCS upload-contract adaptation remain
open. See the [transition record](../../architecture/AWS_TRANSITION.md).
This source does not assert implementation; existing SVG exports are historical.

```plantuml
@startuml CONTEXT
!pragma layout smetana
left to right direction
rectangle "Candidate" as candidate
rectangle "Recruiter" as recruiter
rectangle "Hiring manager" as manager
rectangle "Interviewer" as interviewer
rectangle "Administrator" as admin
rectangle "Private object storage\nAWS service OPEN" as objects
rectangle "AI provider" as ai
rectangle "Email provider" as email
usecase "0 HireTrack ATS" as system
candidate --> system : application, upload request, own-status proof
system --> candidate : published jobs, application / status result
recruiter --> system : requisitions, filters, assessment / transition requests
system --> recruiter : scoped jobs, applications, assessments, results
manager --> system : scoped filters / transition requests
system --> manager : scoped applications / transition results
interviewer --> system : assigned scorecard data
system --> interviewer : assignment and submission result
admin --> system : internal-user and role changes
system --> admin : user / role result
system --> objects : authorized upload target
objects --> system : received object reference / bytes for verification
system --> ai : minimized assessment input
ai --> system : structured result / failure
system --> email : one-time code / safe status message
email --> system : delivery result
@enduml
```

The diagram is a system-boundary DFD, not a workflow. Persistent stores appear only at Level 1. Private object storage holds PDF bytes; MongoDB holds metadata and bounded results. Direct candidate-to-object-store upload and provider-to-candidate email delivery happen **outside** the HireTrack process boundary, so they are described in the use-case text rather than drawn as prohibited external-to-external DFD flows. The provider-neutral label does not change the current GCS wire contract.
