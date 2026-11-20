# PR #111 independent QA review

Date: 15 November 2026. Reviewer: Umut (`@umuterginkaya`), with Codex assistance.
Tracking: #93 / #94; UC-04/05/06, FR-11/13/16.
Disposition: **REQUEST CHANGES; independent human review remains required.**

Reviewed source: `77b409f30149d3a94038652f4a0208ed3ad10f0b`.
Verified main reference: `0b75b4b0b82faaeefbdc0d0b2d104e3de29099c7`.
Both review source archives were retrieved through read-only GitHub requests.
The separate authorized #123 main integration is recorded in the testing report;
no PR #111 source edit, checkout, PR edit or review submission was performed.

## Findings

### P2 - Preserve uncertain scorecard operations across input edits

Location: [`frontend/src/Interviews.tsx:590`](https://github.com/bufubro-1/HireTrack/blob/77b409f30149d3a94038652f4a0208ed3ad10f0b/frontend/src/Interviews.tsx#L590),
also the rating handler at line 569.

When a draft create commits but its response is lost, Save draft retains an old
workflow revision and offers identical replay. Editing a justification or rating
clears both operation references. Saving now creates a new operation ID with the
old revision and changed content. The server returns 409; reloading discards the
new unsaved content. This needs no competing human operation.

The separate React reproduction failed at the intended payload-equality
assertion: the second request changed its operation ID and criteria while both
requests used revision 3. An independent actual-route probe verified create 201,
changed operation at stale revision 409, identical original replay 201 and exactly
one persisted scorecard. API routing/authentication were real; storage was an
explicit isolated mongomock double. No authorization bypass was observed.

Keep the pending operation's complete body until reconciliation, or prevent
editing/new mutations while its outcome is uncertain. Cover lost create/update
responses followed by editing, and the equivalent submit-replay boundary.
This corroborates the PM's latest existing finding; it is not a newly discovered
production vulnerability. Owner: Barkin, #94.

### P2 - Resolve the shared application-list dependency before acceptance

Location: [`frontend/src/applications.ts:329`](https://github.com/bufubro-1/HireTrack/blob/77b409f30149d3a94038652f4a0208ed3ad10f0b/frontend/src/applications.ts#L329),
application pagination/filter helpers; backend dependency #86 / PR #138.

On this exact PR's actual FastAPI routes, 21 synthetic applications yielded only
20 items and no `next_cursor`. Valid `job_id` and `state` filters returned 422.
The shared helper therefore cannot provide complete filtered recruiter or
interviewer lists against this backend. #138 remains a separate integration gate;
do not add a competing pagination implementation to #111. Reconcile the reviewed
backend with #63/#111, then rerun complete list and role journeys. Owners: Efe /
Emirhan for #86/#138, Barkin for frontend reconciliation.

## Fresh execution

Existing QA image: `sha256:58e8d873f0f0cbf548a79351533fabc55d92edd508f4448ac083007f301e1779`.
Node 22.13.0 / pnpm 11.28.5; existing dependencies reused after byte-equivalence
checks of `package.json` and `pnpm-lock.yaml` with normalized line endings.
No dependency installation or image build/pull. Containers used `--network none`.

Commands below ran in a disposable copy of the exact PR frontend. The probe was
extracted from the PM's existing review; it was excluded from the committed suite.

| Command | Actual result |
|---|---|
| `pnpm exec vitest run --exclude src/Scorecard.review-probe.test.tsx --maxWorkers=1 --no-file-parallelism` | PASS: 14 files, 114 tests |
| `pnpm exec vitest run src/Scorecard.review-probe.test.tsx --maxWorkers=1 --no-file-parallelism --reporter=verbose` | FAIL: 1 test, intended payload-equality assertion |
| `pnpm lint` | PASS |
| `pnpm build` | PASS |
| `python /probe.py` with exact-head app/tests/API read-only mounts | PASS: list truncation/422 and create/conflict/replay observations above |

The first probe attempt failed at a selector because the temporary extraction
decoded GitHub UTF-8 with a Windows legacy encoding. Correcting only the harness
decoding produced the intended assertion failure. It is not counted as a product
finding. Full backend suites were not rerun for #111; the actual-route probe is
narrower evidence. The 114-test run uses serial execution, not default `pnpm test`.

Current exact-head GitHub CI run: [43725382610](https://github.com/bufubro-1/HireTrack/actions/runs/43725382610),
both jobs SUCCESS when read. Selected green CI does not remove the two findings.
Earlier PDF/transition/reopen fixes are preserved and are not repeated as open
defects. Real browser/hosted role journeys, S3, SES and provider acceptance were
not executed for #111 here. No raw candidate data or provider payload was used.

## Review publication draft

Request changes on head `77b409f`: the uncertain scorecard-write operation is
discarded by input edits, and complete list/filter integration still depends on
#138. Fresh synthetic UI and actual-route probes corroborate both existing
findings. The 114 committed frontend tests, lint and build pass under the commands
above. Please preserve pending payloads, add regression coverage and reconcile the
list backend before rereview. This review does not authorize merge or establish
live/course acceptance. Record corrected-SHA evidence in #93/#94/#86/#92 and the
owner's current weekly report.

Publication requires explicit authorization to submit a GitHub review. Do not
resolve existing threads, change reviewer assignments or merge. Review evidence
belongs on [PR #111](https://github.com/bufubro-1/HireTrack/pull/111); this local
document is not a submitted GitHub review or independent human acceptance.
