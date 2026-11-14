# Software Design Verification Record

**Tracking:** SDD-01 / DEL-01 / [Issue #68](https://github.com/bufubro-1/HireTrack/issues/68).
**Report:** [Software Design Report](../CMPE331/SOFTWARE_DESIGN_REPORT.md).

## Historical preparation evidence — 10–11 November 2026

The following text preserves the original report's section 8 verbatim. Its
commands, counts, review statements, task-stage references and pending actions
refer to those historical revisions; they are not fresh results or current
instructions. The report now contains 17 figures. PR #62 already exists, is
closed without merge as checked on 14 November, and has a COMMENTED TA review.
This documentation update changes no GitHub state.


### 8.1 Documentation Verification

Initial SDD-01 checks on 10 November 2026, before the AWS-MVP-01 revision:

| Command / inspection | Actual result and limit |
|---|---|
| `PLANTUML_JAR=/tmp/hiretrack-plantuml-1.2025.10.jar bash docs/design/render_diagrams.sh` | PASS: all 13 sources passed PlantUML syntax validation and produced SVGs locally. |
| `python3 docs/design/check_design.py` | PASS: 13 named sources, 13 valid SVGs, all 13 images embedded once, task-local links, balanced fences, 8 use-case traceability rows and 9 NFR decision rows. This does not validate runtime behavior or every UML semantic. |
| `bash -n docs/design/render_diagrams.sh` | PASS: shell syntax. A separate invocation without `PLANTUML_JAR` returned exit 1 with the expected actionable diagnostic. |
| OpenAPI completion-response comparison | PASS after correction: both UC-02 `202` response labels expose contracted `application_id` and `processing_status`; run lookup stays internal. Verified against the parsed `ResumeUploadCompletionResult` schema. |
| Visual inspection | Inspected all 13 SVG-derived previews using `rsvg-convert` and white-background contact sheets; checked participant labels, branches, relationships and diagram boundaries. Architecture/class layout was adjusted for readability. PDF page layout has not been tested. |
| Agent review | One read-only reviewer inspected models/report against code and contracts. It found one upload-response mismatch, corrected as described above. It did not verify runtime behavior, live settings or human acceptance; no second agent review is claimed. |

Tool provenance: PlantUML **1.2025.10**, downloaded from the official release
linked in the [rendering guide](../design/README.md), SHA-256
`4a01ea09b317180fb8e7eef712dfdca725409d2ee1919e4b5adfe9d8362b6fe5`.
The JAR and PNG inspection previews are temporary files outside the repository.
The version diagnostic reports missing Graphviz with exit 16; the script accepts
only that known diagnostic, then requires successful syntax/rendering checks.
Architecture/class sources explicitly use Smetana and need no Graphviz install.

Final staged-diff/whitespace and scope checks accompany the delivery commit.
Runtime suites, k6, SonarCloud and deployment checks were not run for this
documentation-only change. Historical CI reports are not fresh test results.

### 8.2 AWS-MVP-01 Revision Verification — 10 November 2026

- `PLANTUML_JAR=/tmp/hiretrack-plantuml-1.2025.10.jar bash docs/design/render_diagrams.sh`: PASS, all 13 sources validated and rendered; the two architecture images and UC-02 image changed.
- `python3 docs/design/check_design.py`: PASS, source/image/report matches, task links and heading anchors, 8/8 use-case rows, 9/9 NFR rows, and selected AWS-MVP-01 values across the report and decision records.
- `git diff --check`: PASS for this documentation revision. Existing decision-queue entries after the new dated record are preserved.
- The changed architecture and UC-02 previews were visually inspected. One read-only agent review of this revision found an obsolete index anchor; it was reproduced with the expanded checker, repaired to the current deployment model, and the checker passed. Legacy transition heading IDs are retained for historical links. There was no second review of this revision after that repair.
- No application, OpenAPI, deployment workflow, cloud resource, credit-balance or live TLS check was performed. User-approved direction is distinguished from pending implementation, team review and operational acceptance.

### 8.3 SDD-D01 Revision Verification — 10 November 2026

- `PLANTUML_JAR=/tmp/hiretrack-plantuml-1.2025.10.jar bash docs/design/render_diagrams.sh`: PASS, all 13 sources validated and rendered. Ten changed images reflect accepted decisions; three baseline images remain unchanged.
- `python3 docs/design/check_design.py`: PASS, all model/image/report matches, task links/anchors, 8/8 use-case rows, 9/9 NFR rows and accepted AWS-MVP-01/SDD-D01 values in report/records. The checker verifies document structure and selected terms, not complete UML semantics.
- `git diff --check`: PASS. The historical decision queue after its new current records is preserved byte-for-byte. Application/API/CI/dependency files are outside this revision.
- Changed diagrams were visually inspected from white-background SVG previews. The deployment legend was repositioned for readability. PDF layout is still a separate unchecked export task.
- One read-only agent review found two target-sequence gaps: fresh scorecard authorization per request, and a durable send-start marker plus unknown-outcome recovery after an SES crash. Both are now explicit in the report and diagrams; source inspection and successful rendering/checks verified the revisions. No second agent review after those corrections is claimed.
- There were no runtime, provider, cloud, identity-verification, performance or deployment checks. The proposed p95 target, account quotas and actual recovery/security behavior remain unmeasured implementation acceptance work.

### 8.4 Acceptance and Deferred Delivery

The package is ready for human acceptance only after the recorded documentation
checks and independent review. The coordinator owns the final acceptance record;
relevant backend, frontend, AI, workflow, DevOps/security and QA owners review
their design boundaries. Agent review supplements, and never replaces, human
review. There is no assumed approval from a named teammate or the course TA.

Review evidence belongs with **SDD-01**, its eventual Issue/PR and the relevant
owners' current weekly reports when updates are authorized. This task leaves
application behavior, API schemas, dependencies, CI, cloud resources, historical
reports and remediation acceptance checkboxes unchanged. Security impact is
documentation only: diagrams use no credentials or real candidate records.

Remaining delivery actions are to open the PR and request Yeşim's review by
11 November, resolve comments, obtain approval, then generate a PDF containing
the images and submit it over learn.bilgi by 15 November. Those external actions
and PDF export have not been performed as part of steps 1–5.

## TA feedback revision — 14 November 2026

**Scope:** Uncommitted documentation revision on `docs/68-ta-feedback`, based on
reviewed PR head `a3d90e6f61855d1a532ff7b60ebbc8bd745b162e`.
Verified current main for supplemental module inspection:
`a6dc0c6365a09fb2736b0ecafc69196f4d704331` (read-only GitHub API check).
No current-main integration, application change, API change, dependency
installation, CI change or cloud operation is included.

| Command / inspection | Actual result and limit |
|---|---|
| `python3 docs/design/check_design.py` before edits | PASS for the original 13-model candidate. Historical baseline counts are retained above. |
| Expanded checker before adding the requested artifacts | FAIL as expected: four missing sources/SVGs, missing PNG previews/embeddings, caption order and companion record. |
| `sha256sum /tmp/hiretrack-plantuml-1.2025.10.jar` | Matches `4a01ea09b317180fb8e7eef712dfdca725409d2ee1919e4b5adfe9d8362b6fe5`. Tool downloaded from the official pinned release; no application dependency added. |
| `PLANTUML_JAR=/tmp/hiretrack-plantuml-1.2025.10.jar bash docs/design/render_diagrams.sh` | PASS: all 17 sources passed syntax checks and produced SVGs plus white-background PNG previews. |
| `python3 docs/design/check_design.py` after edits | PASS: 17 named sources/SVGs/PNGs/embedded figures, ordered captions 1–17, task links/anchors, 8 UC rows, 9 NFR rows and recorded decision values. |
| `bash -n docs/design/render_diagrams.sh` | PASS: shell syntax. |
| `git diff --check` | PASS: tracked diff whitespace. Newly created text files were also checked for trailing whitespace and final newlines. |
| Visual inspection | All 17 PNGs inspected in contact sheets; four new module diagrams inspected individually. No clipped model boundaries or renderer error images observed. Full-size SVG links support zooming. GitHub-rendered Markdown and final PDF page layout remain unverified. |
| Static model comparison | Workflow, interview/scorecard, storage and worker declarations compared with pinned main `a6dc0c6`. Python functions, classes/protocols and embedded dictionaries are distinguished. Worker full-pipeline integration and strict expiry fencing remain target work at that snapshot. |
| Preservation / scope checks (`python3` standard-library inline assertions) | PASS: original report section 8 retained verbatim in this companion; original SDD-D01/AWS-MVP-01 and historical AWS-transition body retained verbatim. All changed/untracked paths are under `docs/`. Original main worktree change is outside this task and untouched. |
| Independent agent review | No blocking content defects found. One P2 checker defect: historical Frankfurt was required but current Stockholm was not checked. Reproduced with an in-memory obsolete-region substitution, then fixed. The same substitution now fails with current-region/model diagnostics; the normal checker passes. No second agent review after that correction is claimed. |

The region update follows Efe Emin Uzundemir's existing AWS-REGION-01 decision;
it is not a new architecture decision. Decision ownership is named without
inventing owner approval. Sanitized documentation uses no credentials or real
candidate records. Runtime suites, hosted providers, live AWS/Atlas, GitHub
rendering, PDF generation and Learn submission were not exercised.

Review/acceptance evidence belongs on PR #62 and Issue #68 when authorized.
At this documentation-stage handoff, the revision had not been committed,
pushed, posted or merged. The proposed TA reply was shown to the PM separately
and remains local; it is not part of the published design package.

## Main conflict reconciliation — 14 November 2026

**Scope extension:** The PM requested resolution of the two PR #62 conflicts.
The PR was verified OPEN, with head `a3d90e6` and main `a6dc0c6`; the previous
CLOSED observation above is historical. No fetch was needed.

A local `git merge --no-commit --no-ff --no-edit a6dc0c6365a09fb2736b0ecafc69196f4d704331`
was prepared on the isolated, unpublished `docs/68-ta-feedback` branch.
The earlier statement that no current-main integration was included describes
the preceding documentation-only stage, before this separately requested step.
The 36 pre-integration changed/untracked files were backed up under `/tmp`.

- Resolved `docs/decisions.md`: keep verified main's region, worker proposal,
  owner responses and historical queue; insert the preserved SDD-D01/AWS-MVP-01
  report decisions and the named attribution clarification.
- Resolved `docs/architecture/AWS_TRANSITION.md`: keep main's 13 November
  status, historical pilot/secret/cost follow-up, W5 checkpoint and original
  staging/inventory evidence; insert the dated 10 November report-design
  snapshot with an explicit historical boundary and Stockholm supersession.
- Keep the automatic `docs/README.md` merge, including main's integration QA
  and W5 links, and restore the 14 November report revision note.
- Standard-library assertions passed: verified-main text in both conflict files
  is unchanged outside the inserted design records. The other 33 previous local
  changed/untracked paths remain byte-for-byte unchanged by integration.
- `python3 docs/design/check_design.py`: PASS for 17 diagrams, figure order,
  task links/anchors, 8 UC rows, 9 NFR rows and design/region selections.
- `bash -n docs/design/render_diagrams.sh`: PASS.
- `git diff --check` and `git diff --cached --check`: PASS after resolution.
- `git diff --name-only --diff-filter=U` and `git ls-files -u`: empty after
  staging the two resolved documents.

No application/runtime file is changed relative to verified main. Runtime
suites were not rerun for the documentation-only resolutions. Existing main
worktree changes are untouched. At the conflict-resolution handoff, the local
merge had not been committed; GitHub conflict status could not clear until
an authorized commit/push was made.
No PR comment, acceptance, deployment or merge into main was performed.

## Publication authorization — 14 November 2026

The PM subsequently authorized committing and pushing the prepared changes to
PR #62's existing `docs/sdd-01-ta-review` branch. No PR comment is authorized;
the response draft remains local. Publication uses a normal fast-forward push,
retaining both the reviewed PR head and verified main as merge parents.
This authorization does not approve the design, close an Issue, deploy the
application or merge the PR into main. Exact publication SHA and remote checks
are recorded by the resulting commit and PR check history.
