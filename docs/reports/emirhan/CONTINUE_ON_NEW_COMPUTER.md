# Continue Emirhan's work on a new computer

## Latest handoff — 18 November 2026

Read [the 18 November session handoff](SESSION_HANDOFF_2026-11-18.md) first.
It supersedes the operational status in the 13 November handoff and the sections below;
those remain historical records.

## Latest handoff — end of 13 November 2026

Read [the current session handoff](SESSION_HANDOFF_2026-11-13.md) first.
It supersedes the operational status and next-action statements below;
the earlier inventory and test results remain historical evidence.

The exact continuity branch is **`emirhan_feat`**, not `emirhat_feat`.
It still holds unique staging implementation and historical reports, so it
has **not** been reset, pruned or converted into a documentation-only branch.
The proposed future use is personal cross-computer continuity, with scoped
implementation on authorized task branches. This is not a change to team
GitHub Flow or permission to merge this personal branch into `main`.

**Publication authorized by Emirhan.** This checkpoint becomes available on
the other computer when its containing commit and existing local history
are pushed and the resulting remote SHA is verified. Use the published commit
containing this section as the handoff reference. Uncommitted AWS preparation in the
separate worktree is an additional transfer blocker; it is not included by
pushing `emirhan_feat`.

**Prepared:** 13 November 2026<br/>
**Branch:** `emirhan_feat`<br/>
**Implementation baseline:** `dce5c79` — Stockholm staging and smoke evidence<br/>
**Tracking:** W4-06 / [issue #26](https://github.com/bufubro-1/HireTrack/issues/26), AWS-01 and Emirhan's AWS-02 security/deployment contribution

## Start here

**13 November local continuation:** `main` was merged locally into
`emirhan_feat` as `6cefce1`. See the
[local continuation verification](LOCAL_CONTINUATION_2026-11-13.md) for fresh
checks, the Windows-only dependency adjustment and outstanding cloud gates.
The inventory and earlier image results below remain historical observations.

```bash
git clone --branch emirhan_feat https://github.com/bufubro-1/HireTrack.git
cd HireTrack
git status --short --branch
git log -3 --oneline
git fetch origin
git log --oneline HEAD..origin/main
```

Use the existing GitHub login or `gh auth login` for the private repository.
Read [AGENTS.md](../../../AGENTS.md), the
[personnel plan](../../PERSONEL_PLAN.md), the
[project plan](../../PROJECT_PLAN.md) and
[Week 6 evidence](WEEK_06_REPORT.md).

On 13 November, fetched `origin/main` was `b6db386`. Before this handoff
commit, `emirhan_feat` had four unique commits and was 26 commits behind
that main. Main now contains PRs #55, #57, #58, #66 and #67, including the
application intake and AI pipeline. Reconcile those changes with this
branch before the next application deployment, then run the checks for
the combined revision. The historical ECR images below predate these merges.

## User instructions

- Work through Emirhan's assignments from Weeks 1–6, prioritizing the AWS
  staging path. Other owners remain responsible for their application code.
- The assigned AWS project Region is Stockholm, `eu-north-1`, confirmed
  by Emirhan. Older design documents may still say Frankfurt.
- Total project budget is USD 160 through 31 December 2026. Recheck current
  plan and credit availability before provisioning. The 10 November API
  result was Free / Active with USD 160 remaining.
- Use one small host for rehearsals and demos, stop it after each session,
  and account for retained EBS and ECR storage. Use Standard CPU credits.
- Act on another person's PR only when Emirhan is an assigned reviewer
  and the user authorizes the relevant action. Verify the reviewer list
  on GitHub first. Keep independent human review as a merge gate.
- PR #59 was merged prematurely and reverted by the team in PR #61.
  This branch incorporates that revert.
- Project artifacts and technical handoff notes are written in English.
  Conversation with Emirhan is in Turkish.

## Tools and authentication

Install Git, Docker with Buildx and Compose v2-compatible support, AWS CLI
v2.32 or newer, `jq`, `curl` and OpenSSL. Local non-container development
uses Python 3.12, Node 22 and pnpm 11.28.5 as specified in this branch's CI.
AWS CLI 2.37.9 was used on the previous machine.

Create a new local sign-in session on this computer:

```bash
aws configure set region eu-north-1 --profile hiretrack
aws login --profile hiretrack
aws sts get-caller-identity --profile hiretrack
aws freetier get-account-plan-state --profile hiretrack
```

Select the HireTrack project. The previously verified AWS account identifier
is `433617670557`. These commands establish this computer's own session.
Keep credentials, AWS login caches, Docker registry tokens, Atlas URIs and
private keys outside Git.

GitHub Project #2 queries previously failed because the CLI authorization
lacked `read:project`. Repository access alone did not verify Project status.
The previous machine had no Atlas CLI, configured Atlas management
credentials or Session Manager CLI plugin. SSM Run Command worked through
the AWS CLI without the plugin.

## AWS inventory from the last verified session

These are **10 November observations**, not a live check on 13 November.
Requery before starting or modifying resources.

| Resource | Identifier / last observation |
|---|---|
| Region | `eu-north-1` |
| EC2 | `i-06091e0a80a18b51b`, `t4g.small`, Arm64, `eu-north-1a`, last verified **stopped** |
| Resource name | `hiretrack-smoke-lsoviwpo` |
| VPC | `vpc-0b9e6f3e9cd48f8f1` |
| Security group | `sg-0500393ca8eed8b2c`, zero inbound rules, TCP 443 outbound |
| IAM role and instance profile | `hiretrack-smoke-lsoviwpo` |
| Role permissions | `AmazonSSMManagedEC2InstanceDefaultPolicy` plus `HireTrackSmokePullOnly`, scoped to the two ECR repositories below |
| Root disk | Encrypted 20 GB gp3 retained with the stopped instance |
| Elastic IP | None retained after the failed HTTPS attempt |
| OS image used | Amazon Linux 2023 Arm64, `ami-0073641137e019ef3` |
| Registry | `433617670557.dkr.ecr.eu-north-1.amazonaws.com` |
| Private repositories | `hiretrack-smoke-lsoviwpo/api` and `hiretrack-smoke-lsoviwpo/web` |
| ECR configuration | Immutable tags, AES-256 encryption, basic scan on push |

The generic pre-existing role `AWSEC2RoleforDefaultAWSServiceAccess` has
broad service permissions. The smoke uses the dedicated role above.
Public access requires a separately reviewed port/IP change.

Check the current safe stopping point:

```bash
aws ec2 describe-instances --profile hiretrack --region eu-north-1 +  --instance-ids i-06091e0a80a18b51b +  --query 'Reservations[0].Instances[0].{State:State.Name,Type:InstanceType,Zone:Placement.AvailabilityZone,IPv4:PublicIpAddress}'
aws ec2 describe-security-groups --profile hiretrack --region eu-north-1 +  --group-ids sg-0500393ca8eed8b2c +  --query 'SecurityGroups[0].{Ingress:IpPermissions,Egress:IpPermissionsEgress}'
aws ec2 describe-addresses --profile hiretrack --region eu-north-1 +  --filters Name=tag:Name,Values=hiretrack-smoke-lsoviwpo-https +  --query 'Addresses[].{Allocation:AllocationId,Association:AssociationId,IP:PublicIp}'
```

## Existing cloud artifacts and tests

ECR tag `rehearsal-bd065ed9b6d3-local` represents the tested local smoke
snapshot. It includes work later committed in `dce5c79`; its tag does not
identify a clean reviewed release.

| Image | Digest |
|---|---|
| API | `sha256:1ffca9084c972dc754dc1ef118b27ff83077c9c5ce6c7b0ee6b8ea1c592ce711` |
| Web | `sha256:02a992d2406a6f45ce8bc093c56a1ec28232188ffe82de95ed7392818318d24f` |

Native Arm64 smoke passed in SSM Run Command
`05217095-d2fc-49bd-83c8-8d2dec327bf3`. It verified a
`degraded/not_configured` health response, three SPA routes, JSON API 404,
and missing-asset 404. Atlas was unconfigured. The sampled container memory
was approximately 62 MiB for API and 5 MiB for web; peak PDF workload and
live Atlas memory remain unmeasured. The instance was stopped afterward.
Retain the weekly report as the evidence source if SSM history expires.

The previous session used Docker directly through SSM. The host contains
containers `hiretrack-smoke-api` and `hiretrack-smoke-web`, and network
`hiretrack-smoke`. The repository and Compose files were not installed
on the host. Temporary provisioning scripts lived under the old
computer's `/tmp`; use this inventory and committed configuration for
continuation rather than depending on those paths.

## Local reproduction

```bash
docker compose --env-file /dev/null -f compose.staging.yaml config --quiet
docker compose --env-file /dev/null -f compose.staging.yaml up --build --detach --wait
curl --fail --silent --show-error http://127.0.0.1:8080/v1/health
docker compose --env-file /dev/null -f compose.staging.yaml down
```

With no exported database settings, expect `degraded/not_configured`.
Set `STAGING_PORT` if port 8080 is occupied. Build environment variables
are `VITE_API_BASE_URL=/v1` and `VITE_USE_MOCKS=false`. Compose can use
prebuilt digest references via `STAGING_API_IMAGE` and
`STAGING_WEB_IMAGE`, with `up --no-build --detach --wait` after pulling.

The backend Dockerfile uses `requirements.lock` with `--require-hashes`.
Health and synthetic PDF tests passed on both x86-64 and emulated Arm64
with Python 3.12 and PyMuPDF 2.0, 18 tests on each architecture. Frontend
had 56 passing tests at the earlier baseline. These are historical results
for this branch's snapshot, not fresh results for the newer main.

## Continue in this order

1. Compare the new main with this branch and reconcile the deployment
   changes with the merged intake and AI work. Read the updated ownership,
   requirements and PR governance before changing implementation.
2. Recheck AWS plan, budget and resource states. Retry the existing
   stopped host once as appropriate. Its last two restart attempts failed
   with `InsufficientInstanceCapacity`. A host in `eu-north-1b` or
   `eu-north-1c` was discussed but has **not** been created. Decide how
   to handle the retained host and disk before adding another one.
3. Complete AWS-01 public HTTPS. The optional
   [HTTPS overlay](../../../compose.https.yaml) and
   [Caddyfile](../../../deploy/staging/Caddyfile) passed local verification.
   Rehearse with synthetic data against ACME staging, then verify browser
   trust, IP SAN, expiry and renewal using production ACME. Allocate an
   address only when the host can start. The overlay defaults to loopback
   and the ACME staging endpoint. Public access requires explicit
   `STAGING_TLS_BIND_IP` and temporary 80/443 ingress. Staging certificates
   require the staging CA trust chain.
4. Close DEP-01 with Efe. His 21 October record reports credential
   rotation/revocation and access review; a sanitized evidence reference
   remains pending. Use the new authorized scoped identity and host IP
   allowlist. Put the Atlas URI in approved secret delivery, then record
   both `status=ok` and `database.status=connected` on the deployed source
   revision. HTTP 200 alone is insufficient.
5. Continue Emirhan's AWS-02 storage/IAM/secret/log security checks against
   the now-merged contracts and code. Coordinate S3 version-bound upload,
   expired worker lease and replay/cleanup evidence with Efe, Kaan,
   Barkın and Umut. Revalidate current PR states before review actions.

Schedule an automatic stop for every cloud rehearsal and confirm the
stopped state afterward. Previous smoke sessions scheduled shutdowns for
those sessions; a future restart needs a new bounded stop plan. Retained
disk and ECR images continue to consume budget. A retained Elastic IP also
costs money while EC2 is stopped. AWS settings and resources must be
reverified before each deployment.

The local extra AWS rules appended to `AGENTS.md` on the old computer and
`docs/reports/PHASE_0_BASELINE_2026-10-30.md` remain uncommitted there.
The transfer includes the necessary Stockholm and budget context here.
The Phase 0 artifact is a separate historical local note.
