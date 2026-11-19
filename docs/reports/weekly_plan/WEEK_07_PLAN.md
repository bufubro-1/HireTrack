# HireTrack — Week 7 recovery plan

**Period:** 16–22 November 2026; remaining-capacity window: 17–22 November<br/>
**Prepared / updated:** 17 / 18 / 19 November 2026, Europe/Istanbul<br/>
**PM / accountable owner:** Efe Emin Uzundemir (`@bufubro-1`)<br/>
**Tracking:** [DEL-00 #78](https://github.com/bufubro-1/HireTrack/issues/78), EFE-01<br/>
**Status:** PM-approved 17 November baseline; 18 November handoffs refreshed for independent re-review<br/>
**Verified baseline:** GitHub main `d125bacad6570cafbafc219710c8ddecf20312db` on 18 November; initial planning base `f60af5c3faa2b173cdba450d7bf9956ddae34fc6`<br/>
**Workspace:** `docs/78-week7-recovery-plan`, isolated worktree; commit/push/PR publication authorized 17 November; main integration remains separate<br/>
**Companion:** [Week 7 backlog](../backlog/WEEK_07_BACKLOG.md) and [Efe's dated evidence](../efe/WEEK_07_REPORT.md#17-november-2026--del-00-recovery-plan-and-capacity)

## Scope and source precedence

Recover the existing delivery plan with visible ownership, dependencies and capacity. Reuse the task IDs in the [16 November delivery checklist](../../../HireTrack_DELIVERY_TODO_2026-11-16.md); do not create duplicate implementation tasks. This is a current recovery record, not a backdated Week 5/6 plan or a replacement for personal reports. On 17 November, Efe explicitly supplied human approval of the prepared documents in the task conversation. This records PM approval of this local planning baseline; it does not establish another domain owner's agreement, independent review, implementation approval or remote-action authorization. No conversation permalink is available.

The [requirements](../../REQUIREMENTS.md), [use cases](../../requirements/USE_CASES.md), [OpenAPI](../../../api/openapi.yaml), [decision queue](../../decisions.md) and [course syllabus](../../CMPE331/syllabus.md) remain the behavior, authority and deadline sources. PERT/Gantt and historical plans are not changed here. Preserve UC-01–UC-08, Stockholm `eu-north-1`, synthetic data and human-only hiring decisions. AI must never initiate `Offer` or `Rejected` transitions.

Some #78 body entries describe older checkpoints: #68 is now CLOSED, the selected AWS Region is Stockholm, and several implementation PRs are merged. Preserve their history; use the dated evidence below for the current queue. Missing external submission receipts remain separate from code/Issue closure.

## Confirmed capacity and proposed allocation

Efe confirmed **6 hours total for 17–22 November**, not six hours per day. The following allocation was presented to the PM before authorization to prepare these documents. It includes planning/coordination and reserves 25% for review and rework; it is not a record of hours already spent.

| Efe work | Existing tracking | Proposed hours | Output boundary |
|---|---|---:|---|
| Current plan/backlog and capacity register | EFE-01 / #78 | 1.5 | Reviewable plan, blockers and outstanding owner confirmations |
| Cleanup decision proposal | EFE-02 / #146 | 1.0 | Options, risks and owner questions; no cleanup or worker enablement |
| Runtime prerequisite handoff | EFE-05 / #75/#102 | 1.0 | Non-secret references and missing-input inventory; no provisioning |
| Testing-report coordination | EFE-06 / #76 | 1.0 | Evidence/reviewer/submission checklist; no claim of finished report |
| Review, corrections and unexpected work | Shared reserve | 1.5 | Reserve; not additional implementation capacity |
| **Total** | | **6.0** | **4.5 planned work + 1.5 reserve** |

| Member | Confirmed remaining capacity | Planning treatment |
|---|---|---|
| Efe | 6 hours, 17–22 November | Allocation above; one primary task at a time |
| Emirhan | UNCONFIRMED | Request effort range, available hours, first blocker and feasible ETA |
| Kaan | UNCONFIRMED | Request effort range, available hours, first blocker and feasible ETA |
| Barkin | UNCONFIRMED | Request effort range, available hours, first blocker and feasible ETA |
| Umut | UNCONFIRMED | Request effort range, available hours, first blocker and feasible ETA |
| Oguzhan | UNCONFIRMED; reduced support proposed previously | No critical-path dependency; no assumed hours or consent |

The historical 15–20 hours/person/week assumption is not used as current capacity. Do not count Efe's reserve or another member's unconfirmed time as available implementation effort. No reassignment has been agreed or performed.

## Ordered work and owner handoffs

### 18 November checkpoint

The original gates remain visible below. The revised dates are planning estimates in Europe/Istanbul. See the backlog for entry and exit criteria.

| Owner / checklist tasks | Next deliverable | Current constraint | Target / next checkpoint |
|---|---|---|---|
| Efe — EFE-01 | Reconcile #164 with main and refresh owner handoffs | Umut requested changes on the original head. Other owners’ capacity is unconfirmed | 18 November revision and independent re-review |
| Efe — EFE-02 | Track #146 cleanup procedure and operator IAM handoff alongside #152 audit handoff | #170 cleanup decision and #149 AI delivery design merged. #152 is open and approved at the design scope | 24 November procedure/IAM PR target reported by Emirhan in #164 |
| Efe — EFE-03 | #89 canonical audit materialization, first | Development can start under Emirhan’s scoped conditions. No Week 7 implementation hours allocated | 20 November capacity checkpoint. Conditional review-ready target 24 November |
| Efe — EFE-04 | #90 safe SES status dispatch, second | Development can start against the reviewed SES v1 client. No Week 7 implementation hours allocated | Reforecast after #89. Conditional review-ready target 26 November |
| Efe — EFE-05 | Supply Atlas/index/bootstrap references and reconcile #126/#127 acceptance | #144 holds staging QA pending the reconciliation package and scoped execution decision | Package 19 November 17:00. PM disposition 20 November 17:00 |
| Emirhan — EMI-01/02/03 | Reconcile #141/#156 staging stacks in #144/#171 and prepare the #102 release | #161 draft head `c731085` has passing CI and changes requested. #177 worker entrypoint and #172 scoped SES policy are draft PRs | Follow #144 checkpoints and #106 handoff. Capacity remains unconfirmed |
| Emirhan — EMI-04/05 | Use merged #138 as the pagination baseline. Supply security, SonarQube and performance evidence | #162 is draft. Cloud environment and course-tool acceptance remain open | #103 evidence inputs 20 November |
| Kaan — KAA-01–05 | #98 enforcement, #99 transport, #100 matching/history and #146 cleanup follow-through | #147, #165, #167 and #168 have changes requested. Runtime/quality prerequisites remain open | 18 November feature checkpoint at risk. Owner ETA unconfirmed |
| Barkin — BAR-01–04 | Build on merged #138 pagination and #63 applications/assessment. Align #111 with the #173/#178 assigned-list contract | #111 and #178 have changes requested. Confirm the contract with Oğuzhan and retain #111’s scoped detail/scorecard coverage | Browser acceptance on pinned integrated revisions remains open |
| Umut — UMU-01 | #105 executable UC01–UC08 coverage and #123 review follow-up | #123 has changes requested. Record full BDD gaps, CI selection and measured coverage separately | 18 November coverage checkpoint |
| Umut — UMU-02 | Independent isolated MongoDB and browser verification on pinned revisions. Investigate default frontend failures with Barkin | Recheck #138/#147 and integrated #123/#154. Record revisions, commands, PASS/FAIL/SKIP counts, isolation and SDK/environment limitations | 20 November. Supply results and unresolved cases separately to #76 |
| Umut — UMU-03 | #106 independent same-release cloud acceptance | BLOCKED at environment identification and #144 execution decision. Zero cloud cases reported run | Conditional handoff 23 November 17:00 and independent run 24–25 November |
| Umut — UMU-04 | #76 English testing report and PDF | Consolidate verified inputs and explicitly record unresolved or NOT RUN cases | Submission postponed to 29 November 23:59 (updated 19 November from 22 November 23:59) |
| Oguzhan — OGU-01 | Bounded workflow/scorecard findings in #169 and #173/#178 contract coordination | #169 has changes requested. No additional capacity confirmed | Align #111/#178 and link eventual integrated evidence in #105 |

Do not restart completed S3 runtime composition, pointer-only reads, candidate SES composition or workflow/scorecard backend work. Their remaining integration/acceptance scope stays visible. Recorded assignee Efe versus implementer Emirhan under #85/#86 requires confirmation before any separately authorized tracking change.

### Audit and SES forecast

Emirhan confirmed on 18 November that implementation may start for [#89 Audit](https://github.com/bufubro-1/HireTrack/issues/89#issuecomment-6977112855) and [#90 SES](https://github.com/bufubro-1/HireTrack/issues/90#issuecomment-6977113401). The six-hour 17–22 November allocation already covers 4.5 hours of planning and handoffs plus 1.5 hours of review/rework reserve. There is no confirmed implementation allocation in that window.

| Order | Accountable owner / scope | Rough implementation and local-check effort | Conditional review-ready target |
|---|---|---:|---|
| 1 | Efe · #89 bounded audit materializer, stable IDs, replay/crash coverage and index-manifest support | 4–6 hours | 24 November |
| 2 | Efe · #90 SES dispatch, bounded retries, unknown-outcome reconciliation and synthetic tests | 5–7 hours | 26 November |

The two estimates total 9–13 hours before independent review and live proof. Audit goes first because it was due first and can be tested against durable intents without SES. The two implementations consume their respective intents. Audit completion is a capacity sequencing decision for Efe. At the 20 November checkpoint, confirm available 23–26 November hours and reviewer availability. If #89 slips or the hours are unavailable, reforecast #90 and flag the 27 November freeze risk under #77. Neither implementation is assumed available for the 22 November #76 report.

Production-like audit verification requires the reviewed compound index, separate setup identity, insert-only Atlas runtime access and an authorized bounded run. Live SES requires #172 policy approval and authorized execution, #144 host disposition, #161 release configuration and verified synthetic sandbox identities. #106 independently records same-release proof.

## Gate risks and escalation

| Gate | Current assessment | Required PM response |
|---|---|---|
| D1 capacity/recovery, original 16 November target | Late; Efe capacity now confirmed, remaining owners unconfirmed | Collect missing estimates and reviewer slots without backdating commitments |
| D2 runtime readiness, 17 November | NOT ACCEPTED; review packages exist but live readiness unverified | Identify missing inputs, owner and realistic ETA; obtain separately scoped execution decisions |
| D3 feature/integration, 18 November | Missed for #89/#90. AI, #111 and runtime gates remain open | Carry the revised audit/SES forecast into #78 and report the 27 November freeze risk |
| D4 independent cloud/quality acceptance, original 19–20 November | BLOCKED. Working handoff 23 November 17:00 and run 24–25 November depend on #144 and #106 gates | Emirhan supplies pinned source/images, trusted origin, configuration/readiness and permitted synthetic test scope to Umut |
| D5 testing report, 29 November 23:59 *(postponed 19 November from 22 November 23:59)* | Deadline extended; complete input/review feasibility still depends on #103/#106 | Consolidate verified inputs and protect independent review before 29 November 23:59; disclose NOT RUN and unresolved behavior |

Review the primary-task queue in the existing daily 15-minute check. Those checks consume allocated coordination/reserve time, not extra capacity. A blocker lasting one working day requires same-day PM disposition with owner, missing behavior, revised forecast and downstream effect. Check the audit/SES estimates against confirmed implementation and review hours at the 20 November checkpoint. Scope or external-deadline exceptions require the accountable human decision.

Merged [#160](https://github.com/bufubro-1/HireTrack/pull/160) supplies the freeze and release-acceptance procedure. #107 remains NOT RUN pending the frozen candidate and operator evidence. The 24 November private peer assessment, 26 November recovery rehearsal, 27 November freeze, 28–29 November independent acceptance and 30 November 23:59 code submission remain later gates under #77/#104/#107. The six-hour confirmation ends on 22 November. Later capacity is unconfirmed and the presentation date remains TBA.

## Review, publication and evidence

PM approval is recorded above. Emirhan reviewed runtime/ownership feasibility on the original #164 head. Umut requested changes to report preservation, PR handoffs and QA sequencing. Independent re-review of the revised head is pending. No independent/domain-owner approval is claimed. Efe's approval of his own planning output is not an independent peer review. Record each member's actual response, source/PR SHA, commands/results, independent review and acceptance in the existing child/parent Issues and their current-week reports when authorized. #78 remains OPEN.

GitHub Project #2 is **UNVERIFIED**: the read-only GraphQL query failed with `INSUFFICIENT_SCOPES` because `read:project` is absent. No current board contents or status are inferred. Emirhan remains the Project owner; permission changes and synchronization are separate authorized actions.

This task changes only the two current planning documents and a dated addendum to Efe's current report. Application/API, dependencies, CI/security controls, cloud/data, historical records and acceptance checkboxes are unchanged. The original preparation task excluded publication. On 17 November, the PM separately requested a PR for these documents, authorizing the necessary commit, normal push and PR creation with independent reviewers. Final publication source, actual reviewer assignments and checks belong in that PR. Merge, other Issue/Project changes, deployment, worker enablement, cleanup and course submission remain outside this authorization. Document checks are recorded in Efe's addendum; no fresh product/live-service test is claimed.
