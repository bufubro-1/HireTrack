# DEL-09 testing report and QA decisions

**Prepared 18 November 2026 by Umut Ergin Kaya.** Efe Emin Uzundemir is the requested reviewer and PM decision owner. Dates and times are in Europe/Istanbul. The report review is tracked under [#76](https://github.com/bufubro-1/HireTrack/issues/76#issuecomment-6977491973).

The [software testing report draft](DEL09_TESTING_REPORT_REVIEW.md) includes the verification and release readiness checkpoints.

## Confirmed testing report deadline and handoff

The confirmed Software Testing Report deadline is **29 November 2026 at 23:59 Europe/Istanbul**. Efe owns independent report review and Learn submission. Record the sanitized receipt in #76 and Efe's corresponding weekly report. [PM decision](https://github.com/bufubro-1/HireTrack/issues/76#issuecomment-7014483387) · [Updated syllabus](../../CMPE331/syllabus.md).

| Decision | Owner action | Evidence |
| --- | --- | --- |
| Independent review and Learn handoff | Efe reviews the report, submits the PDF and records the receipt. Record unavailable evidence as blocked, pending or not run. Efe owns any request for a course exception. | [PM report decisions](https://github.com/bufubro-1/HireTrack/issues/76#issuecomment-7014483387). |
| Performance, security and code quality | At the **20 November, 17:00** checkpoint, review delivery of k6, security and SonarQube evidence from Emirhan. Record a blocker and owner for missing measurements. | [SonarQube decision and checkpoint](https://github.com/bufubro-1/HireTrack/issues/103#issuecomment-7015114970). |
| Cloud evidence in the report | #106 has **zero hosted cases executed**. The #101 HTTPS origin has been proposed and the approved release handoff is pending. The provisional handoff is **23 November at 17:00**, with independent QA **24–25 November**, subject to release readiness. Include verified results for the exact release before independent report review and retain the status of remaining cases. | [HTTPS proposal](https://github.com/bufubro-1/HireTrack/issues/101#issuecomment-7037897288) and [QA checkpoint](https://github.com/bufubro-1/HireTrack/issues/106#issuecomment-7037979801). |

## QA review decisions and follow-through

- **#123 / #105.** The candidate-access isolation correction merged at `a3bacf4`. #105 is partial. Prepare and rerun the two outbound confidentiality and retry scenarios against the reviewed #90 dispatcher revision. [Merged PR #123](https://github.com/bufubro-1/HireTrack/pull/123) and [dispatcher handoff](https://github.com/bufubro-1/HireTrack/issues/105#issuecomment-7014490285).
- **#111 / #105.** The workflow and scorecard PR merged at `2f64087`. The independent two-session browser/API run on integrated main `f200e7f` passed eight checks covering the dual-role queue, revocation between cursor pages, direct access denial and write recovery. Efe's earlier browser run is reported against its own revision. [Independent #105 verification](https://github.com/bufubro-1/HireTrack/issues/105#issuecomment-7037707130) and [PM browser evidence](https://github.com/bufubro-1/HireTrack/pull/111#issuecomment-7017320640).
- **#126.** Umut's local run passed 142 reader and worker tests on main `eebb2b6`. Efe and Umut each recorded 142 passes on main `0c15a0f`, which includes #124 and #131. The Week 7 report entry merged through #189 at `a8a908c`. Hosted acceptance remains pending in #106. [PM handoff](https://github.com/bufubro-1/HireTrack/issues/126#issuecomment-7010700000) · [Independent follow-up](https://github.com/bufubro-1/HireTrack/issues/126#issuecomment-7037982366) · [Merged PR #189](https://github.com/bufubro-1/HireTrack/pull/189).
- **#106 / #107.** Confirm the first remaining release dependency at the **20 November, 17:00** checkpoint. Hosted QA starts after the trusted HTTPS origin, running web/API/worker digests, enabled service scope and secure synthetic access are confirmed. For the **27 November** freeze regression and **28–29 November** deployed acceptance, record the pinned source and archive under #77, with the matching release and #104 rollback evidence. [PM checkpoint](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6979708719), [#107 readiness](https://github.com/bufubro-1/HireTrack/issues/107#issuecomment-6977414611) and [#104 rollback rehearsal](https://github.com/bufubro-1/HireTrack/issues/104).

The submission decision is recorded in #76. Record review, delivery and test outcomes in the linked issues as evidence becomes available.
