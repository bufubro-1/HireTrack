# HireTrack — Week 7 recovery plan

**Period:** 16–22 November 2026; remaining-capacity window: 17–22 November<br/>
**Prepared / updated:** 17 November 2026, Europe/Istanbul<br/>
**PM / accountable owner:** Efe Emin Uzundemir (`@bufubro-1`)<br/>
**Tracking:** [DEL-00 #78](https://github.com/bufubro-1/HireTrack/issues/78), EFE-01<br/>
**Status:** PM-approved local recovery plan; domain-owner capacity/ETA confirmation and independent peer review pending<br/>
**Verified baseline:** GitHub/local main `f60af5c3faa2b173cdba450d7bf9956ddae34fc6`, checked 17 November<br/>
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

Targets below are inherited planning gates, not new promises. Detailed entry/exit criteria and evidence are in the backlog.

| Owner / checklist tasks | Next deliverable | Current constraint | Target / next checkpoint |
|---|---|---|---|
| Efe — EFE-01 | Prepare this plan/backlog; collect capacity and ownership confirmations | Documents prepared and PM-approved locally; others' capacity unconfirmed | 17 November checkpoint; confirm publication/independent review separately |
| Efe — EFE-02 | Draft #146 cleanup/late-write proposal; obtain #149/#152 domain responses | Kaan's review requests remain pending; complete approval scope unresolved | 17 November handoff target; owner ETA unconfirmed |
| Efe — EFE-03/04 | #89 audit materialization, then #90 status notifications | **Blocked:** PM requires Emirhan's implementation/runtime approval before starting | 18 November gate at risk; no implementation hours allocated |
| Efe — EFE-05 | Supply Atlas/index/bootstrap references and reconcile #126/#127 acceptance | Live grants/denials and same-release cloud proof unverified | Inputs 17–18 November; support 19–20 November acceptance |
| Emirhan — EMI-01/02/03 | Reviewed host/release/storage package and separate worker/notification runtime handoffs | #161 requested changes; #142 entrypoint and #98/#146 enablement gates | Runtime checkpoint 17 November; integrated target 18 November, ETA unconfirmed |
| Emirhan — EMI-04/05 | Final pagination/CI handoff; security, SonarQube and performance evidence | #138 final frontend review; #162 draft; cloud environment and tool acceptance | Feature gate 18 November; evidence inputs 20 November |
| Kaan — KAA-01–05 | #98 enforcement, #99 transport, #100 matching/history and #146 decision input | #149 domain response; #147 changes requested; runtime/quality prerequisites | Contract checkpoint 17 November; 18 November feature target at risk |
| Barkin — BAR-01–04 | Review #138; reconcile #63/#111 and truthful result/recovery UI | #63/#111 changes requested; pinned integrated backend required | 18 November feature target; browser acceptance 19–20 November |
| Umut — UMU-01–04 | Corrected #123 coverage, #106 independent acceptance and #76 report | #123 changes requested; #106 BLOCKED at environment identification | Coverage 18 November; cloud 19–20; report review 21–22 November |
| Oguzhan — OGU-01 | Optional bounded workflow/scorecard findings | Availability unconfirmed; no implementation ownership transfer | Proposed 18–19 November, subject to confirmation |

Do not restart completed S3 runtime composition, pointer-only reads, candidate SES composition or workflow/scorecard backend work. Their remaining integration/acceptance scope stays visible. Recorded assignee Efe versus implementer Emirhan under #85/#86 requires confirmation before any separately authorized tracking change.

## Gate risks and escalation

| Gate | Current assessment | Required PM response |
|---|---|---|
| D1 capacity/recovery, original 16 November target | Late; Efe capacity now confirmed, remaining owners unconfirmed | Collect missing estimates and reviewer slots without backdating commitments |
| D2 runtime readiness, 17 November | NOT ACCEPTED; review packages exist but live readiness unverified | Identify missing inputs, owner and realistic ETA; obtain separately scoped execution decisions |
| D3 feature/integration, 18 November | AT RISK: #89/#90 hold, AI/frontend/runtime work and unconfirmed capacity | Escalate unmet behavior and impact the same day; no silent scope reduction or invented replacement date |
| D4 independent cloud/quality acceptance, 19–20 November | BLOCKED at environment identification; no new cloud run in this task | Emirhan supplies pinned source/images, trusted origin, configuration/readiness and permitted synthetic test scope to Umut |
| D5 testing report, 22 November 23:59 | Deadline retained; complete input/review feasibility unconfirmed | Inputs by 20 November; protect 21–22 November consolidation/review; disclose NOT RUN and unresolved behavior |

Review the primary-task queue in the existing daily 15-minute check. Those checks consume allocated coordination/reserve time, not extra capacity. A blocker lasting one working day requires same-day PM disposition with owner, missing behavior, revised forecast and downstream effect. Approval arriving for #89/#90 requires a new effort estimate and explicit capacity/reassignment decision; it does not automatically fit both implementations into the six-hour budget. Scope or external-deadline exceptions require the accountable human decision.

The 24 November private peer assessment, 26 November recovery rehearsal, 27 November freeze, 28–29 November independent acceptance and 30 November 23:59 code submission remain later gates under #77/#104/#107. No remaining-week capacity is inferred from the six-hour confirmation; the presentation date remains TBA.

## Review, publication and evidence

PM approval is recorded above. Independent planning review is requested from Emirhan for runtime/ownership feasibility and Umut for acceptance/report sequencing through the separately authorized PR publication; actual assignments and check results must be verified on the PR. No independent/domain-owner approval is claimed. Efe's approval of his own planning output is not an independent peer review. Record each member's actual response, source/PR SHA, commands/results, independent review and acceptance in the existing child/parent Issues and their current-week reports when authorized. #78 remains OPEN.

GitHub Project #2 is **UNVERIFIED**: the read-only GraphQL query failed with `INSUFFICIENT_SCOPES` because `read:project` is absent. No current board contents or status are inferred. Emirhan remains the Project owner; permission changes and synchronization are separate authorized actions.

This task changes only the two current planning documents and a dated addendum to Efe's current report. Application/API, dependencies, CI/security controls, cloud/data, historical records and acceptance checkboxes are unchanged. The original preparation task excluded publication. On 17 November, the PM separately requested a PR for these documents, authorizing the necessary commit, normal push and PR creation with independent reviewers. Final publication source, actual reviewer assignments and checks belong in that PR. Merge, other Issue/Project changes, deployment, worker enablement, cleanup and course submission remain outside this authorization. Document checks are recorded in Efe's addendum; no fresh product/live-service test is claimed.
