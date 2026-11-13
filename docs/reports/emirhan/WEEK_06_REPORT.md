# Emirhan Sandal — Week 6 work report

**Period:** 9–15 November 2026<br/>
**First plan and evidence review:** 10 November 2026<br/>
**Scope:** DevOps, cloud, and security assignments from Weeks 1–6

**13 November handoff:** See
[Continue on a new computer](CONTINUE_ON_NEW_COMPUTER.md) for setup,
resource identifiers, historical checks and the current resumption order.
On 13 November, fetched main `b6db386` contains merged PRs #55, #57,
#58, #66 and #67. The dated review states below describe the earlier
10 November snapshot. Reconcile the newer main before the next deployment.

**Branch synchronization:** Merged `origin/main` at `c5b227f` into local
`emirhan_feat` as `bd065ed`. The merge retained `48dd477` and its October GCP
closure evidence. The Week 2 team report conflict was resolved using the
current document locations. The branch is zero commits behind the fetched
`main`.

Before publication, the branch incorporated `origin/main` at `eab765c`,
including the team's revert of the premature design merge in
[PR #61](https://github.com/bufubro-1/HireTrack/pull/61).

## Assignment and evidence review

| Week | Assignment | Evidence at 10 November | Carryover |
|---|---|---|---|
| 1 | GCP project access, CI and quality plan, W1-06 risk traceability, and W1-02 Project setup inherited from Efe | W1-06 is recorded as done. The Week 2 owner report records resolution of BLK-01, Project setup and backlog transfer, and the GCP and CI planning outputs. [Week 1 backlog](../backlog/WEEK_01_BACKLOG.md) · [Week 2 owner report](EMIRHAN_WEEK_02.md) | Verify current [Project #2](https://github.com/users/bufubro-1/projects/2) access and issue/evidence links. Historical setup does not verify current item status. |
| 2 | GCP architecture, foundational resources, staging CI/OIDC and shared security decisions | [PR #18](https://github.com/bufubro-1/HireTrack/pull/18), [CI](https://github.com/bufubro-1/HireTrack/actions/runs/38891186277) and [GCP staging run](https://github.com/bufubro-1/HireTrack/actions/runs/38891469045) are recorded as historical evidence for the first private revision. [CI quality plan](EMIRHAN_CI_QUALITY_PLAN.md) | Retain the historical evidence. Reverify equivalent identity, deployment and storage boundaries on AWS. Carry upload, retention and notification security reviews into AWS-02. |
| 3 | GitHub Actions and staging checks, Atlas secret/network, credential remediation, Project evidence | [Week 3 closure](../closure/WEEK_03_CLOSURE_2026-10-25.md) records CI/OIDC foundations and missing Atlas-connected health evidence. The [Week 3 plan](../weekly_plan/WEEK_03_PLAN.md) tracks the historical Atlas credential exposure. | Efe and Emirhan need private confirmation of credential rotation or revocation and the new scoped Atlas connection. Keep DEP-01 open pending authenticated `ok/connected` health evidence. |
| 4 | W4-06 staging delivery, same-revision API/frontend, Atlas and Project evidence. Security review for RBAC, workflow and AI/PDF audit. | The [Week 4 backlog](../backlog/WEEK_04_BACKLOG.md) and [issue #26](https://github.com/bufubro-1/HireTrack/issues/26) define the acceptance gate. [PR #54](https://github.com/bufubro-1/HireTrack/pull/54) prepares an earlier synthetic Lambda pilot and has an open change request. | Record with Efe whether the pilot retains a separate purpose. Carry same-revision delivery, access and review evidence into AWS-01/02. GCP deployment and cleanup are separate decisions. |
| 5 | Provider-neutral CI quality gates and AWS-01 setup, IAM/OIDC, private storage, secrets, network, logs, budget, and manual staging | [CI](../../../.github/workflows/ci.yml) runs backend and frontend checks. The [staging workflow](../../../.github/workflows/deploy-staging.yml) remains manual and GCP-specific. [PR #55](https://github.com/bufubro-1/HireTrack/pull/55) includes follow-up to the frontend review under the earlier topology. | Map remaining AWS-01 acceptance to the EC2 target. Confirm the AWS project and eligible Region, cost controls, and deploy/runtime separation before provisioning. Review the PR #55 corrections against same-origin EC2 delivery. |
| 6 | AWS-02 monitoring and security, object/secret/IAM/retention, same-commit deployment, and design diagrams | [PR #59](https://github.com/bufubro-1/HireTrack/pull/59) contains the design and diagrams. Its merge was reverted in [PR #61](https://github.com/bufubro-1/HireTrack/pull/61). [PR #58](https://github.com/bufubro-1/HireTrack/pull/58) documents lease and replay acceptance scenarios. [PR #57](https://github.com/bufubro-1/HireTrack/pull/57) remains draft, and [PR #56](https://github.com/bufubro-1/HireTrack/pull/56) has open upload recovery findings. | Review the AWS-02 security evidence and implementation dependencies for the 13 November staging checkpoint. Confirm the diagrams for the 15 November course delivery with the team. |

## Work order and acceptance evidence

1. **AWS-01 and DEP-01 preflight (Emirhan, with Efe).** Reconcile the project
   Region with the Frankfurt design, settle the status of the earlier Lambda
   pilot, and confirm the cost/alert owner and Atlas credential remediation.
   Record reviewed deploy and runtime roles, secret delivery, public-IP HTTPS,
   and the private access boundaries before any live work.
2. **AWS-02 security review (Emirhan, with Efe, Barkın, Kaan and Umut).**
   Review the GCS-to-S3 contract, signed headers, exact verified version,
   expired worker claims, and replay cleanup against the accepted design.
   Use the [PR #58](https://github.com/bufubro-1/HireTrack/pull/58) cases to
   track missing implementation and live evidence. Carry the approved
   synthetic-data deletion rule and 14-day operational log retention into
   separate acceptance checks. Confirm that logs and evidence exclude
   credentials, upload URLs and candidate content.
3. **Staging and design delivery.** Capture the deployed source SHA, image
   digest, HTTPS and SPA checks, authenticated Atlas-connected health, and
   positive/negative upload results when the implementation is available.
   Link the evidence to issue #26 and Project #2 after access is confirmed.
   If the 13 November staging checkpoint slips, record the effect with Efe
   on the 15 November design delivery and 16 November live test start.

The [personnel plan](../../PERSONEL_PLAN.md) and [project plan](../../PROJECT_PLAN.md)
define ownership and dates. The [design PR](https://github.com/bufubro-1/HireTrack/pull/59)
records the proposed EC2/S3 design and diagram sources for course review.
The Stockholm smoke tests in this report are separate from approval of
that design.

## Checks on 10 November

| Check | Result |
|---|---|
| `git rev-list --left-right --count HEAD...origin/main` | `2 0` after synchronization. The two branch commits include the merge and the historical closure commit. |
| `git diff origin/main --check` | Passed for the synchronization before restoring local edits. |
| `python3 docs/design/check_design.py` | Historical check on the design snapshot before the revert. Passed for 13 model sources and SVGs, 8 use cases, 9 non-functional requirements, and selected design references. |
| AWS, Atlas and Project acceptance | Live AWS settings, Atlas credential rotation and connected health, current Project item status, and same-commit AWS deployment are unverified. |

## 10 November — AWS-01 and DEP-01 preflight

| Gate | Evidence | Next action |
|---|---|---|
| AWS project access and Region | Emirhan confirmed the assigned Region in chat as Europe (Stockholm), `eu-north-1`, on 10 November. The authenticated `hiretrack` profile can read the Stockholm EC2 inventory. `describe-instances` and `describe-addresses` each returned zero. AWS-MVP-01 specifies Frankfurt, `eu-central-1`. | Record the proposed move of the AWS deployment target to Stockholm with Efe. Once the design change is approved, align the architecture sources and validate service availability, cost and the Atlas connection from the selected host. |
| Same-revision staging | `deploy-staging.yml` is a manually dispatched GCP API deployment. `ci.yml` runs backend and frontend checks independently of staging. | Keep the acceptance gate open until a reviewed AWS release can identify the source SHA and artifact digests for both API and frontend. |
| Atlas identity and readiness | In the 21 October [owner report](../efe/WEEK_03_REPORT.md#3-ortak-kararlar-ve-blokajlar), Efe reported completion of the credential rotation or revocation and access review. Commit `25d47d7` records the statement. Independent evidence and live Atlas-connected staging health are pending. | Obtain a sanitized reference from Efe. After the staging identity and egress are approved, capture a health result with both `status=ok` and `database.status=connected`. |
| AWS-02 contract | The current OpenAPI document still requires GCS signed headers and object generations. | Review the S3 contract with Efe and the implementation owners before testing live uploads. |

Local checks on the synchronized branch:

- `python3 docs/design/check_design.py` passed again.
- `cd frontend && pnpm exec vitest run` passed 56 tests across eight files with
  existing dependencies. pnpm could not verify dependencies against its store
  because the store lock was on a read-only filesystem.
- `cd backend && python3 -m pytest tests/test_health.py -q` could not start
  because the available interpreter has no pytest installed.

### EC2 cost check

The AWS Free Tier API returned an active Free plan, USD 160 in remaining
credits, and a plan expiration date of 6 May 2027. The AWS Price List returned
Stockholm Linux On-Demand rates of USD 0.0432 per hour for `t3.medium` (x86)
and USD 0.0344 per hour for `t4g.medium` (Arm64), with gp3 at USD 0.0836 per
GB-month. The estimate assumes 20 GB of gp3 storage and one stable public
IPv4 retained for 730 hours at USD 0.005 per hour.

| Candidate | 40 compute hours per month | 730 compute hours per month |
|---|---:|---:|
| `t3.medium` | USD 7.05 | USD 36.86 |
| `t4g.medium` | USD 6.70 | USD 30.43 |

Keeping the disk and IPv4 for a full month costs approximately USD 5.32
with the instance stopped. Estimates exclude tax, data transfer, snapshots
and supporting services such as ECR, S3 and CloudWatch. Use the x86 candidate
for the initial estimate and reconsider Arm64 after validating the image and
worker dependencies. Proposed operating controls are one instance, Standard
CPU credit mode, and a shutdown schedule limited to rehearsals and demos.

Emirhan confirmed a USD 160 total project budget through 31 December 2026.
From 10 November through 31 December inclusive (1,248 hours), retaining
20 GB of gp3 and a stable IPv4 for the whole period costs approximately
USD 9.10. Including 80 hours of `t3.medium` compute brings that estimate
to USD 12.55. Running the instance continuously over the same period
brings it to USD 63.01. These are pre-credit estimates for compute, disk
and IPv4 only. Account for supporting services separately in the
USD 160 project total. Any monthly alert is an operational threshold
within that total and needs a separate configuration decision.
[EC2 pricing](https://aws.amazon.com/ec2/pricing/on-demand/) ·
[EBS pricing](https://aws.amazon.com/ebs/pricing/) ·
[Public IPv4 pricing](https://aws.amazon.com/vpc/pricing/)

### Free plan instance selection

In Stockholm, `describe-instance-types` returned `FreeTierEligible=true`
for `t4g.micro`, `t3.micro`, `t4g.small` and `t3.small`.
`describe-instance-type-offerings` listed all four for the Region. The
Stockholm Linux On-Demand price list returned the following rates.

| Instance | Architecture | RAM | USD/hour | Period estimate |
|---|---|---:|---:|---:|
| `t4g.micro` | Arm64 | 1 GiB | 0.0086 | 9.79 USD |
| `t3.micro` | x86-64 | 1 GiB | 0.0108 | 9.96 USD |
| `t4g.small` | Arm64 | 2 GiB | 0.0172 | 10.47 USD |
| `t3.small` | x86-64 | 2 GiB | 0.0216 | 10.83 USD |

The estimate uses 80 compute hours and retains the 20 GB gp3 disk and one
stable IPv4 for the full 1,248-hour planning period. It excludes supporting
services, tax and transfer.

Use one `t4g.small` in Standard CPU credit mode as the first candidate.
The additional memory over `t4g.micro` costs about USD 0.69 over 80 compute
hours and provides room for the OS, proxy, API and one PDF worker. Build
and test the exact Arm64 image and pinned dependencies before launch.
If the Arm64 build or runtime checks fail, use `t3.small` with the x86-64
image. The 2 GiB capacity assumption needs a synthetic PDF rehearsal and
the five-minute, ten-user metadata API check. Record peak memory, restarts
and p95 latency. Use a prebuilt frontend and backend image, limit the
worker to one concurrent PDF for the first rehearsal, and stop the host
outside scheduled sessions. Allocate the stable IPv4 when public HTTPS
and the Atlas allowlist are ready for rehearsal. A retained IPv4 is billed
while the host is stopped. Review its release after the last demo.
[EC2 Free Tier eligibility](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/LaunchingAndUsingInstances.html)

### ARM64 dependency preflight

Resolved `backend/requirements.lock` with `pip download --only-binary=:all:
--require-hashes` targeting CPython 3.12 and Linux AArch64. All 60 wheel
files resolved and passed the lockfile hash check. A disposable AMD64
Python 3.12 container installed from the same lockfile and ran
`python -m pytest -p no:cacheprovider -q tests/test_health.py
tests/ai/test_pdf_extraction.py` with 18 passed and one Starlette
deprecation warning. A temporary Docker BuildKit builder then installed
the lockfile on `linux/arm64` with emulation, asserted `aarch64` in Python,
and ran the same tests without network access. It reported 18 passed with
the same warning. The checked-in `backend/Dockerfile` also built successfully
with `docker buildx build --platform linux/arm64 --output type=cacheonly backend`.
At that point it installed from `requirements.txt` and resolved PyMuPDF 2.1
instead of the tested lockfile's 2.0. The status update below records the
subsequent alignment and image-level checks. These checks use synthetic PDFs
and do not establish peak RAM on EC2 or cover the complete application
and PDF worker deployment.

### DEP-01 evidence handoff

- **SEC-01.** An authorized Atlas project member can check the Project
  Activity Feed for the database-user update or deletion around 21 October.
  Record the event date, action and a private reference with Efe, plus
  confirmation that the access review was completed. The Activity Feed
  records identity changes. Access review evidence is a separate record.
  [Atlas database user activity](https://www.mongodb.com/docs/atlas/security-add-mongodb-users/)
- **DEP-01.** Confirm the new application identity is scoped to the demo
  database and the Atlas IP access list permits the approved staging host
  egress. Verify the runtime receives the configured `MONGODB_URI` through
  the approved secret path. Keep its value within the authorized system.
- **Staging acceptance.** From the approved environment, verify that the
  running revision's `GET /v1/health` returns both `status=ok` and
  `database.status=connected`. The endpoint can return HTTP 200 for a
  degraded response, so check the JSON values. Record those two values,
  the source SHA and deployment run. [W4-06 tracking](https://github.com/bufubro-1/HireTrack/issues/26)

From the approved staging environment, set `STAGING_ORIGIN` to the HTTPS
origin without a trailing slash and run:

```bash
set -o pipefail
curl --fail --silent --show-error --max-time 10 "${STAGING_ORIGIN}/v1/health" |
  jq -e '.status == "ok" and .database.status == "connected"'
```

The JSON predicate accepted a synthetic connected response and rejected a
synthetic degraded response locally.

The workspace has no Atlas CLI or configured Atlas management credentials
in the shell. Issue #26 is open and has no comments with additional evidence.
SEC-01 remains awaiting evidence and DEP-01 remains open.

### Status update for W4-06 / AWS-01 / AWS-02

Prepared for [issue #26](https://github.com/bufubro-1/HireTrack/issues/26).

| Waiting item | Owner or reviewers | Evidence needed to proceed |
|---|---|---|
| SEC-01 credential remediation and DEP-01 staging connection | Efe and Emirhan | Efe's 21 October report records the remediation. Add a sanitized private evidence reference, then confirm the new staging identity, the approved egress allowlist entry and secret delivery. Capture `ok/connected` for the deployed revision. |
| Stockholm target and earlier Lambda pilot | Efe and Emirhan | Record the move from the Frankfurt design to the confirmed Stockholm project Region. Decide whether [PR #54](https://github.com/bufubro-1/HireTrack/pull/54), which still has requested changes, remains a separate pilot. |
| AWS-02 review and implementation | Efe, Emirhan, Barkın, Kaan and Umut | [PR #55](https://github.com/bufubro-1/HireTrack/pull/55) now documents the requested API base, routes and SPA checks for the earlier gateway topology. Reconcile those checks with the current same-origin EC2 target. [PR #58](https://github.com/bufubro-1/HireTrack/pull/58) documents the requested lease-expiry and S3 replay/cleanup cases. The GitHub change requests remain open, and implementation and live tests still need evidence. [PR #56](https://github.com/bufubro-1/HireTrack/pull/56) has upload recovery findings and [PR #57](https://github.com/bufubro-1/HireTrack/pull/57) is draft. |
| AWS staging acceptance | Emirhan with Efe, Barkın and Umut | Capture the source SHA and image digest, public HTTPS and SPA checks, scoped Atlas connectivity, and a synthetic upload and PDF worker rehearsal. Measure memory and p95 latency before confirming the 2 GiB instance size. |
| W1-02 / W4-06 Project evidence | Emirhan | A read-only GitHub GraphQL query for Project #2 returned `INSUFFICIENT_SCOPES` because the current CLI authorization lacks `read:project`. Verify the statuses of issues #26–#31 with a Project-authorized account or provide a sanitized Project reference. |

The local Dockerfile now installs from the existing hash-checked Python
lockfile used by CI. This makes the built image use the same package versions
as the health and PDF tests and avoids the PyMuPDF 2.0/2.1 drift found during
the ARM64 preflight. A temporary Buildx build for `linux/amd64,linux/arm64`
used the revised Dockerfile and appended the health and PDF tests. On
each architecture, Python reported PyMuPDF 2.0 and the 18 tests passed
with the existing Starlette deprecation warning. Test execution had no
network access. The builder was removed after validation.

### W4-06 / AWS-01 same-origin staging rehearsal

`compose.staging.yaml` builds the frontend and API from the same checkout.
The frontend bundle uses `/v1`, and the web container forwards that prefix
to the API over the Compose network. Only the web port is published on
loopback. Known frontend GET/HEAD routes serve the SPA entry point. Missing
assets and API errors keep their own status codes.
Compose waits for the API to answer HTTP before starting the web proxy.

```bash
docker compose -f compose.staging.yaml up --build
```

Open `http://127.0.0.1:8080`. Set `STAGING_PORT` to use a different local
port. The default rehearsal can check routes and builds without database
secrets. Live data requires the approved Atlas connection and runtime
secret delivery. The Compose rehearsal uses HTTP on loopback. Public HTTPS,
AWS deployment and the Atlas-connected check remain separate evidence.

**Local verification:** Compose built and started both containers on x86-64.
The same-origin bundle used `/v1`. Six SPA GET routes and a HEAD request
returned HTML, missing assets and unknown paths returned 404, an unknown
API route returned JSON 404, and POST to a browser-only path returned 403.
The initial run returned a transient 502 while the API booted. After adding
the readiness gate, `docker compose up --build --detach --wait` followed by
the first health request passed with the expected `degraded/not_configured`
state for a rehearsal without credentials. An ARM64 frontend image build
also passed. The test containers and their networks were removed.

### AWS-01 first Stockholm smoke preflight

Read-only AWS CLI checks found zero existing EC2 instances, an available
default VPC with an active internet-gateway route, and three available
default subnets. The AWS public parameter resolved to Amazon Linux 2023
AMI `ami-0073641137e019ef3` in `eu-north-1`. EC2 reported it available
for Arm64 with an 8 GiB minimum root volume.

The sole instance profile is the generic default AWS service access role.
It includes full S3 and DynamoDB permissions and ECR power-user access.
Default Systems Manager host management is disabled, and both existing
security groups have ingress rules. Prepare a dedicated EC2 role scoped
to the smoke management channel and, when needed, pull access to the
reviewed image repositories. Use a dedicated security group with zero
inbound rules. The AWS Run Command document is available for a CLI check
against loopback. The local Session Manager plugin is absent.

The planned smoke uses one `t4g.small`, Standard CPU credits, encrypted
20 GB gp3 and required IMDSv2. An auto-assigned IPv4 provides outbound
internet access during the test. Reserve a stable IP for the HTTPS and
Atlas rehearsal. A two-hour run is estimated at about USD 0.05 for
compute, disk and IPv4, excluding transfer and supporting services.
If the 20 GB disk is retained after stopping, it costs about USD 1.67
per month at the observed rate.

Compose accepts `STAGING_API_IMAGE` and `STAGING_WEB_IMAGE` so the host can
use prebuilt ARM64 images. Local rendering verified both digest references,
the private API and loopback web binding. After the images are available
on the host, start them with
`docker compose -f compose.staging.yaml up --no-build --detach --wait`.
Record their digests and the synthetic health result, then stop the host.
Atlas credentials and public HTTPS are outside this first smoke.

### AWS-01 synthetic smoke execution

Created isolated smoke resources in Stockholm under
`hiretrack-smoke-lsoviwpo`: a dedicated EC2 profile, a security group with
zero ingress and HTTPS-only egress, and two private ECR repositories for
API and web. The EC2 role uses the Systems Manager managed-instance
baseline and pull-only access to these two repositories. The repositories
use immutable tags, AES-256 encryption and basic scan on push.
The image tag identifies local work based on `bd065ed9b6d3`; it is not
evidence of a clean or reviewed Git release.

| Artifact | ARM64 ECR manifest digest |
|---|---|
| API | `sha256:1ffca9084c972dc754dc1ef118b27ff83077c9c5ce6c7b0ee6b8ea1c592ce711` |
| Web | `sha256:02a992d2406a6f45ce8bc093c56a1ec28232188ffe82de95ed7392818318d24f` |

The EC2 dry run passed. Instance `i-06091e0a80a18b51b` launched in
`eu-north-1` and appeared as Online in Systems Manager. The first Run
Command (`0fda4b5e-bba0-4a70-9e12-172cc06a1545`) pulled both images and
started the containers, but its initial HTTP check received a connection
reset. The instance was confirmed stopped before retrying with explicit
API and web readiness checks.

The retry on the same instance passed in Run Command
`05217095-d2fc-49bd-83c8-8d2dec327bf3`. The native Arm64 host used the two
verified digests. It returned `degraded/not_configured` as expected for
the credential-free smoke. Three SPA routes, a JSON API 404 and a missing
asset 404 passed. EC2 reported Standard CPU credits. The post-check Docker
sample was about 62 MiB for the API and 5 MiB for web. It excludes a live
Atlas connection, a PDF worker and peak load.

After the retry, EC2 confirmed the instance state as `stopped` and its
public IPv4 as unassigned. The encrypted root disk and private ECR images
are retained for follow-up. No Elastic IP was allocated.

### AWS-01 public HTTPS preparation

Added the optional `compose.https.yaml` overlay and Caddy configuration.
The overlay binds to loopback by default and preserves the private API
and same-origin `/v1` proxy. Caddy stores certificates in a persistent
volume and requests the Let's Encrypt `shortlived` profile for the
configured public IP. The default issuer URL is the ACME staging endpoint.
The tested Caddy image is pinned to a verified index with an Arm64 variant.

Local verification passed. Caddy adapted and validated the public-IP ACME
configuration using a documentation-only address. A separate loopback
test using Caddy's internal CA verified the IP certificate without SNI
and observed TLS 1.3, an HTTP-to-HTTPS redirect, an SPA route, a JSON API
404 and a missing asset 404. The health response was the expected
`degraded/not_configured`. Public certificate issuance and renewal
remain pending.

Next live check: associate a stable IPv4 and approve ports 80 and 443 for
the public proxy. Rehearse against the ACME staging endpoint with
synthetic data. Then verify issuance, browser trust, the IP SAN and
expiry with the production endpoint. Check the certificate before each
demo and rehearse renewal after a stopped period. The public IP
certificate lasts 160 hours. DEP-01 still needs the authorized Atlas
identity, IP allowlist and a same-revision `ok/connected` result.
[Let's Encrypt IP certificates](https://letsencrypt.org/2026/01/15/6day-and-ip-general-availability) ·
[Caddy TLS configuration](https://caddyserver.com/docs/caddyfile/directives/tls)

**Live attempt:** Two start attempts for the existing `t4g.small` in
`eu-north-1a` returned `InsufficientInstanceCapacity`. The first attempt's
unassociated Elastic IP was released. The second attempted startup before
allocating an address. Final AWS checks confirmed the instance was stopped,
the smoke security group had zero inbound rules, and no HTTPS Elastic IP
remained allocated. Certificate issuance was not reached. EC2 lists
`t4g.small` in `eu-north-1b` and `eu-north-1c` as well, but the offering
list does not confirm real-time capacity.
[EC2 capacity troubleshooting](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/troubleshooting-launch.html)

**Week 6 PR and acceptance:** Pending. This record captures the assignment
review and initial evidence. Existing PRs remain the source for their
individual review states.

## 13 November — AWS task reconciliation and rationale

The user authorized explaining prior AWS actions and updating the related
GitHub tasks. Dated progress sections were added to #26, #75, #81 and
#101–#104. Original scope, owners, targets and acceptance checkboxes were
preserved; no Issue was closed. The statuses below describe execution
progress in Issue bodies, not a verified GitHub Project board status.

### Actions, reasons and evidence boundaries

| Action | Reason | Recorded result and limit |
|---|---|---|
| Use one Stockholm `t4g.small` rehearsal host, Standard CPU credits, encrypted 20 GB gp3 and IMDSv2 | Exercise the chosen Arm64 images on a small host within bounded demo operating windows; avoid unplanned CPU-credit exposure and protect disk/instance metadata access | Historical native Arm64 smoke passed. Full PDF/AI peak memory and live Atlas were not measured, so 2 GiB sizing remains provisional. |
| Create a dedicated SSM role/profile and zero-ingress security group with TCP 443 egress | Avoid the broad default service role and inbound SSH for the initial credential-free test | Historical role/profile and private smoke path recorded; this does not establish S3 runtime permissions or a new live IAM audit. |
| Create private API/web ECR repositories with immutable tags, encryption, scanning and scoped pull access | Keep images private and identify the exact artifacts executed by the host | Two historical digests are recorded above. The rehearsal images predate the local main integration and are not a reviewed integrated release. |
| Install backend dependencies from the hash-checked lockfile and test both architectures | Prevent the observed PyMuPDF version drift between tests and built images | Historical health/PDF checks: 18 passed per architecture; the combined revision has not been rebuilt on this computer. |
| Prepare same-origin API/web Compose and gate web startup on API readiness | Keep browser/API routing together, keep the API private and prevent the observed startup 502 | Historical SPA/API/missing-asset checks passed. Local 13 November staging-settings build passed; Docker is unavailable here. |
| Test the actual Arm64 host through SSM with synthetic data and no Atlas secret | Verify image execution and routing before introducing database credentials or public access | Successful command `05217095-d2fc-49bd-83c8-8d2dec327bf3`; expected `degraded/not_configured`, three SPA routes, API JSON 404 and asset 404. |
| Prepare Caddy with persistent certificate storage, loopback binding and ACME staging defaults | Rehearse TLS/routing and preserve certificate state before an explicitly public deployment | Historical local TLS checks passed. Two EC2 start attempts failed capacity checks, so public issuance/trust/renewal were not reached. |
| Stop the host after smoke tests and release the temporary HTTPS Elastic IP after the failed attempt | Bound runtime cost and avoid retaining an unused address | Last observed host state was stopped, ingress empty and HTTPS Elastic IP released. EBS/ECR storage remains retained; current state and balance need rechecking. |

These cloud results are observations from 10 November, not fresh AWS checks
on 13 November. The configured project budget is USD 160 through 31 December;
remaining credits and current retained-resource cost are unverified here.

### Updated execution tracking

| Task | Status | Next evidence / dependency |
|---|---|---|
| [W4-06 #26](https://github.com/bufubro-1/HireTrack/issues/26) | Work in progress; historical scope retained | Current AWS delivery continues in #75; Atlas `ok/connected`, public TLS and Project evidence remain pending. |
| [DEL-08 #75](https://github.com/bufubro-1/HireTrack/issues/75) | Work in progress | Coordinate the focused children and same-revision cloud acceptance. |
| [DEL-08-02 #101](https://github.com/bufubro-1/HireTrack/issues/101) | Work in progress; live completion blocked | Resolve Stockholm/Frankfurt records with Efe; establish AWS session; recheck credits, capacity and resources; complete public TLS and scoped Atlas validation. |
| [DEL-02-01 #81](https://github.com/bufubro-1/HireTrack/issues/81) | To-do for live configuration/acceptance | Reviewed SDK, private versioned S3, IAM/CORS, expiry/replay handoff to Efe's #85, and real signed-PUT/checksum/VersionId evidence. |
| [DEL-08-03 #102](https://github.com/bufubro-1/HireTrack/issues/102) | Work in progress | Current-source images, separate worker, AWS OIDC/ECR workflow, SecureString/SES/log setup and reviewed live revision. |
| [DEL-09-01 #103](https://github.com/bufubro-1/HireTrack/issues/103) | To-do for required acceptance | Integrated cloud revision; actual security, SonarQube/tool-acceptance and k6/AI timing evidence with Umut. |
| [DEL-08-04 #104](https://github.com/bufubro-1/HireTrack/issues/104) | To-do | Reviewed release and known-good digests; actual worker recovery, persistence, duplicate-effect and rollback rehearsal. |

The Stockholm resources and user-confirmed Region conflict with the
Frankfurt wording in current delivery tasks. This update records the gap
for Efe and Emirhan; it does not change the shared architecture decision,
migrate resources or authorize replacement capacity.

The [local continuation record](LOCAL_CONTINUATION_2026-11-13.md) documents
merge `6cefce1`, 312 backend tests passed/2 skipped, 67 frontend tests passed,
lint/build checks and 14 automated BDD scenarios passed/31 skipped. Those
checks were executed earlier in this chat; they were not rerun for these
Issue/documentation edits. The merge and continuation documents remain
local and unpushed. No AWS session, new provisioning or deployment was
performed in this task. Independent review and live acceptance remain open.

## End-of-day continuity checkpoint — 13 November 2026

The user requested a cross-computer continuity inventory and proposed using
`emirhan_feat` for personal daily handoff. The branch still contains unique
staging implementation and historical reports; it was not reset or cleaned.
The live comparison at main `a6dc0c6365a09fb2736b0ecafc69196f4d704331`
found remote `emirhan_feat` `e538f21` 5 commits ahead and 74 behind.
Local HEAD `6cefce1` is 27 commits ahead of that remote, including earlier
main ancestry. No open PR from `emirhan_feat` was returned at this checkpoint.

[The session handoff](SESSION_HANDOFF_2026-11-13.md) records the preservation
inventory, publication prerequisites, exact continuation prompt and separate
AWS worktree transfer gap. [The new-computer entry point](CONTINUE_ON_NEW_COMPUTER.md)
now directs the next session to it. Older status/results above remain historical;
Stockholm is confirmed by merged #116, and #54/#82 are now merged.

The operator reported all SES demo identities verified and a CLI test received
in spam. The [authorized #102 checkpoint](https://github.com/bufubro-1/HireTrack/issues/102#issuecomment-6856504808)
distinguishes this from application/runtime acceptance. SDK/IAM/HMAC/proxy,
Atlas/index/bootstrap and integrated mailbox-code testing remain open. Future
SES production-access text must identify the university course project and be
shown to Emirhan before submission.

Documentation UTF-8, Markdown fences, relative links, preservation of the prior
continuation guide and a limited signed-link/credential-marker scan passed;
`git diff --check` passed. No application test, cloud change or release ran.
Emirhan explicitly authorized the scoped documentation commit and normal push
of the existing personal-branch history; exact remote checkpoint verification
must follow successful publication. No destructive branch cleanup is authorized.
The separate AWS preparation worktree is inaccessible, so full transfer remains
PARTIAL even after publishing this personal documentation checkpoint.
