# Synthetic cleanup decision and delivery handoff

**Prepared:** 24 November 2026 · **Coordinator:** Efe (`@bufubro-1`)

**Tracking:** [#146 / AWS-SHARED-05](https://github.com/bufubro-1/HireTrack/issues/146),
[#98](https://github.com/bufubro-1/HireTrack/issues/98), DEL-03-02-D01 condition 7;
UC-03, FR-18, NFR-04–06.

This is a prepared handoff for the remaining #146 acceptance item. The
decision direction is recorded and reviewed; restricted actions in the
follow-up tasks still require their own authorization. On 24 November, the
PM explicitly authorized committing/publishing this handoff, creating the
three assigned follow-up Issues, opening a PR for Umut's review and posting
the #146/#98 backlinks. Issue closure and checkbox acceptance remain pending.

## Decision and verified inputs

The accepted direction is operator-controlled cleanup during a maintenance
window for approved synthetic data. Preserve live references, settle every
writer before inventory, approve a sanitized manifest, delete MongoDB before
exact S3 versions, and repeat the same manifest after interruption.
See the [dated decision update](../decisions.md#aws-shared-05--delivery-handoff-update--24-november-2026)
and [operating procedure](CLEANUP_OPERATING_PROCEDURE.md).

| Input | Exact reviewed revision / merge | Evidence and limit |
| --- | --- | --- |
| Decision #170 | Head `71123e6f88ae6f6f531c9274bce7790b716b44a7`; merge `66e97dd76f991cbb3724e313dcda1361d32c65a7` | [Umut approved the final record](https://github.com/bufubro-1/HireTrack/pull/170#pullrequestreview-5955823931). Documentation acceptance only. |
| API writer handoff #192 | Head `fa8269ae3a83a1840d3fca2f0e9b5efa89423756`; merge `f1fbf108e3f22d274de1a078119a79f213d8489f` | [Emirhan approved](https://github.com/bufubro-1/HireTrack/pull/192#pullrequestreview-5991403216); [API quiescence procedure](CLEANUP_API_QUIESCENCE.md). Live fencing remains unexecuted. |
| Operating procedure #196 | Head `ed5bd1c62a02a34fa9375388a7d414fd808fe434`; merge `d32e641f218ee328356b0251c31f49edcc3145ee` | [Final author response](https://github.com/bufubro-1/HireTrack/pull/196#issuecomment-7048385901). All five review records were inspected; none approves the final head. Independent procedure approval remains pending. |
| Read-only inventory #187 | Head `2df187fa128745f4b82582ee23b44d52ae3fb504`; merge `d4566d300a6f09a7aec7e6b33749ea550c5363f2` | [PM review](https://github.com/bufubro-1/HireTrack/pull/187#pullrequestreview-6013369525); [inventory contract](../architecture/AI_ASSESSMENT_INVENTORY.md). Its historical test results do not prove hosted cleanup. |

The reference baseline for this handoff is verified remote and local `main`
`d4566d300a6f09a7aec7e6b33749ea550c5363f2`. It is a review baseline, not
authorization to execute that revision. Any execution approval must pin the
reviewed procedure, inventory, source and deployed release separately.

## Owner responses and scheduling

| Owner | Recorded response / delivery | Remaining handoff and ETA |
| --- | --- | --- |
| Efe | Coordinates #146; API handoff merged in #192; publication authorized on 24 November. | Publish accepted decision and task links to #146/#98; obtain owner acknowledgment and report backlinks. No execution window selected. |
| Emirhan | [Direction approval](https://github.com/bufubro-1/HireTrack/pull/170#pullrequestreview-5954330219) and procedure #196 delivered before the recorded 24 November target. | CLN-01: revised access/settlement proposal and procedure review. Provisioning ETA is not established by delivery of the policy proposal. |
| Kaan | [Inventory and synthetic-fixture handoff](https://github.com/bufubro-1/HireTrack/issues/146#issuecomment-7009924853); #187 now merged. | Support the pinned reference/schema contract and CLN-03 late-insert case; further ETA requires acknowledgment. |
| Umut | [Decision approval](https://github.com/bufubro-1/HireTrack/pull/170#pullrequestreview-5955823931) and [independent acceptance scope](https://github.com/bufubro-1/HireTrack/issues/146#issuecomment-7037978575). | CLN-03 depends on a reviewed procedure and separately approved synthetic environment; execution ETA remains unconfirmed. |

No new agreement or date is inferred from ownership. Outstanding procedure
approval, observer capability and accepted-PUT settlement remain explicit
gates. Current-week report publication by Emirhan, Kaan and Umut remains
pending their own updates; their Week 7 reports remain historical.

## Separate follow-up tasks

The separately assigned Issues below track independent scopes. Their creation
was authorized by the PM; access, implementation and execution approval remain
separate from task tracking.

| Task / accountable owner | Deliverable | Acceptance and dependencies |
| --- | --- | --- |
| **[CLN-01 #229](https://github.com/bufubro-1/HireTrack/issues/229) — Operational settlement and access / Emirhan** | Obtain independent review of the current procedure, then present the least-privileged observer/operator/verifier access proposal, topology-specific MongoDB settlement evidence, checked clock offset/margin and an evidenced S3 accepted-PUT settlement path. | Link human review of the exact revision. Verify target Atlas observer support; sharded topology stays blocked without an approved check. Stable S3 listings or URL expiry alone never prove settlement. Provisioning, IAM changes and live tests need separate approval. No new runtime list/delete/admin grant or automatic object expiration. |
| **[CLN-02 #230](https://github.com/bufubro-1/HireTrack/issues/230) — Manifest-based cleanup implementation / Efe** | After approved scope and design, prepare a separately reviewed implementation using the pinned inventory, full identity checks, MongoDB-first ordering, exact S3 versions, idempotent replay and explicit incomplete dispositions. Emirhan operates any separately approved window; Kaan supplies inventory/schema support. | Synthetic proof must preserve all retained references, defer unresolved applications and reconcile every skipped entry. Full-retention and assessment-only scopes remain distinct. No application-deletion endpoint or background cleanup scheduler is implied. Implementation authorization does not authorize destructive execution. |
| **[CLN-03 #231](https://github.com/bufubro-1/HireTrack/issues/231) — Independent synthetic verification / Umut** | Review the procedure and prepare independent test coverage, with Kaan's fixtures and Emirhan's operational evidence. Run only the separately authorized environment and scope. | Cover the procedure's section 6.6 and the late-insert sequence below. Record exact source, environment, commands, counts and human review. Local mock tests, real-MongoDB tests and hosted Atlas/S3 evidence must be identified separately. Access or settlement uncertainty blocks execution. |

CLN-03 must explicitly exercise **application deletion before the delayed
worker insert is applied**, followed by refused publication and safe repeated
inventory/cleanup under the approved fences. The existing
[`application_deleted` fixture](../../backend/tests/ai/orphan_fixtures.py)
inserts and publishes first, then deletes the application; it does not prove
this interleaving. Do not record it as late-insert acceptance.

Assessment protection covers the global union of `resume.assessment_id`,
`ai_history[].assessment_id` and `ai_last_result.assessment_id`, including a
last result outside bounded history. Preserve cross-application references
and unknown identities. Malformed or unrecognized reference structures fail
closed. Verify retained exact S3 versions and sanitized output. No raw
candidate content, prompts, provider responses or credentials enter evidence.

## Retention, worker and closure boundaries

- SDD-D01's synthetic application-data retention remains 30 days after the
  final course demo; the demo date must be recorded before scheduling. This
  handoff selects no orphan-specific period and no real-candidate policy.
- Runtime S3 list/delete/admin privileges and automatic current/noncurrent
  version expiration remain outside the approved boundary.
- [#98's closure](https://github.com/bufubro-1/HireTrack/issues/98#issuecomment-7112473368)
  accepts its integration scope. Worker wiring and enablement remain under
  [#142](https://github.com/bufubro-1/HireTrack/issues/142), with the cleanup
  gates carried forward here and a separate explicit PM decision.
- Live Atlas/S3 settlement, destructive cleanup, operator provisioning and
  independent hosted verification are **NOT RUN** in this handoff.

Before marking #146's last item accepted, publish the accepted decision and
separate task links to both #146 and #98, and link the owners' current-week
reports or explicitly record outstanding owner acknowledgment. The
[PM Week 8 report](../reports/efe/WEEK_08_REPORT.md) records preparation only.
Decision/handoff closure must carry every open gate into the follow-up
tracking; it does not establish cleanup or worker acceptance.
