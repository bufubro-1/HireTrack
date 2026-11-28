# HireTrack synthetic AWS staging

**Historical pilot - current scope, 13 November 2026:** This directory preserves
PR #54's Lambda/HTTP API and CloudFront preparation. Current application
delivery is the same-origin EC2 frontend/API and separate worker under
[#75](https://github.com/bufubro-1/HireTrack/issues/75),
[#101](https://github.com/bufubro-1/HireTrack/issues/101) and
[#102](https://github.com/bufubro-1/HireTrack/issues/102). Do not execute the
historical deployment steps as that release path. Read the
[review follow-up](#review-follow-up) for current ownership and proposals.
Any reuse of the pilot requires separate scope, test-gate and deployment
approval. The seven-day pilot log rules are not the current 14-day log policy.

The following build/deploy/rollback procedure is retained as the 6 November
pilot record, not a claim of current AWS access, credit balance or deployment:

Use the `hiretrack` AWS CLI profile in `eu-north-1`. Check the project
name and an active Free plan with positive remaining credits before provisioning.
The [decision record](../../docs/architecture/AWS_TRANSITION.md) defines
the acceptance boundary. Use a reviewed Git SHA for both application builds.

## Build and validate

- Use Python 3.12 and `backend/requirements.lock` for backend validation. Run
  the backend and frontend jobs specified in `.github/workflows/ci.yml`. Record
  any additional suite results separately and stop on any unmet release gate.
- Run `cfn-lint` in `eu-north-1` on `ecr.yml` and `staging.yml`. Run
  `cfn-guard validate --rules infra/aws/staging.guard --data <template>` for each.
- From the repository root, build the API image:

  ```bash
  git_sha=$(git rev-parse HEAD)
  docker buildx build --platform linux/amd64 --target lambda --provenance=false \
    --sbom=false --load --label "org.opencontainers.image.revision=$git_sha" \
    --tag "hiretrack-aws-api:$git_sha" backend
  ```

- Build the frontend with the frozen pnpm lockfile and `VITE_USE_MOCKS=true`.
  Build from a clean application source tree, with no local Vite environment
  overrides. The build output is `frontend/dist`.

## Deploy in order

1. Create and inspect a CloudFormation change set for `hiretrack-staging-ecr`
   using `ecr.yml`. Execute only the reviewed change set and wait for completion.
2. Authenticate to private ECR using `aws ecr get-login-password` piped to
   `docker login --password-stdin` with a temporary Docker credential config.
   Tag the image with the full Git SHA, push it to the stack's `RepositoryUri`,
   and resolve that tag to its ECR digest. An existing immutable tag can only be
   reused after verifying it represents the intended artifact.
3. Create and inspect a change set for `hiretrack-synthetic-staging` using
   `staging.yml`, `CAPABILITY_IAM`, the full digest-based `ImageUri`, and
   `SourceSha`. Record the old image URI, source SHA and S3 entry file version
   IDs on updates before executing. Wait for successful stack completion.
4. Confirm the deployed Lambda resolves to the expected digest. Confirm an
   unsigned health request is rejected with 403, an authorized SigV4 request
   returns 200 and `degraded/not_configured`, and no other route is integrated.
   Keep temporary AWS credentials out of terminal output and command arguments.
5. Upload hashed assets with `public,max-age=31536000,immutable`. Upload other
   static assets with `no-cache`. Upload `index.html` and then `release.json`
   with `no-cache`; the latter has only the JSON field `sha`. Invalidate
   CloudFront and wait for completion. Verify the home page, a deep link,
   missing asset behavior, direct S3 denial and matching release SHA.

## Roll back

For an update, apply a new change set with the recorded previous `ImageUri`
and `SourceSha`. Download the recorded S3 entry versions to a private temporary
directory and upload them as new current versions with their content types and
`no-cache` headers. Preserve hashed assets from previous releases. Invalidate
CloudFront and verify the previous release and API health. On a failed first
deployment, record the failure without sharing the demo URL. Changes to GCP
and destructive cleanup are separate operations.

## Review follow-up

**Date:** 13 November 2026, Europe/Istanbul. **Tracking:** W4-06 / #26,
AWS-SHARED-02/04/05/08; NFR-04/05/06/09 and FR-04/05/16/18.
**Source:** Efe's [9 November change request](https://github.com/bufubro-1/HireTrack/pull/54#pullrequestreview-5831287593).
**Status:** Documentation prepared; independent human review and operational
acceptance remain open. No task, review thread or acceptance checkbox is closed.

### Current design and integration boundary

The later AWS-MVP-01 / SDD-D01 design referenced by
[#75](https://github.com/bufubro-1/HireTrack/issues/75) and
[#102](https://github.com/bufubro-1/HireTrack/issues/102) supersedes the pilot's
Lambda hosting, CloudFront frontend, Secrets Manager suggestion and seven-day
log setting for current delivery. Preserve those original files as historical
input. Do not translate them into a second active release path or add Atlas
permissions to the pilot Lambda role.

The confirmed [AWS-REGION-01 PM decision](https://github.com/bufubro-1/HireTrack/pull/116#pullrequestreview-5890352534)
selects Stockholm only; it does not authorize resources, deployment or a plan
upgrade. Canonical region wording was merged through [#116](https://github.com/bufubro-1/HireTrack/pull/116).
This follow-up does not edit `docs/decisions.md`, the #62 design candidate,
the local EC2 Dockerfile/Compose work, shared plans or other members' reports.

### Secret delivery proposal

The reviewer requested concrete Atlas secret/version delivery. The current
design selects Parameter Store `SecureString`, rather than implementing the
pilot's earlier Secrets Manager suggestion. The following mechanism is
**Proposed**, for Efe's application-composition and Emirhan's security review
under #101/#102; no existing SDK integration or IAM isolation is asserted.

1. A separately authorized operator stores the scoped Atlas connection secret
   as a `SecureString` parameter. Record only its reference and numeric version
   with the release; never place its value in Git, image layers, build arguments,
   command-line arguments, reports, stack outputs or logs.
2. Efe's proposed API/worker startup composition retrieves that exact parameter
   version through the AWS SDK using `GetParameter(Name="<parameter>:<version>",
   WithDecryption=True)` and temporary runtime credentials. An example reference
   is a placeholder, not a provisioned parameter. Use the value only in the
   process's in-memory database configuration/client. Do not fall back to an
   unversioned latest value or silently start connected work after a failed read.
   SDK choice, bounded client timeouts and the sanitized startup failure path
   require #102 review before implementation.
3. Grant the reviewed runtime identity `ssm:GetParameter` only for the required
   parameter ARNs, plus the necessary decryption access to the selected KMS key.
   Do not grant runtime parameter writes, broad path/history reads, deploy
   privileges or database index creation. Efe owns the separate scoped Atlas
   database user; privileged bootstrap/index setup stays outside API/worker
   database permissions. The web container receives no database secret.
4. EC2 instance-profile access is not automatically isolated per container.
   Review metadata reachability and the combined API/worker permission boundary
   before accepting secret isolation. An untrusted workload must not gain the
   same credential path; actual negative-access proof is still **UNVERIFIED**.
5. For rotation, prepare a new authorized credential/parameter version, validate
   it, and review the updated non-secret release reference. In an approved
   maintenance window, restart all consumers, close old database pools and
   verify connected health before retiring the old credential. Reading a new
   parameter does not refresh an existing client. Preserve the compatible
   previous reference for a reviewed rollback while it remains valid; a revoked
   credential cannot be restored by replaying an old release.
6. Umut verifies the selected version, normal Atlas TLS/connected health,
   denied unrelated-parameter/decryption access, invalid/missing-version
   failure, absent secrets in web output/logs, and rotation/restart behavior.
   Evidence contains environment, source SHA, version/reference and safe result
   codes only. No secret-bearing CLI output is required as evidence.

AWS documents [version-qualified GetParameter and decryption](https://docs.aws.amazon.com/systems-manager/latest/APIReference/API_GetParameter.html),
[parameter version behavior](https://docs.aws.amazon.com/systems-manager/latest/userguide/sysman-paramstore-versions.html),
[SecureString KMS access](https://docs.aws.amazon.com/systems-manager/latest/userguide/secure-string-parameter-kms-encryption.html)
and [instance-profile credentials](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/instance-metadata-security-credentials.html).
These references establish API behavior, not an implemented delivery path.

### Dated ownership and evidence

The targets below are the existing delivery targets, not newly agreed dates
or completed work. On a missed target, Emirhan supplies the blocker and impact
to Efe that day; Efe owns any revised shared schedule. Rows remain **OPEN** until
the responsible reviewers record acceptance. Shared discussion sources remain
[#55](https://github.com/bufubro-1/HireTrack/pull/55) and the
[#58 upload/worker review](https://github.com/bufubro-1/HireTrack/pull/58).

| Decision / current tracking | Accountable owner; required reviewers | Existing target / gate | Required evidence and current gap |
|---|---|---|---|
| AWS-SHARED-02 / DEP-01; [#101](https://github.com/bufubro-1/HireTrack/issues/101), [#102](https://github.com/bufubro-1/HireTrack/issues/102) | Emirhan: network/IAM/configuration; Efe: scoped DB identity and startup composition; Umut: independent negative/rotation tests | 13 Nov feasibility; 15 Nov core staging; 18 Nov full runtime | Stable egress allowlist without `0.0.0.0/0`, TLS, version-qualified delivery, scoped setup/runtime access, `ok/connected` and rotation/denial evidence. Proposed mechanism above; live proof **UNVERIFIED**. |
| AWS-SHARED-04; [#81](https://github.com/bufubro-1/HireTrack/issues/81), [#69](https://github.com/bufubro-1/HireTrack/issues/69) | Emirhan: private/versioned S3, IAM/CORS/client settings; Efe: API contract/rejection; Barkin: browser headers; Kaan: exact-version reads; Umut: acceptance | 13 Nov configuration handoff; 15 Nov synthetic live upload | Reviewed 1800/600/900-second grant settings, three committed intent issuances per #82, actual PUT expiry, create-only/replay protection, exact VersionId and negative tests. Earlier 15/5/10-minute comment is superseded by the accepted 30/10/15-minute design. Real S3 acceptance **UNVERIFIED**. |
| AWS-SHARED-05; [#75](https://github.com/bufubro-1/HireTrack/issues/75), [#81](https://github.com/bufubro-1/HireTrack/issues/81), [#102](https://github.com/bufubro-1/HireTrack/issues/102) | Efe: data/deletion policy; Emirhan: storage/log controls; Kaan: AI data; Umut: sanitization/deletion tests | Before 15 Nov live upload; 18 Nov integrated runtime | Current operational logs: 14 days. Synthetic application retention follows the SDD-D01 design candidate; final-demo date and safe version/replay-aware deletion must be recorded before scheduling cleanup. No lifecycle change or deletion runs here; proof **UNVERIFIED**. |
| AWS-SHARED-08; [#101](https://github.com/bufubro-1/HireTrack/issues/101), parent [#75](https://github.com/bufubro-1/HireTrack/issues/75) | Emirhan: cost/capacity checks and blocker report; Efe: budget/schedule decisions; Umut: assess test impact | 13 Nov feasibility; recheck before every authorized rehearsal/release | Actual spend/credit eligibility, retained-resource estimate and reviewed warning/stop process below. Remaining credit is not cumulative spend or free-service evidence. No fresh AWS cost check in this follow-up. |
| OIDC / release / rollback; [#102](https://github.com/bufubro-1/HireTrack/issues/102), [#104](https://github.com/bufubro-1/HireTrack/issues/104) | Emirhan: deploy/runtime separation and rollback; Efe: release approval; Umut: verification | 15 Nov core staging; 18 Nov full runtime; 26 Nov rehearsal before 27 Nov freeze | Separate scoped OIDC deploy identity; intended repo/environment trust and environment branch restrictions; wrong-subject denial; one recorded source revision and rollback proof. No workflow/security control changed; proof **UNVERIFIED**. |

The original 13 November AWS-02 checkpoint does not silently move to the later
15/18 November delivery gates. Efe must record its actual shortfall/impact in
current coordination. W4-06/#26, DEP-01 and AWS-01/02 remain open. A green
selected CI run or the merge of discussion PRs #55/#58 is not a test exception,
live acceptance or permission to deploy the historical pilot. Any pilot-only
exception would still need Efe/Umut's explicit decision.

### Cost monitoring and escalation proposal

**Proposed operating procedure - Efe/Emirhan review pending.** Preserve the
recorded USD 160 project budget through 31 December 2026, at most one active
host and rehearsal windows of at most two hours, as described in
[#116](https://github.com/bufubro-1/HireTrack/pull/116). This document does not
approve a paid plan, a larger budget or a new numerical spending threshold.

- **Owner and cadence:** Emirhan checks plan/credit eligibility, actual accrued
  project cost and estimated remaining exposure before each authorized start
  and after stopping, every 30 minutes during a rehearsal, and daily while
  chargeable disks, images, logs or addresses remain. Cost data can lag; use
  elapsed runtime and retained-resource estimates as well as the billing view.
- **Record and warning:** Keep sanitized timestamps, environment/revision,
  cost/credit snapshot, estimate and next stop time under #101 and the current
  weekly evidence. If the estimate threatens the budget, eligibility/balance
  cannot be verified, or unexpected resources/charges appear, record a warning
  and escalate to Efe through the team's agreed channel before another start.
  No notification or monitoring automation is installed by this proposal.
- **Stop condition:** Do not start a new rehearsal without a verified budget
  envelope. End an authorized rehearsal at its recorded stop time, no later
  than two hours, or earlier if eligibility is lost or the conservative total
  would exceed USD 160. Preserve application/job state through the reviewed
  shutdown procedure. Stopping does not delete retained storage or cancel all
  charges; cleanup, paid upgrades and budget changes need separate approval.
- **Open decision:** Efe and Emirhan must confirm cost attribution, a numerical
  warning reserve and warning channel by the #101 feasibility gate (13 Nov).
  Until recorded, label them **Proposed / decision pending** and block starts
  whose cost cannot be bounded; do not invent an accepted alert threshold.

### Validation and review boundary

This follow-up changes documentation only. Historical 6 November container,
frontend, cfn-lint/cfn-guard/CloudFormation and CI results above are not rerun
results. Fresh local documentation checks belong with the review handoff; no
AWS, Atlas, SDK, browser, application test or deployment acceptance is claimed.
Do not log candidate content, connection strings, tokens or signed URLs.
AI assessments remain advisory and never initiate Offer or Rejected.

Before any authorized publication, recheck #54's head, current main and the
overlapping #62/#112/#115/#116 records. Preserve each decision and the local
EC2 lockfile-based Dockerfile when resolving an eventual integration. This
follow-up does not merge/fetch/rebase shared history or silently resolve those
other PRs. Efe's re-review, required PM review evidence, applicable fresh CI
and separate merge authorization are still required. Review evidence belongs
on #54, linked to #26/#75 and Emirhan's current weekly record when publication
is authorized; these links do not close those tasks.

**Fresh local documentation checks - 13 November 2026:**

| Command | Actual result / scope |
|---|---|
| `git diff --check` | PASS; no whitespace errors in the working-tree diff. |
| `python -` (inline standard-library documentation checker) | PASS: both edited files decode as UTF-8; fenced blocks are balanced; relative Markdown targets exist; the three review-response sections are present; the original pilot procedure is preserved. |
| `python -` (inline preservation checks using `git show HEAD:<path>`) | PASS: Dockerfile, pilot templates/guard, decision queue, API contract and CI file match the PR head. |

The Windows checkout already reports `.github/PULL_REQUEST_TEMPLATE.md`
modified because the tracked case-colliding template paths share one filesystem
entry. It was present before these edits, was not edited for this task, and
must be excluded from any authorized commit. Only this README and
`docs/architecture/AWS_TRANSITION.md` belong to the follow-up.

## Resume storage (#81, DEL-02-01)

**Staging status, 18 November 2026:** The Stockholm storage stack was created
from `dce93c8`. The pre-execution AWS authorization remains **UNVERIFIED**.
The [staging record](https://github.com/bufubro-1/HireTrack/pull/171) documents
the temporary `https://pending.invalid` CORS origin. The
[PM retention decision](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6979708719)
keeps application access and QA on hold. Live browser and exact-version
acceptance remain pending.

**23–27 November 2026 update:** The bucket CORS origin was updated to the staging HTTPS origin (`https://13.51.244.223`), and live synthetic S3 uploads and exact-version verification ran during the Week 8 staging QA windows; see [`docs/reports/emirhan/WEEK_08_REPORT.md`](../../docs/reports/emirhan/WEEK_08_REPORT.md).

[`resume-storage.yml`](resume-storage.yml) implements the
[PM decision of 15 November](https://github.com/bufubro-1/HireTrack/issues/81#issuecomment-6893314395):

- Bucket in `eu-north-1` only (template rule): private, all four Block Public
  Access settings, `BucketOwnerEnforced`, versioning enabled, SSE-S3, and
  `Retain` on delete/replace. No lifecycle rule; nothing expires until
  retention and replay handling are agreed under AWS-SHARED-05.
- Bucket policy: deny non-TLS requests, and deny any `PutObject` whose
  `If-None-Match` is missing or not the literal `*`.
- One shared EC2 instance role for the API and worker (Option A, synthetic
  demo, accepted shared-role risk). This stack does **not** create that role
  or its instance profile: the #75/#101 host stack owns both, so there is only
  one runtime principal. This stack creates only the managed policy
  `RuntimeResumeAccessPolicy`, which allows conditional `s3:PutObject`,
  `s3:GetObject` and `s3:GetObjectVersion` on `resumes/*`. No list, delete,
  ACL or bucket-administration actions. Any later policy (SES, SSM) is
  attached separately and reviewed on its own.
- CORS: one HTTPS origin (`FrontendOrigin`), `PUT` only, headers
  `content-type`, `if-none-match`, `x-amz-checksum-sha256`, no exposed headers.

Outputs map to runtime settings: `ResumeBucketName` -> `S3_RESUME_BUCKET`,
`ResumeBucketRegion` -> `S3_REGION`. The host stack attaches
`RuntimeResumeAccessPolicyArn` to its runtime role through `ManagedPolicyArns`.
The staging record documents the attachment and simulated permissions.

Validation before any authorized deployment:

```bash
cfn-lint --regions eu-north-1 --template infra/aws/resume-storage.yml
cfn-guard validate --rules infra/aws/resume-storage.guard --data infra/aws/resume-storage.yml
```

Checked with cfn-lint 1.60.1 and cfn-guard 3.2.1. The CI workflow does not
run these checks. `FrontendOrigin` has no default, so CORS keeps one
`Ref` in the template and the parameter pattern limits it to one HTTPS
origin; Guard checks both.

Access Analyzer reports `WILDCARD_WITHOUT_LIKE_OPERATOR` on the
`s3:if-none-match` conditions. This is expected: the value is the literal
`*`. Do not change the operator to `StringLike`, because that would accept
any value.

Deploy only through a reviewed change set (`CAPABILITY_IAM`, one
`FrontendOrigin` verified by Emirhan and Barkin) and record the change-set ID,
source SHA and resulting resource names under #81.

## EC2 runtime host (#144, DEL-08-05)

**Staging status, 18 November 2026:** The Stockholm host stack was created
from `4afa1b6`. The [staging record](https://github.com/bufubro-1/HireTrack/pull/171)
and the [PM retention decision](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6979708719)
record the execution and safeguards. The pre-execution authorization and
live release, TLS, Atlas and CloudWatch delivery acceptance remain **UNVERIFIED**.

**24–27 November 2026 update:** Subsequent staging releases (`9813023`–`fd83346`), Let's Encrypt TLS, Atlas runtime connectivity, the `#237` boot unit, the `#104` restart/rollback/restore rehearsal, and the `#100` live worker window executed on this host, and `SenderPolicy` (`v2`) was attached via `notification-sender.yml`; see [`docs/reports/emirhan/WEEK_08_REPORT.md`](../../docs/reports/emirhan/WEEK_08_REPORT.md).

[`runtime-host.yml`](runtime-host.yml) creates the same-host runtime for the
API, web and worker containers in `eu-north-1` only (template rule):

- **One runtime role and instance profile** (#81 Option A, accepted shared-role
  risk). Trust: `ec2.amazonaws.com` only; no inline policy. Exactly three
  managed policies:
  - `AmazonSSMManagedEC2InstanceDefaultPolicy` (SSM agent registration, Run
    Command and Session Manager channels; no `ssm:GetParameter*`);
  - the reviewed #141 `RuntimeResumeAccessPolicyArn`, passed as a parameter
    with no default (create-only `PutObject`, `GetObject`, `GetObjectVersion`
    on `resumes/*`; no list, delete, ACL or bucket administration);
  - `RuntimeHostPolicy`: `ecr:GetAuthorizationToken`, image pull from the two
    named repositories, `ssm:GetParameter(s)` on `/hiretrack/runtime/*` only,
    and log writes to this stack's log group.
  No SES permission: notification sending (#90, DEL-06) is on hold and needs
  its own reviewed policy. SecureString parameters use the AWS managed
  `aws/ssm` key, whose key policy permits decryption through SSM, so no
  `kms:Decrypt` statement is added.
- **Instance:** one Arm64 `t4g.small` (or `t4g.medium`) from a pinned Amazon
  Linux 2023 AMI, standard CPU credits, IMDSv2 required (hop limit 2 for
  containers), encrypted 20 GB gp3, no key pair. User data installs and
  starts Docker only; the release, compose files and startup ordering belong
  to #102.
- **Network:** a stable Elastic IP for the certificate, the #141
  `FrontendOrigin` (`https://<Elastic IP>`) and the Atlas allowlist. Ingress
  TCP 443 and 80 (ACME and redirect); no SSH. Egress TCP 443 (ECR, SSM, S3,
  CloudWatch Logs, ACME, packages) and 27017 (Atlas TLS). Amazon Time Sync and
  the VPC resolver are link-local and not filtered by security groups.
- **Logs:** one log group with 14-day retention.
- **Not created here:** buckets, ECR repositories (the existing two are reused
  by name), IAM users or groups, Secrets Manager secrets or SSM parameters.

Validation before any authorized deployment:

```bash
cfn-lint --regions eu-north-1 --template infra/aws/runtime-host.yml
cfn-guard validate --rules infra/aws/runtime-host.guard --data infra/aws/runtime-host.yml
```

Original configuration at `6fc8076` was checked with cfn-lint 1.60.1 and
cfn-guard 3.2.1; rerun both checks when the template changes. The CI workflow
does not run these checks. The stack requires `CAPABILITY_IAM`. Deploy only
through a reviewed change set and record the change-set ID, source SHA, resolved AMI,
subnet/Availability Zone and resulting resource names under #144.

Run the offline logging resource-scope regression from the repository root,
using a Python environment with the existing backend test dependencies
(PyYAML is already declared and locked):

```bash
python -B -m unittest discover -s infra/aws/tests -p 'test_runtime_host_policy.py' -v
```

The check renders the actual policy resource with synthetic CloudFormation
values: API/worker streams in the host's group must match, while streams in
another group, account or Region must not. The stream ARN uses the log-group
name (`Ref`); CloudFormation's log-group `Arn` already ends in `:*` and must
not have another `:log-stream:*` appended. This offline regression does not
replace template lint/Guard or independently authorized live IAM/logging
verification. The CI `infra-static` job runs it (DEPLOY-GAP-01).

Existing hand-made smoke resources (two stopped `t4g.small` instances, their
role/profile and security group, an unused SSH security group and two
scheduler stop roles) are not managed by this stack and are not replaced or
deleted by it. Their cleanup is a separate proposal requiring its own
approval.

## Notification sender permission (#90, DEL-06-02)

**Status, 18 November 2026:** configuration for review only. Not deployed. Create the stack only
after this PR is approved and the AWS change is separately authorized by Efe and Emirhan. Live SES
acceptance is **UNVERIFIED**.

**25 November 2026 update:** `hiretrack-staging-notification-sender` reached `CREATE_COMPLETE` (24 Nov) and `UPDATE_COMPLETE` (`v2`, `#247`, 25 Nov). The PM-led `#127` candidate-code SES send passed; `#90` status-notification dispatch remains blocked on Atlas `notification_events` runtime privileges (see [`docs/reports/emirhan/WEEK_08_REPORT.md`](../../docs/reports/emirhan/WEEK_08_REPORT.md)).

[`notification-sender.yml`](notification-sender.yml) supplies the scoped `ses:SendEmail` item of the
#90 permissions package (handoff item 3 in
[`SES_NOTIFICATION_DELIVERY.md`](../../docs/architecture/SES_NOTIFICATION_DELIVERY.md)). It creates
**one** customer managed policy and attaches it to the existing #156 `RuntimeRole` by name:

- **Action:** `ses:SendEmail` only. No `ses:SendRawEmail`, templated or bulk send, identity,
  configuration-set, suppression-list or account actions.
- **Resource:** exactly two verified email-address identities: the sender
  `arn:${AWS::Partition}:ses:eu-north-1:${AWS::AccountId}:identity/${SenderEmail}` and the one
  approved sandbox recipient `...:identity/${SandboxRecipientEmail}`. No wildcard. In the SES
  sandbox, `ses:SendEmail` is also authorized against the recipient identity; with only the sender
  ARN, the 24 November live test returned `AccessDenied` on the recipient identity (#127).
- **Conditions:** `ses:FromAddress` must equal `SenderEmail`, `ses:ApiVersion` must equal `1`, and
  every To, CC and BCC address (`ses:Recipients`, `ForAllValues:StringEquals`) must equal
  `SandboxRecipientEmail`. `Null: ses:Recipients = false` requires the key to be present, because
  `ForAllValues` alone also matches an empty set. A request with the approved and any other
  recipient is denied.
  The backend uses only the SES v1 client (`backend/app/ses_client.py`,
  `SesCandidateCodeSender.send_code` calls `send_email(Source=...)`).
- **Parameters:** `RuntimeRoleName` (the #156 role name), `SenderEmail` (the value of
  `SES_SENDER_EMAIL`) and `SandboxRecipientEmail` (the one PM-approved synthetic recipient, also the
  only `NOTIFICATION_SYNTHETIC_RECIPIENTS` entry). None has a default. The addresses come from the
  approved channel and are not stored in Git, reports or PR text.
- **Not created here:** SES identities, configuration sets, roles, users, keys or SSM parameters.
  The sender identity is already verified in the `eu-north-1` sandbox and stays managed outside
  CloudFormation. Importing it is a separate decision.

The policy serves both SES senders that share the one runtime role (#81 Option A): candidate access
codes (#127) and status notifications (#90). Recipient restriction comes from the SES sandbox: only
verified synthetic recipients can receive mail, and the policy allows only the one approved
recipient, both as identity resource and as `ses:Recipients`. A candidate-code test therefore uses that address as the synthetic
application's email.

Validation before any authorized deployment:

```bash
cfn-lint --regions eu-north-1 --template infra/aws/notification-sender.yml
cfn-guard validate --rules infra/aws/notification-sender.guard --data infra/aws/notification-sender.yml
```

Both checks were run with cfn-lint 1.60.1 and cfn-guard 3.2.2. The guard rules also reject these
variants: wildcard action, wildcard identity, missing `ses:FromAddress`, missing `ses:ApiVersion`,
and an additional resource. The CI workflow does not run these checks.

Proposed execution (separately authorized, change set first). Every step runs in this order, and any
mismatch stops before execution.

1. **Derive the role from the intended #156 stack**, not from free text. `RuntimeRoleName` accepts any
   syntactically valid role name, so a change set that shows the expected `1 Add` can still target
   the wrong role.

   ```bash
   ROLE_ARN=$(aws cloudformation describe-stacks --region eu-north-1 \
     --stack-name hiretrack-staging-runtime-host \
     --query "Stacks[0].Outputs[?OutputKey=='RuntimeRoleArn'].OutputValue" --output text)
   ROLE_NAME=${ROLE_ARN##*/}
   # The role must exist and be tagged by the #156 stack:
   aws iam list-role-tags --role-name "$ROLE_NAME" \
     --query "Tags[?Key=='aws:cloudformation:stack-name'].Value" --output text
   # Expected: hiretrack-staging-runtime-host
   ```

   **Take the sender from the approved private operator channel** and confirm it is verified for
   sending in `eu-north-1`. The template grants exactly this identity, so a different valid address
   would pass every later structural check. Do not print or record the address; evidence uses
   `<sender>`.

   ```bash
   read -r -s -p "Approved sender: " SENDER; echo
   read -r -s -p "Approved sandbox recipient: " RECIPIENT; echo
   [ "$SENDER" != "$RECIPIENT" ] && echo "Recipient differs from sender" || echo "Recipient: SAME AS SENDER"
   for ID in "$SENDER" "$RECIPIENT"; do
     aws sesv2 get-email-identity --region eu-north-1 --email-identity "$ID" \
       --query "[IdentityType,VerifiedForSendingStatus]" --output text
   done
   # Expected: two lines EMAIL_ADDRESS True. A NotFoundException, DOMAIN, False or SAME AS SENDER
   # stops the procedure.
   ```

   **Verify the account and the SES sandbox the policy relies on.** Sender verification succeeds in
   both sandbox and production, and this policy does not restrict recipients. Take the approved
   account ID and the approved identity list (the sender plus the synthetic recipients, one address
   per line) from the private operator channel; do not print them. Run this before creating the
   change set; it must also hold before either sender is enabled.

   ```bash
   WORK=$(mktemp -d)  # private working directory for this procedure; used in steps 1-3
   read -r -s -p "Approved account ID: " APPROVED_ACCOUNT; echo
   ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
   [ "$ACCOUNT" = "$APPROVED_ACCOUNT" ] && echo "Account: MATCH" || echo "Account: MISMATCH"
   ROLE_ACCOUNT=$(cut -d: -f5 <<<"$ROLE_ARN")
   [ "$ROLE_ACCOUNT" = "$APPROVED_ACCOUNT" ] && echo "Role account: MATCH" || echo "Role account: MISMATCH"
   aws sesv2 get-account --region eu-north-1 --query ProductionAccessEnabled --output text
   # Expected: Account: MATCH, Role account: MATCH, False. A MISMATCH, True or an error stops
   # the procedure: in production, any address could receive mail from this sender.

   # Sandbox recipients are the verified identities. A domain identity would admit every
   # address in that domain, so none may exist.
   aws sesv2 list-email-identities --region eu-north-1 \
     --query "length(EmailIdentities[?IdentityType=='DOMAIN'])" --output text
   # Expected: 0
   aws sesv2 list-email-identities --region eu-north-1 \
     --query "EmailIdentities[?IdentityType=='EMAIL_ADDRESS'].IdentityName" --output text \
     | tr '\t' '\n' | sort >"$WORK/identities"
   sort "<approved identity list>" | cmp -s - "$WORK/identities" \
     && echo "Identities: MATCH ($(wc -l <"$WORK/identities"))" || echo "Identities: MISMATCH"
   # Expected: Identities: MATCH (<count>). Record only the MATCH/MISMATCH lines, the
   # ProductionAccessEnabled value and the count.
   ```

2. **Create the change set from the reviewed commit**, not from the working tree. A different
   policy with the same resource type and parameters would pass every structural check in step 3,
   so the template itself is bound to the review.

   ```bash
   REVIEWED_SHA=<full SHA of the reviewed commit>
   git cat-file -e "$REVIEWED_SHA^{commit}"
   git show "$REVIEWED_SHA:infra/aws/notification-sender.yml" >"$WORK/reviewed.yml"
   sha256sum "$WORK/reviewed.yml"
   cfn-lint --regions eu-north-1 --template "$WORK/reviewed.yml"
   cfn-guard validate --rules infra/aws/notification-sender.guard --data "$WORK/reviewed.yml"

   CS_ID=$(aws cloudformation create-change-set --region eu-north-1 \
     --stack-name hiretrack-staging-notification-sender \
     --change-set-name "create-90-${REVIEWED_SHA:0:12}" --change-set-type CREATE \
     --template-body "file://$WORK/reviewed.yml" \
     --capabilities CAPABILITY_IAM \
     --parameters ParameterKey=RuntimeRoleName,ParameterValue="$ROLE_NAME" \
                  ParameterKey=SenderEmail,ParameterValue="$SENDER" \
                  ParameterKey=SandboxRecipientEmail,ParameterValue="$RECIPIENT" \
     --query Id --output text)
   echo "$CS_ID"
   ```

   Record the reviewed SHA, the template SHA-256 and the immutable change-set ID (`CS_ID`, an ARN;
   replace the account with `<account-id>` in evidence). Every later command uses `CS_ID`.

3. **Review the change set against the derived values and the reviewed template** before
   requesting execution approval:

   ```bash
   aws cloudformation wait change-set-create-complete --region eu-north-1 --change-set-name "$CS_ID"
   aws cloudformation describe-change-set --region eu-north-1 --change-set-name "$CS_ID" \
     --query "[Changes[].ResourceChange.[Action,LogicalResourceId,ResourceType], Parameters[?ParameterKey=='RuntimeRoleName'].ParameterValue | [0]]"
   # Expected: exactly one Add, SenderPolicy (AWS::IAM::ManagedPolicy), and the
   # RuntimeRoleName value equal to "$ROLE_NAME" from step 1.

   # UPDATE change set: also show Replacement and Scope.
   aws cloudformation describe-change-set --region eu-north-1 --change-set-name "$CS_ID" \
     --query "[Status, Changes[].ResourceChange.[Action,LogicalResourceId,ResourceType,Replacement,join(',',Scope)]]" \
     --output text
   # Expected for UPDATE:
   #   CREATE_COMPLETE
   #   Modify  SenderPolicy  AWS::IAM::ManagedPolicy  False  Properties
   # Any other line (Add, Remove, Replacement True or Conditional, a second resource) stops the
   # procedure.

   # Compare SenderEmail with the approved sender without printing it:
   CS_SENDER=$(aws cloudformation describe-change-set --region eu-north-1 --change-set-name "$CS_ID" \
     --query "Parameters[?ParameterKey=='SenderEmail'].ParameterValue | [0]" --output text)
   [ "$CS_SENDER" = "$SENDER" ] && echo "SenderEmail: MATCH" || echo "SenderEmail: MISMATCH"
   CS_RECIPIENT=$(aws cloudformation describe-change-set --region eu-north-1 --change-set-name "$CS_ID" \
     --query "Parameters[?ParameterKey=='SandboxRecipientEmail'].ParameterValue | [0]" --output text)
   [ "$CS_RECIPIENT" = "$RECIPIENT" ] && echo "SandboxRecipientEmail: MATCH" || echo "SandboxRecipientEmail: MISMATCH"

   # Compare the template stored in this change set with the reviewed file:
   aws cloudformation get-template --region eu-north-1 --change-set-name "$CS_ID" \
     --template-stage Original --query TemplateBody --output text >"$WORK/returned.yml"
   python infra/aws/compare_template.py "$WORK/reviewed.yml" "$WORK/returned.yml"
   # Expected: SenderEmail: MATCH, SandboxRecipientEmail: MATCH, the SHA-256 from step 2, and
   # Template: MATCH.
   # On any MISMATCH, delete the change set and stop. Record only these result lines.
   ```

   `compare_template.py` normalizes only line endings and trailing newlines, so any policy-body
   difference is a mismatch. The offline check
   `python -B -m unittest discover -s infra/aws/tests -p 'test_compare_template.py' -v` shows that
   an extra action, a dropped condition and a wildcard identity are rejected although the resource
   type and parameters are unchanged.

   **Updating the existing stack** (for example to add `SandboxRecipientEmail`): use
   `--change-set-type UPDATE` and name it `update-90-${REVIEWED_SHA:0:12}`; the parameters and
   the checks are the same as for `CREATE`. Expected change: exactly one `Modify` of
   `SenderPolicy` with `Replacement: False`; only `PolicyDocument` changes. Wait with
   `stack-update-complete` after execution.

4. **Request execution approval** with the reviewed SHA, the template SHA-256, the change-set ID
   and the step 1 and step 3 result lines. Execute that same ID only after approval:

   ```bash
   read -r -p "Approved change-set ID: " APPROVED_CS_ID
   bash infra/aws/execute-approved-change-set.sh "$CS_ID" "$APPROVED_CS_ID" && {
     aws cloudformation wait stack-create-complete --region eu-north-1 \
       --stack-name hiretrack-staging-notification-sender
     aws cloudformation update-termination-protection --region eu-north-1 \
       --stack-name hiretrack-staging-notification-sender --enable-termination-protection
     aws iam list-attached-role-policies --role-name "$ROLE_NAME"
   }
   # Expected: Change set: APPROVED ID. On Change set: OTHER ID the script exits 1 and nothing
   # after it runs; stop and request approval again.
   ```

   `execute-approved-change-set.sh` calls `execute-change-set` only when the change-set ID equals
   the approved ID; an empty or missing approved ID is refused. The offline check
   `python -B -m unittest discover -s infra/aws/tests -p 'test_execute_approved_change_set.py' -v`
   uses a stub `aws` on `PATH` to show that a different, empty or missing approved ID exits
   nonzero without an execute call, and that the approved ID is executed exactly once.
   Deployed-role validation and synthetic delivery stay under the separate #90/#106 execution
   approval.

5. **Simulate with all condition inputs.** The allow statement requires exact `ses:FromAddress`
   and `ses:ApiVersion` values, and a present `ses:Recipients` list whose every entry is the
   approved recipient. The organization SCP also needs `aws:RequestedRegion`. Run the positive
   cases. Then change one input per case, so that each denial shows which restriction caused it. Use
   the approved addresses only on the operator workstation. Record the evidence with the addresses
   replaced by `<sender>` and `<recipient>`.

   ```bash
   # SENDER is the verified approved sender from step 1.
   SENDER_ARN="arn:aws:ses:eu-north-1:<account-id>:identity/$SENDER"
   # RECIPIENT is the approved sandbox recipient from step 1.
   RECIPIENT_ARN="arn:aws:ses:eu-north-1:<account-id>:identity/$RECIPIENT"
   OTHER_ARN="arn:aws:ses:eu-north-1:<account-id>:identity/other@example.test"
   sim() { # action resource from-address api-version recipients(comma-separated, "-" = key absent)
     local rcpt=()
     [ "$5" = - ] || rcpt=("ContextKeyName=ses:Recipients,ContextKeyValues=$5,ContextKeyType=stringList")
     aws iam simulate-principal-policy --policy-source-arn "$ROLE_ARN" \
       --action-names "$1" --resource-arns "$2" \
       --context-entries \
         ContextKeyName=aws:RequestedRegion,ContextKeyValues=eu-north-1,ContextKeyType=string \
         "ContextKeyName=ses:FromAddress,ContextKeyValues=$3,ContextKeyType=string" \
         "ContextKeyName=ses:ApiVersion,ContextKeyValues=$4,ContextKeyType=string" \
         "${rcpt[@]}" \
       --query 'EvaluationResults[0].EvalDecision' --output text
   }
   R="$RECIPIENT"; MIX="$RECIPIENT,other@example.test"
   sim ses:SendEmail          "$SENDER_ARN"    "$SENDER"          1 "$R"   # allowed
   sim ses:SendEmail          "$RECIPIENT_ARN" "$SENDER"          1 "$R"   # allowed
   sim ses:SendEmail          "$SENDER_ARN"    "$SENDER"          1 "$MIX" # implicitDeny: ses:Recipients (mixed)
   sim ses:SendEmail          "$SENDER_ARN"    "$SENDER"          1 other@example.test # implicitDeny: ses:Recipients
   sim ses:SendEmail          "$SENDER_ARN"    "$SENDER"          1 -      # implicitDeny: ses:Recipients absent
   sim ses:SendEmail          "$OTHER_ARN"     "$SENDER"          1 "$R"   # implicitDeny: identity ARN
   sim ses:SendEmail          "$SENDER_ARN"    other@example.test 1 "$R"   # implicitDeny: ses:FromAddress
   sim ses:SendEmail          "$SENDER_ARN"    "$SENDER"          2 "$R"   # implicitDeny: ses:ApiVersion
   sim ses:SendRawEmail       "$SENDER_ARN"    "$SENDER"          1 "$R"   # implicitDeny: action
   sim ses:SendTemplatedEmail "$SENDER_ARN"    "$SENDER"          1 "$R"   # implicitDeny: action
   ```

   Pre-deployment check of the policy logic, 18 November 2026: `aws iam simulate-custom-policy`
   with the statement from this template ran against the synthetic identity
   `sender@example.test` and a placeholder account. Results: positive `allowed`; other identity,
   other From address, API version 2, `SendRawEmail` and `SendTemplatedEmail` all `implicitDeny`.
   This exercises the policy document only. It does not cover the deployed role, the SCP or SES
   itself.

   Recipient check, 25 November 2026 (#247): `aws iam simulate-custom-policy` with the resolved
   policy of this template, the approved sender and recipient, `ses:FromAddress` = sender and
   `ses:ApiVersion` = `1`. Results: approved recipient only `allowed` on both the sender and the
   recipient ARN; approved plus `other@example.test` `implicitDeny` on both ARNs; other recipient
   only and `ses:Recipients` absent `implicitDeny`.

Known limits and risks:

- **Role ownership.** The #156 template lists the role's `ManagedPolicyArns` explicitly. After any
  #156 update that changes that list, verify that this policy is still attached
  (`aws iam list-attached-role-policies`). If a later #156 revision adds an optional extra-policy
  parameter, move the attachment there.
- **Sandbox.** The account is in the SES sandbox: 200 messages per 24 hours, verified recipients
  only. Production access is not requested and not needed for the synthetic demo.
- **Mailbox-provider sender.** If the sender is a consumer-mailbox address, messages sent through
  SES fail that provider's DMARC alignment and can land in spam or be rejected. This affects
  delivery, not SES acceptance. #90 already separates acceptance from confirmed delivery. A
  verified domain identity with DKIM would remove the risk; it needs a project domain and a
  separate decision.
- **Live proof** (one synthetic send accepted by SES, a non-sender identity denied) belongs to the
  separately authorized #90/#106 live check, not to this PR.

## Staging deploy workflow (DEPLOY-GAP-01, #102)

**Status: proposal.** [`deploy-role.yml`](deploy-role.yml) and
[`.github/workflows/deploy-staging.yml`](../../.github/workflows/deploy-staging.yml)
replace the Firebase/GCP workflow removed in #175. The PM accepted the gap as
DEPLOY-GAP-01 ([#175](https://github.com/bufubro-1/HireTrack/pull/175#issuecomment-6977689926)).
NFR-09 stays open until one dispatched run against the #156 host is verified.
Nothing here has been deployed. **Disposition (`#102`):** Because the course AWS Free Plan account blocks IAM OIDC provider creation, staging releases executed via the reviewed manual SSM procedure in [`docs/operations/EC2_RELEASE_RUNBOOK.md`](../../docs/operations/EC2_RELEASE_RUNBOOK.md) using the same pinned source SHAs and `@sha256:` image digests.

The workflow is dispatched manually from `main` in the `staging` environment.
It checks that CI passed on the SHA, builds both images for `linux/arm64` and
pushes them by SHA tag. It then sends the `HireTrack-StagingRelease` document to
the host. The document writes the two digests into
`/opt/hiretrack/deploy/staging/release.env` and runs `deploy/staging/start.sh`.
Any non-zero `start.sh` exit (2 configuration, 5 containers, 6 HTTPS readiness
from #161) fails the command and the run. A rerun of the same SHA reuses the pushed images,
because the repositories are immutable.

The stack creates:

- **`GitHubOidcProvider`**, only when `GitHubOidcProviderArn` is empty. The SCP
  denies `iam:ListOpenIDConnectProviders` and `iam:GetOpenIDConnectProvider`, so
  whether a provider already exists, and whether creating one is allowed, is
  **UNVERIFIED**. The account owner must confirm it before the change set.
- **`DeployRole`**, trust `sts:AssumeRoleWithWebIdentity` with `StringEquals` on
  `aud` (`sts.amazonaws.com`) and the exact `sub` passed as `GitHubOidcSubject`.
  There is no `StringLike` and no wildcard. The parameter pattern requires the
  HireTrack repository (by name, or by the immutable owner and repository IDs
  `232330915` and `1387626402`), `environment:staging` and
  `ref:refs/heads/main`; another repository or a subject without the ref is
  rejected before the stack changes. Maximum session is one hour.
- **`DeployPolicy`**: push actions on the two named repositories,
  `ssm:SendCommand` on the one document and the one instance, and
  `ecr:GetAuthorizationToken` and `ssm:GetCommandInvocation` on `*`, because AWS
  defines no resource type for either. There is no `iam:PassRole`, parameter,
  session, EC2, delete or administration action. `GetCommandInvocation` can read
  the output of any Run Command in the account; `start.sh` prints names,
  versions and digests only.
- **`ReleaseDocument`**: a Command document whose six parameters are limited to
  hex or digits (`allowedPattern`), because they are substituted into a root
  script.
  Before it changes `release.env`, it recomputes the host-files manifest digest
  on the host and stops unless it equals `HostFilesDigest`. The manifest is
  one `<sha256>  <path>` line per file under `compose.staging.yaml`,
  `compose.https.yaml` and `deploy/staging`, sorted by path. The host-local
  `release.env`, `release.env.last-good`, `secrets.ref` and `DEPLOYED_SHA` are
  excluded. The workflow computes the same digest from `STAGING_HOST_FILES_SHA`,
  so a changed, extra or missing host file fails the release.

Releases are bounded and ordered, so a command that runs after its workflow
gave up cannot overwrite a newer release:

- `send-command` uses `--timeout-seconds 60`: a command not started within 60 s
  never runs. The document step stops after 1200 s. The workflow polls for
  1350 s, so it always sees a final status.
- The workflow passes `DispatchedAt` (Unix time at send). The host holds
  `flock` on `/opt/hiretrack/.release.lock` for the whole release (a second
  command exits 7) and keeps the latest received value in
  `/opt/hiretrack/.release-dispatched-at`. A command whose `DispatchedAt` is not
  newer exits 8 before any change.
- The lock covers the configuration change, `start.sh` and the release record.
  The document keeps the lock's file descriptor (fd 9) open into `start.sh`,
  which reuses it (#161). A manual `start.sh` (secret rotation, runbook rollback)
  opens the lock itself, so it exits 7 while an SSM release runs, and an SSM
  release exits 7 while a manual start runs.
- `release.env.last-good` is written only after `start.sh` succeeds, together
  with `DEPLOYED_SHA`. Failed attempts change `release.env` but never the
  last-good copy.

The workflow never starts the host. A stopped or unregistered host makes
`ssm:SendCommand` fail with `InvalidInstanceId`, and the job stops with a
message that the start needs separate approval (#144).

### Before the first run (each step separately approved)

1. Confirm the OIDC provider case with the account owner and deploy the stack
   through a reviewed change set (`CAPABILITY_IAM`). Record the change-set ID,
   source SHA and outputs under #102.
2. Repository settings (admin):
   - set the OIDC sub template to include `repo`, `context` and `ref`, so the sub
     names the environment and `refs/heads/main`. On 20 November 2026 the
     repository used the default template with immutable IDs
     (`repo:bufubro-1@232330915/HireTrack@1387626402`, no ref), which the
     parameter pattern rejects;
   - in the `staging` environment, allow deployments from `main` only and require
     `@bufubro-1` as reviewer;
   - set the environment variables `STAGING_DEPLOY_ROLE_ARN` (stack output),
     `STAGING_INSTANCE_ID` (#156 `RuntimeInstanceId`) and `STAGING_HOST_FILES_SHA`.
3. Find the exact `sub`: the first dispatch fails to assume the role until
   `GitHubOidcSubject` matches. The failed `AssumeRoleWithWebIdentity` event in
   CloudTrail shows the subject. Update the parameter through another change
   set. Do not print the token.
4. Prepare `/opt/hiretrack` on the host per runbook step 3 (PR #161): the
   reviewed `compose*.yaml`, `deploy/staging/` and `release.env`. Set
   `STAGING_HOST_FILES_SHA` to the commit those files came from. The workflow
   stops if `compose.staging.yaml`, `compose.https.yaml` or `deploy/staging`
   changed since that commit.

### Roll back

Dispatch the workflow from `main` with `rollback_sha` set to the source SHA of
an earlier release. The run title records each release's source SHA
(`Staging release <sha>`). The workflow accepts `rollback_sha` only when it is
an ancestor of the dispatch SHA and a successful run with that title exists. It
then resolves both images from that SHA's immutable tags, so the API and web
images always come from one release. `SourceSha` (the rollback release) and
`DispatchSha` (the run) are recorded separately in the run summary and the SSM
output; the host's `DEPLOYED_SHA` holds the source. After a failed release,
`release.env.last-good` (the configuration of `DEPLOYED_SHA`) and the
runbook's rollback remain the manual path.

### Validation

```bash
cfn-lint --regions eu-north-1 --template infra/aws/deploy-role.yml
cfn-guard validate --rules infra/aws/deploy-role.guard --data infra/aws/deploy-role.yml
python -m pytest infra/aws/tests -q
docker run --rm -v "$PWD:/repo" -w /repo rhysd/actionlint@sha256:b1934ee5f1c509618f2508e6eb47ee0d3520686341fec936f3b79331f9315667 -no-color
```

Checked with cfn-lint 1.60.1, cfn-guard 3.2.1 and actionlint 1.7.12 (shellcheck
0.11.0). The CI `infra-static` job runs the offline tests and actionlint;
cfn-lint and cfn-guard remain local. No live OIDC exchange, SCP behaviour or SSM
run is established by these checks.
