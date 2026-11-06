# HireTrack — Level-1 Data Flow Model

Process 0 is decomposed into processes 1.0–8.0 in **two readable panels**. Together they preserve every external entity and exchange in the [context DFD](CONTEXT.md). D1–D10 correspond exactly to the ten planned MongoDB collections in [Section 3.2](../../ANALYSIS.md). The eight [UC-specific diagrams](../README.md) supply lower-level store reads, audit writes, and validation flows omitted from these overview panels.

**6 November 2026 — AWS-DOC-01:** The object-store label is a capability, with
AWS service selection open. The [transition record](../../architecture/AWS_TRANSITION.md)
tracks separate adaptation of the current GCS wire contract. No deployment or
API change is asserted; existing rendered exports retain the October snapshot.

## Panel A — Jobs, applications, assessment, and transitions

```plantuml
@startuml LEVEL_1_A
!pragma layout smetana
top to bottom direction
rectangle "Candidate" as candidate
rectangle "Recruiter" as recruiter
rectangle "Hiring manager" as manager
rectangle "Private object storage\nAWS service OPEN" as objects
rectangle "AI provider" as ai
rectangle "Email provider" as email
usecase "1.0 Manage jobs" as p1
usecase "2.0 Handle application\nand resume" as p2
usecase "3.0 Assess and\npresent AI evidence" as p3
usecase "4.0 Apply human\ntransition" as p4
database "D1 internal_users" as d1
database "D2 job_requisitions" as d2
database "D3 applications" as d3
database "D4 resume_metadata" as d4
database "D5 candidate_access" as d5
database "D6 ai_processing" as d6
database "D7 ai_assessments" as d7
database "D9 notification_events" as d9
database "D10 audit_records" as d10
recruiter --> p1 : requisition / publication request
p1 --> recruiter : job result
p1 --> d2 : job data and status
p1 --> d10 : job audit
candidate --> p2 : application / upload / own-read data
p2 --> candidate : public jobs / application / scoped status
d2 --> p2 : published jobs
p2 --> d3 : application with embedded contact
p2 --> d4 : verified resume metadata
p2 --> d5 : access-grant hashes
p2 --> d6 : extraction status
p2 --> d10 : application / processing audit
p2 --> objects : authorized upload target
objects --> p2 : received object reference / bytes
p2 --> email : one-time code
d2 --> p3 : qualifications
d6 --> p3 : extraction status
p3 --> ai : minimized assessment input
ai --> p3 : structured result / failure
p3 --> d7 : advisory assessment
p3 --> d10 : assessment audit
recruiter --> p3 : assessment request
p3 --> recruiter : scoped advisory result / status
recruiter --> p4 : target state and reason
manager --> p4 : scoped target state and reason
d1 --> p4 : human role
d3 --> p4 : state and scope
p4 --> d3 : new state / time
p4 --> d10 : human transition audit
p4 --> d9 : eligible notification event
p4 --> recruiter : transition result
p4 --> manager : scoped transition result
@enduml
```

## Panel B — Interviews, search, administration, and notifications

```plantuml
@startuml LEVEL_1_B
!pragma layout smetana
left to right direction
rectangle "Recruiter" as recruiter
rectangle "Hiring manager" as manager
rectangle "Interviewer" as interviewer
rectangle "Administrator" as admin
rectangle "Candidate" as candidate
rectangle "Email provider" as email
usecase "5.0 Manage interview\nscorecards" as p5
usecase "6.0 Search scoped\napplications" as p6
usecase "7.0 Administer\ninternal users" as p7
usecase "8.0 Notify candidate" as p8
database "D1 internal_users" as d1
database "D3 applications" as d3
database "D8 scorecards" as d8
database "D9 notification_events" as d9
database "D10 audit_records" as d10
recruiter --> p5 : assignment / review request
manager --> p5 : scoped scorecard review request
interviewer --> p5 : ratings and feedback
d3 --> p5 : assignment scope
p5 --> d3 : assignment reference
p5 --> d8 : submitted scorecard
p5 --> d10 : interview audit
p5 --> recruiter : assignment / review result
p5 --> manager : scoped review result
p5 --> interviewer : assignment / submission result
recruiter --> p6 : job / state filters
manager --> p6 : scoped job / state filters
d3 --> p6 : scoped applications
p6 --> recruiter : authorized filtered list
p6 --> manager : scoped filtered list
admin --> p7 : internal-user / role change
p7 --> d1 : user and embedded roles
p7 --> d10 : administration audit
p7 --> admin : user / role result
d9 --> p8 : eligible notification event
d3 --> p8 : minimal recipient contact
p8 --> email : candidate-safe status message
email --> p8 : delivery result
p8 --> d9 : delivery status
p8 --> d10 : delivery audit
@enduml
```

The panels are **data-flow views**, not sequential stages. A process number maps to the corresponding UC model. Only process 4.0 accepts a human transition request; there is no AI-to-transition data flow. Direct candidate-to-object-store upload and email-provider-to-candidate delivery are outside the HireTrack process boundary and are omitted as external-to-external flows.
