# Emirhan — Week 2 Task and Evidence Record

**Period:** 12–18 October 2026
**Owner:** Emirhan Sandal
**Last updated:** 16 October 2026
**Working branch:** `emirhan_feat`

Sources: [Personnel plan](../../PERSONEL_PLAN.md),
[W1 backlog](../backlog/WEEK_01_BACKLOG.md),
[W1 closure](../closure/WEEK_01_CLOSURE_REPORT.md),
[course delivery rules](../../CMPE331/syllabus.md).

## Tasks

| Task | Status | Completion evidence |
|---|---|---|
| Sync working branch with current `main` | Completed locally | `origin/main` `ef9fa6c` merged into this branch; workflow, AI decisions, and QA scenarios are present in the working tree. |
| W1-02: GitHub Project setup and backlog import | Completed | [HireTrack Project #2](https://github.com/users/bufubro-1/projects/2) verified with admin access. Configured `Week 3 Plan`, `Kanban`, and `Hafta 1` views, tracking fields, 8 epic draft items, and imported issues W1-01–W1-07. |
| Verify GCP project access | Foundational setup completed | Verified `hiretrack-staging` project and `hiretrack.bilgi@gmail.com` account. Provisioned Free Trial billing/budget alert, required APIs, `europe-west3` Artifact Registry repository, private GCS bucket, least-privilege runtime service account, and Firebase project linkage; secrets, Atlas, and live Cloud Run service remain pending. |
| Cloud Run / Firebase / GCS / Secret Manager architecture | Partially implemented | [Architecture](EMIRHAN_CLOUD_ARCHITECTURE.md) and [PlantUML](EMIRHAN_CLOUD_ARCHITECTURE.puml); foundational GCP resources provisioned per design. Secret values, Atlas connectivity, signed URL/retention decisions, and live Cloud Run service remain pending. |
| Quality control and CI plan | Partially verified | [CI plan](EMIRHAN_CI_QUALITY_PLAN.md); frontend test/lint/build passed, OpenAPI lint returned valid warnings. In the Python 3.12 Cloud Run image, health tests achieved 2 PASS; workflow rollout continues in Week 3. |

## BLK-01 — Access check (closed)

- During the 14 October re-verification, `gh auth status` reported that the
  active `Emoli22` token was invalid. Project listing/creation/import was not
  attempted with an invalid session.
- Verified the GitHub CLI account over the network: `Emoli22`.
- The initial Project listing attempt returned `missing required scopes [read:project]`.
  The user completed device authentication and the CLI reported
  `Authentication complete`, resolving the token scope blocker.
- After re-authentication, `gh project list --owner bufubro-1 --format json`
  returned `projects: [], totalCount: 0`. This indicated that no Projects were
  visible to `Emoli22` at that moment, without ruling out private Projects to
  which the account lacked access.
- CLI repository permission check: `push: true`, `triage: true`, `admin: false`,
  `maintain: false`. Repository write access does not grant user-owned Project
  administration rights.
- Existing repository issue list (all states, limit 100) returned empty at that step.
- Attempting `gh project create --owner bufubro-1 --title 'HireTrack — MVP Delivery'`
  was rejected with `Emoli22 does not have permission to create projects on ownerId`.
  No Project or issue was created at that point, keeping BLK-01 open.
- Required follow-up action: `bufubro-1` either shares the link to the existing
  Project or creates it with the target configuration and invites `Emoli22` with
  Admin access in Project settings. Once accepted, admin access is re-verified.
- The connected GitHub connector was also authenticated as `Emoli22` and
  returned 404 on a repository metadata query, which does not prove the
  repository is missing. Cloning via the CLI succeeded.

## Post-access import steps

The import payload is maintained in the [JSON file](../../planning/PROJECT_BACKLOG_IMPORT.json).
The 8 epic draft items and 7 W1 issue definitions from that source were imported
into GitHub Project #2.

Before importing, existing Project items and repository issues were checked so no
duplicate records were created. Fields, views, epics A–H, and tasks W1-01–W1-07
from the W1 backlog were imported.

On 16 October, the user verified admin access to the existing private
Project #2; fields and views were configured, and epics A–H along with issues
W1-01–W1-07 were linked, closing BLK-01. Historical `Done` source records do not
constitute new acceptance/approval evidence; live GCP deployment and CI/CD
implementation tasks remain separate items.

## 14 October verification summary

- `frontend`: after `pnpm install --frozen-lockfile`, `pnpm test`, `pnpm lint`,
  and `pnpm build` passed; Vitest result: **5 files / 24 tests passed**.
- `api/openapi.yaml`: YAML parsing and Redocly validation passed. Redocly
  reported two warnings regarding `info.license` and a missing 4XX response on
  `/health`, with zero validation errors.
- `PROJECT_BACKLOG_IMPORT.json` validated as JSON and was imported into
  Project #2 on 16 October.
- Backend dependencies were installed in a temporary environment. When resolving
  current version ranges under Python 3.14, both tests discovered in
  `tests/test_health.py` timed out after 10 seconds during the `TestClient`
  call. This result is not a PASS and requires version pinning/compatibility
  review with Efe.
- Secret pattern check found only the intentional placeholder MongoDB URI in
  `backend/.env.example`; no real credentials were detected.
