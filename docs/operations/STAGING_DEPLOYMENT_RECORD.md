# Staging deployment record — #141 storage and #156 runtime host (DEL-08-05 / #144)

**Operator:** Emirhan Sandal (`@Emoli22`), DevOps/cloud/security owner.<br/>
**Date:** 18 November 2026 (Europe/Istanbul).<br/>
**Region:** `eu-north-1` (Stockholm, AWS-REGION-01).<br/>
**Account:** the HireTrack course account. The account ID is redacted as `<account-id>` in this record.<br/>
**Authorization:** **UNVERIFIED.** Emirhan executed both change sets. Emirhan reports that Efe
authorized the execution. #144 requires a dated decision against the pinned execution package
*before* the AWS change. No retrievable record links a contemporaneous approval that covers all of
the following:

- the two change-set IDs (`create-141-dce93c8`, `create-156-4afa1b6`);
- the pinned source SHAs (`dce93c8`, `4afa1b6`);
- the temporary `FrontendOrigin` value `https://pending.invalid`. The #141 review asked for the exact
  HTTPS origin to be confirmed before deployment, and the placeholder is not that origin.

This gap was recorded on #144 for PM disposition. The PM's final decision (below) keeps it
**UNVERIFIED**. This record documents what was executed. It does not establish that the execution
was authorized as #144 requires.

**PM disposition, 18 November 2026 ([#144](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6978088826)):**
*Required changes.* Both stacks are retained temporarily for evidence and reconciliation, with
termination protection in place. QA stays on hold. The pre-execution authorization stays
**UNVERIFIED**. The disposition is forward-looking only: it grants temporary retention under
conditions and does not retroactively authorize the execution. The conditions are:
- app and QA ingress stay inactive;
- the placeholder CORS stays fail-closed;
- staging and synthetic data only;
- every deployment, public activation, AWS/Atlas/IAM change, Compose installation, runtime secret
  and worker/SES/candidate-access enablement needs its own explicit authorization.

The reconciliation package that the disposition requires is section 10.

**PM final decision, 18 November 2026 ([#144](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6979708719)):** conditional retention of both stacks
through **30 November 2026, 23:59 Istanbul**. App access and #106 QA stay on hold. The decision
selects options A-F of section 10.6 as follows: A retain with safeguards (retention review on
20 November, 17:00 Istanbul); B keep the existing 1, 5 and 20 USD alerts, with 5 USD as the
November planning target and no 30 USD budget; C stop first, then manual starts only on confirmed
QA days from 09:00 to 21:00 Istanbul; D CORS-only update after #101; E defer the `sshd` change and
keep access through SSM; F reconcile #141 and #156 at their current heads before a separate merge
decision. It is a forward decision: the pre-execution authorization of the 18 November change sets
and the global IAM write history stay **UNVERIFIED**.

**PM execution approval for the one-time host stop, 18 November 2026 ([#144](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6980542717)):** one
normal EC2 stop of `i-0fe57c4321877900b` under decision C. The Elastic IP, the EBS volume, both
stacks and their termination protection stay in place. Any later start or other AWS action needs
its own approval.

**Stop executed, 20 November 2026.** Before the stop, Emirhan verified the region (`eu-north-1`), that
the stack output `RuntimeInstanceId` is `i-0fe57c4321877900b`, and, through a read-only SSM command,
that the host ran 0 containers with nothing listening on 80/443 (app access and #106 QA inactive).

| Item | Observed |
|---|---|
| Stop requested | 2026-11-20 10:38:18 UTC (13:38 Istanbul), `aws ec2 stop-instances` |
| `wait instance-stopped` returned | 2026-11-20 10:38:37 UTC |
| Final instance state | `stopped`, `User initiated (2026-11-20 10:38:19 GMT)` |
| Elastic IP | `13.51.244.223` (`eipalloc-080aa80f5ecf7cbca`), still associated with the instance |
| Root volume | `vol-03dfc71398f45a9d0`, 20 GB, `in-use` (retained) |
| Stacks | both `CREATE_COMPLETE`, termination protection on |

Use 10:38 UTC as the stop time for the 20 November cost checkpoint. A later start needs its own
approval under decision C.

This record covers the creation of two CloudFormation stacks. Neither stack is acceptance of the
runtime, the release (#161), TLS, Atlas connectivity, SES delivery or any application route. No
secret value, credential, candidate data or private mailbox address appears here.

## 1. Pre-deployment state (read-only inventory)

The inventory ran on the same day before any change. It found:

- no CloudFormation stacks, S3 buckets, Elastic IPs, Lambda functions, API Gateway APIs,
  CloudFront distributions, CloudWatch log groups or SSM parameters under `/hiretrack/`;
- hand-made smoke resources that no stack manages: two stopped `t4g.small` instances
  (`hiretrack-smoke-lsoviwpo`, `hiretrack-smoke-azb-20261113`), their role and instance profile,
  the security group `hiretrack-smoke-lsoviwpo`, the unused security group `launch-wizard-1` with
  TCP 22 open to `0.0.0.0/0`, and two EventBridge Scheduler stop roles that no schedule uses;
- the ECR repositories `hiretrack-smoke-lsoviwpo/api` and `hiretrack-smoke-lsoviwpo/web`
  (IMMUTABLE, scan on push, AES256, no lifecycle policy);
- SES in the sandbox (`ProductionAccessEnabled=false`, 200 messages per 24 hours, `HEALTHY`)
  with three verified email-address identities and no configuration set;
- budgets of 1, 5 and 20 USD, with 0.648 USD actual spend for the month.

An organization service control policy denies the account access to every region except
`eu-north-1`, and denies `iam:ListOpenIDConnectProviders`. The OIDC providers and the other regions
are therefore **UNVERIFIED**.

The smoke resources were not changed, replaced or deleted. #170 covers synthetic MongoDB records and
S3 object versions, not this infrastructure. *Update, 18 November:* their cleanup, including the open
`launch-wizard-1` security group, is now tracked in
[#180](https://github.com/bufubro-1/HireTrack/issues/180), each step with its own approval.

## 2. Sources

The templates were taken from the approved draft PR heads, not from `main`. The PRs are not merged at
the time of this record.

| File | Source commit | SHA-256 |
|---|---|---|
| `infra/aws/resume-storage.yml` | #141 `dce93c8048591b93aa19e3b2341987bc7ef97ae5` | `201f6f5a18045a3f006cb52f55882cf2afdbb24e165623025ceecb7e07653dbb` |
| `infra/aws/resume-storage.guard` | #141 `dce93c8` | `b5be002f0df067364b8f463ed3888e84d9fcd7ac002f3a93a6b112ef86179dbf` |
| `infra/aws/runtime-host.yml` | #156 `4afa1b627357806352ccf1ad261c4c07ef1d725a` | `9aac0adcdf6dfe6de3ed8932e8b29b27cd16d1d78ecdcf574f6aa257989f2041` |
| `infra/aws/runtime-host.guard` | #156 `4afa1b6` | `b6328adf6c23ed626388e07d37b21f44f63ec52fd3109ca63c3f44c099055674` |

If either PR changes these files before it merges, the merged template differs from the deployed
template. The stack must then be reconciled through a new reviewed change set.

### Deviations from the 16 November execution package

The [execution package on #144](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6921767387)
is the reviewable proposal. The execution differed from it as follows. The PM's disposition on #144
covers these differences too.

| Item | 16 November package | Executed on 18 November | Reason |
|---|---|---|---|
| #156 source | `6fc8076` | `4afa1b6` | `4afa1b6` is the later #156 head. It fixes the `WriteHostLogs` log-stream ARN from the #156 review. This template version was not part of the package. |
| Stack names | `hiretrack-resume-storage`, `hiretrack-runtime-host` | `hiretrack-staging-resume-storage`, `hiretrack-staging-runtime-host` | Chosen at execution. Not in the package. |
| Change-set names | `create-dce93c8`, `create-6fc8076` | `create-141-dce93c8`, `create-156-4afa1b6` | Follow the stack and SHA change |
| `ImageId` | `ami-067860620db69db65` | `ami-0ca4cc302f6161202` | The package said "re-resolved and pinned at execution" |
| Tags, termination protection | not specified | added (`Project`, `Environment`, `Issue`, `SourceSha`); protection enabled | Added at execution |
| `FrontendOrigin`, subnet, instance type, ECR repositories | `https://pending.invalid`, `eu-north-1b`, `t4g.small`, smoke repositories | same | — |
| USD 30 budget alert | proposed as a separate approved change | not created | Not part of these stacks |

## 3. Pre-deployment checks (run fresh on 18 November 2026)

| Check | Result |
|---|---|
| `cfn-lint --regions eu-north-1 --template infra/aws/resume-storage.yml` (cfn-lint 1.60.1) | PASS, exit 0 |
| `cfn-lint --regions eu-north-1 --template infra/aws/runtime-host.yml` (cfn-lint 1.60.1) | PASS, exit 0 |
| `cfn-guard validate --rules infra/aws/resume-storage.guard --data infra/aws/resume-storage.yml` (cfn-guard 3.2.2) | PASS, exit 0 |
| `cfn-guard validate --rules infra/aws/runtime-host.guard --data infra/aws/runtime-host.yml` (cfn-guard 3.2.2) | PASS, exit 0 |
| `aws cloudformation validate-template` (both templates) | PASS; both require `CAPABILITY_IAM` |

The tools ran from an isolated local environment. No project dependency was added.

## 4. Stack `hiretrack-staging-resume-storage` (#141)

| Item | Value |
|---|---|
| Change set | `create-141-dce93c8` (`changeSet/create-141-dce93c8/67efbe88-ba8c-4204-a49c-04f275d1097a`) |
| Reviewed changes | 3 × `Add`: `ResumeBucket` (`AWS::S3::Bucket`), `ResumeBucketPolicy` (`AWS::S3::BucketPolicy`), `RuntimeResumeAccessPolicy` (`AWS::IAM::ManagedPolicy`) |
| Stack ID | `stack/hiretrack-staging-resume-storage/b17fd830-e33a-11f1-a6af-0affd74c41df` |
| Status | `CREATE_COMPLETE`; termination protection enabled |
| Tags | `Project=HireTrack`, `Environment=staging`, `Issue=141`, `SourceSha=dce93c8` |
| Parameter `FrontendOrigin` | `https://pending.invalid` (placeholder, see below) |
| Output `ResumeBucketName` | `hiretrack-staging-resume-storage-resumebucket-i91zplrbpa4y` |
| Output `ResumeBucketRegion` | `eu-north-1` |
| Output `RuntimeResumeAccessPolicyArn` | `arn:aws:iam::<account-id>:policy/hiretrack-staging-resume-storage-RuntimeResumeAccessPolicy-yVKjk1ew6UJi` |

**Why `FrontendOrigin` is a placeholder.** The real origin is `https://<Elastic IP>`, which exists only
after #156 runs. #156 needs the #141 policy ARN, so #141 must run first. The placeholder passes the
template's `AllowedPattern`, and its `.invalid` top-level domain never resolves. The bucket CORS rule
therefore allows no browser origin until a reviewed update replaces the placeholder. Runbook step 6
of #161 schedules that update after browser-trusted HTTPS is verified. Until then, browser resume
upload to this bucket fails by design.

Post-deployment verification:

| Check | Result |
|---|---|
| `s3api get-bucket-versioning` | `Enabled` |
| `s3api get-bucket-encryption` | `AES256` |
| `s3api get-public-access-block` | all four settings `true` |
| `s3api get-bucket-cors` | one rule: `PUT` from `https://pending.invalid` only |
| `s3api get-bucket-policy` | statements `DenyInsecureTransport`, `DenyPutWithoutCreateOnlyCondition`, `DenyPutWithOtherIfNoneMatch` |

The bucket has `DeletionPolicy: Retain`. Deleting the stack does not delete the bucket or its
object versions.

## 5. Stack `hiretrack-staging-runtime-host` (#156)

| Item | Value |
|---|---|
| Change set | `create-156-4afa1b6` (`changeSet/create-156-4afa1b6/b108ff97-de6f-4ece-aec4-28359cf20b45`) |
| Reviewed changes | 8 × `Add`: `RuntimeLogs`, `RuntimeHostPolicy`, `RuntimeRole`, `RuntimeInstanceProfile`, `RuntimeSecurityGroup`, `RuntimeLaunchTemplate`, `RuntimeInstance`, `RuntimeAddress` |
| Stack ID | `stack/hiretrack-staging-runtime-host/fccd5740-e33a-11f1-a325-0affc61ac801` |
| Status | `CREATE_COMPLETE`; termination protection enabled |
| Tags | `Project=HireTrack`, `Environment=staging`, `Issue=156`, `SourceSha=4afa1b6` |

Parameters:

| Parameter | Value | Reason |
|---|---|---|
| `RuntimeResumeAccessPolicyArn` | #141 output above | Required link to the storage policy |
| `ApiRepositoryName` | `hiretrack-smoke-lsoviwpo/api` | The #156 README reuses the existing two repositories by name |
| `WebRepositoryName` | `hiretrack-smoke-lsoviwpo/web` | Same |
| `ImageId` | `ami-0ca4cc302f6161202` | Latest Amazon Linux 2023 arm64 AMI, read on 18 November 2026 from the public SSM parameter `/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-arm64`. Pinned: a later stack update does not replace the host silently. |
| `InstanceType` | `t4g.small` | Template default |
| `VpcId` | `vpc-0b9e6f3e9cd48f8f1` | Default VPC, the only VPC in the region |
| `SubnetId` | `subnet-05ef0ac3ba372ef24` (`eu-north-1b`) | The 13 November replacement smoke instance launched here. `eu-north-1a` returned `InsufficientInstanceCapacity` for `t4g.small` in earlier attempts. |

Outputs:

| Output | Value |
|---|---|
| `RuntimeInstanceId` | `i-0fe57c4321877900b` |
| `PublicIp` | `13.51.244.223` (allocation `eipalloc-080aa80f5ecf7cbca`) |
| `FrontendOrigin` | `https://13.51.244.223` (candidate value for #141, see section 4) |
| `RuntimeRoleArn` | `arn:aws:iam::<account-id>:role/hiretrack-staging-runtime-host-RuntimeRole-7keWzcYqa3do` |
| `RuntimeLogGroupName` | `hiretrack-staging-runtime-host-RuntimeLogs-H3rCKRXhImcu` (14-day retention) |

Post-deployment verification:

| Check | Result |
|---|---|
| `ec2 describe-instances` | `running`, `t4g.small`, `eu-north-1b`, pinned AMI, no key pair, IMDSv2 `required`, hop limit 2, encrypted 20 GB gp3 root volume |
| Security group `sg-0be9609e73af1a700` | Ingress TCP 80 and 443 from `0.0.0.0/0` only (no SSH). Egress TCP 443 and 27017 only. |
| `ec2 describe-addresses` | The Elastic IP is associated with the instance |
| `ssm describe-instance-information` | `PingStatus=Online`, Amazon Linux 2023, agent `3.3.5828.0` |
| SSM Run Command `AWS-RunShellScript` (read-only: `docker --version`, `systemctl is-active docker`, `docker compose version`) | `Success`: Docker `25.0.14` is `active`. **Docker Compose plugin is missing** (`docker: 'compose' is not a docker command`). |

Nothing listens on ports 80 or 443 yet, because the release (#161) has not run.

## 6. Effective runtime-role permissions (IAM policy simulation)

`aws iam simulate-principal-policy` ran against `RuntimeRoleArn` with the context key
`aws:RequestedRegion=eu-north-1`.

Without that context key, the organization SCP returns `explicitDeny` for every action except
CloudWatch Logs. This happens because the simulation cannot evaluate the SCP's region condition. It
is a simulation artifact. It does not predict a runtime deny for calls in `eu-north-1`.

| Action | Resource | Result | Expected |
|---|---|---|---|
| `ssm:GetParameter` | `parameter/hiretrack/runtime/api/jwt-secret` | allowed | allowed |
| `ssm:GetParameter` | `parameter/hiretrack/other/x` | implicitDeny | deny |
| `ssm:PutParameter` | `parameter/hiretrack/runtime/api/jwt-secret` | implicitDeny | deny |
| `s3:GetObject` | `<bucket>/resumes/a.pdf` | allowed | allowed |
| `s3:GetObjectVersion` | `<bucket>/resumes/a.pdf` | allowed | allowed |
| `s3:GetObject` | `<bucket>/other/a.pdf` | implicitDeny | deny |
| `s3:DeleteObject` | `<bucket>/resumes/a.pdf` | implicitDeny | deny |
| `s3:ListBucket` | `<bucket>` | implicitDeny | deny |
| `s3:PutObject` with `s3:if-none-match=*` | `<bucket>/resumes/a.pdf` | allowed | allowed |
| `s3:PutObject` without `s3:if-none-match` | `<bucket>/resumes/a.pdf` | implicitDeny | deny |
| `ecr:BatchGetImage` | `repository/hiretrack-smoke-lsoviwpo/api` | allowed | allowed |
| `ecr:BatchGetImage` | `repository/hiretrack-smoke-lsoviwpo/web` | allowed | allowed |
| `ecr:PutImage` | `repository/hiretrack-smoke-lsoviwpo/api` | implicitDeny | deny |
| `ses:SendEmail` | project sender identity | implicitDeny | deny (#90 adds a separate, reviewed policy) |
| `logs:PutLogEvents` | stack log group, any stream | allowed | allowed |

The simulation evaluates identity policies and the SCP. It does not evaluate the bucket policy. The
bucket policy adds the transport and create-only denies listed in section 4.

## 7. Cost

*Original estimate, 18 November 2026, kept as history.* The current conditional forecasts, based
on Pricing API rates and the PM's stop-first decision, are in [section 10.5](#105-cost-operating-window-stop-and-rollback).

These are on-demand estimates for `eu-north-1`. They were not taken from the Pricing API.

| Item | Estimate per month |
|---|---|
| `t4g.small` instance, running all month | about 12 USD |
| Public IPv4 / Elastic IP | about 3.6 USD |
| 20 GB gp3 root volume | about 1.6 USD |
| S3, CloudWatch Logs, SSM standard parameters | under 1 USD at demo volume |

The total is about 17 USD per month while the instance runs. The 5 USD budget alert is expected this
month. Stopping the instance outside operating windows removes the instance-hour cost. The Elastic IP
and the volume are still billed while the instance is stopped. The two stopped smoke instances add
about 3.2 USD per month for their volumes until a separately tracked and approved cleanup removes them.

## 8. Handoffs and open items

| Item | Owner | Next step | Blocks |
|---|---|---|---|
| Add `13.51.244.223/32` to the Atlas IP access list | Efe | **Blocked.** The #144 decision is made; this Atlas change still needs its own approval. Use Atlas project network access, not the runtime host. | Every database call from the host |
| Create the SecureString parameters `/hiretrack/runtime/api/mongodb-uri` and `/hiretrack/runtime/api/jwt-secret` (AWS-managed `aws/ssm` key) and report only names and versions | Efe stores values; Emirhan supplied the names | **Blocked.** The #144 decision is made; creating runtime secrets still needs its own approval. Then run `ssm put-parameter --type SecureString` from an authorized operator identity, never from the runtime role. | #161 step 4 |
| Pre-execution authorization gap: no linked contemporaneous approval of the change-set IDs, source SHAs and the temporary `FrontendOrigin` | PM (Efe), disposition; Emirhan, records it on #144 | Decided: the [PM final decision](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6979708719) keeps it `UNVERIFIED`. | Acceptance reliance on this record |
| Install the Docker Compose plugin on the host | Emirhan | Pinned, checksum-verified install in step 3 of the #161 runbook (`c731085`). It is not done through user data, because changing #156 user data would replace the instance. Needs its own approval under the #144 decision. | #161 release start (step 6) |
| Replace the `FrontendOrigin` placeholder | Emirhan, Barkin (#101) | Reviewed #141 stack update after browser-trusted HTTPS works | Browser resume upload |
| Scoped `ses:SendEmail` for the runtime role | Emirhan | #90 policy PR (separate) | #90, #106 live checks |
| Smoke-resource cleanup, including the open `launch-wizard-1` security group | Emirhan (execution), Efe (approval of each step) | Tracked in [#180](https://github.com/bufubro-1/HireTrack/issues/180); `launch-wizard-1` first. Decision C assumes the smoke volumes are cleaned by 20 November. | Cost and hygiene only |
| Merge #141 and #156 with the deployed source unchanged | PR authors, PM | Decision F: review the current PR heads before a separate merge decision; keep `dce93c8` and `4afa1b6` as deployment provenance | Source/stack consistency |
| One-time stop of `i-0fe57c4321877900b` | Emirhan (execution approved) | [Approved](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6980542717). Verify the region and instance against the stack output and confirm app access and #106 QA are inactive, then stop. **Done** 2026-11-20 10:38 UTC: `stopped`, Elastic IP `13.51.244.223` retained (see the header) | 20 November cost checkpoint |

## 9. Rollback and stop

- **Stop compute:** run `aws ec2 stop-instances --instance-ids i-0fe57c4321877900b`. The Elastic IP
  stays allocated, so the Atlas allowlist entry stays valid.
- **Remove a stack:** first disable termination protection, then delete the stack. Each step needs
  separate approval. The resume bucket and its data are retained (`DeletionPolicy: Retain`) and need
  their own decision. Deleting the runtime-host stack releases the Elastic IP, which invalidates the
  Atlas allowlist entry.
- This record authorizes no further change.

## 10. Reconciliation package for the PM disposition (#144 item 2)

**Prepared:** 18 November 2026, about 15:15 Istanbul (12:15 UTC), by Emirhan.
**Method:** read-only only:
- `describe-*`, `get-*` and `list-*` calls;
- CloudFormation drift detection (it records a detection run and changes no resource);
- IAM Access Analyzer `validate-policy`;
- CloudTrail `lookup-events`;
- one read-only SSM Run Command (`ss -ltnu`, `docker ps`, a Compose plugin presence test).

No resource, policy, parameter or setting was changed. The account ID is redacted.

### 10.1 Live stacks against the pinned templates

| Check | `hiretrack-staging-resume-storage` | `hiretrack-staging-runtime-host` |
|---|---|---|
| Status, termination protection | `CREATE_COMPLETE`, enabled | `CREATE_COMPLETE`, enabled |
| Deployed template (`get-template --template-stage Original`) against the pinned file | **byte-identical**; SHA-256 `201f6f5a…` = #141 `dce93c8` | **byte-identical**; SHA-256 `9aac0adc…` = #156 `4afa1b6` |
| Drift detection (12:13 UTC) | `IN_SYNC`, 0 drifted (`ResumeBucket`, `RuntimeResumeAccessPolicy`) | `IN_SYNC`, 0 drifted (all 8 resources) |
| Updates since creation | none (`LastUpdatedTime` is the creation/protection time) | none |

Drift detection does not support `AWS::S3::BucketPolicy`. The bucket policy was therefore checked
directly (section 4): it has exactly the 3 template statements.

### 10.2 Role attachments and effective permissions

- `RuntimeRole` has exactly the three managed policies in the template:
  - `AmazonSSMManagedEC2InstanceDefaultPolicy` (AWS managed, default version `v2`);
  - `RuntimeResumeAccessPolicy` (`v1`, 1 attachment);
  - `RuntimeHostPolicy` (`v1`, 1 attachment).
- No inline policy, no permissions boundary. Trust is `ec2.amazonaws.com` only. One instance
  profile. Maximum session 3600 s.
- Access Analyzer `validate-policy` results:
  - `RuntimeHostPolicy`: no findings.
  - `RuntimeResumeAccessPolicy`: one `WARNING` `WILDCARD_WITHOUT_LIKE_OPERATOR`, the same as in the
    16 November package. It refers to the literal `*` in the `s3:if-none-match` condition, which
    must be compared with `StringEquals` (the template comment explains why).
- Effective permissions: the 15 simulated cases in section 6 are unchanged, because no policy was
  updated (`v1`).

### 10.3 Exposure

| Item | Live state | Assessment |
|---|---|---|
| Security group ingress | TCP 80 and 443 from `0.0.0.0/0`; no other rule, no IPv6 | As in the template. **Nothing listens** on 80/443 (below), so connections are refused. App and QA ingress are inactive as the disposition requires. |
| Listening sockets on the host (`ss -ltnu`) | TCP 22 (`sshd`, AL2023 default), loopback 46181 (SSM agent), chrony on loopback 323, DHCP clients | `sshd` cannot be reached, because the security group has no port 22 rule and the instance has no key pair. Disabling it is an optional hardening point (10.6). |
| Containers, Compose plugin | 0 running containers; plugin absent | No application runtime is present. |
| Instance metadata | IMDSv2 `required` | As in the template. |
| Resume bucket | 0 object versions, 0 delete markers; CORS origin `https://pending.invalid` | Empty and fail-closed. |
| SSM parameters under `/hiretrack/` | 0 | No runtime secret exists. |
| Log group | 14-day retention, 0 bytes stored | Nothing has run. |
| Writes since 10:20 UTC (CloudTrail, all pages, `eu-north-1`) | Only two principals: the operator session (CloudFormation, EC2, S3, Logs, KMS grants from the change sets, termination protection, the two `DetectStackDrift` runs and the two read-only SSM commands; re-checked at 12:30 UTC after the delivery delay) and the instance itself (`ssm.amazonaws.com` agent registration and heartbeat) | No unexpected writer. IAM events are global and logged in `us-east-1`, which the organization SCP blocks for this role, so IAM write history is **UNVERIFIED**. The live IAM state above matches the template. |

No material exposure or permission beyond the reviewed scope was found.

### 10.4 Deviations from the 16 November package and their disposition

| Deviation (see section 2) | Proposed handling | Reason |
|---|---|---|
| #156 source `4afa1b6` instead of `6fc8076` | **Accept**, then merge #156 at `4afa1b6` unchanged | `4afa1b6` is the reviewed fix to the log-stream ARN, and #156 is approved at that head. `6fc8076` would grant a log permission that matches no stream. |
| Stack names `hiretrack-staging-*` | **Accept**; record the names in #144 | Renaming a stack means deleting and recreating it. That would release the Elastic IP and recreate the role and host for a naming-only gain. |
| Change-set names | **Accept** | Metadata only. |
| AMI `ami-0ca4cc302f6161202` instead of `ami-067860620db69db65` | **Accept** | The package anticipated "re-resolved and pinned at execution". Changing the AMI would replace the instance. |
| Tags (`Project`, `Environment`, `Issue`, `SourceSha`) | **Accept** | Metadata; no permission references them. |
| Termination protection | **Keep** | Required by the disposition. |
| USD 30 budget alert not created | **Decision point B** (10.6) | Existing alerts are at 1, 5 and 20 USD. |

**No corrective template diff is required.** The live stacks equal the approved PR heads byte for
byte. Merging #141 at `dce93c8` and #156 at `4afa1b6` without further changes makes `main` match
the live state.

### 10.5 Cost, operating window, stop and rollback

**Actual spend:** 0.681 USD month to date (AWS Budgets, 18 November). Cost Explorer returned no
per-service rows for this month, so there is no breakdown.

**Rates.** All three rates are On-Demand list prices from the AWS Pricing API for `eu-north-1`,
queried on 18 November 2026:
- `t4g.small`: 0.0172 USD/h (`EUN1-BoxUsage:t4g.small`);
- public IPv4: 0.005 USD/h, the same idle or in use (`EUN1-PublicIPv4:IdleAddress`/`InUseAddress`);
- gp3: 0.0836 USD per GB-month (`EUN1-EBS:VolumeUsage.gp3`).

| State | Billed items | About per day |
|---|---|---|
| Running | instance 0.413 + public IPv4 0.120 + 20 GB gp3 0.056 | **0.59 USD** |
| Stopped | public IPv4 0.120 + gp3 0.056 | **0.18 USD** |
| Smoke leftovers (#180, untracked by these stacks) | 2 × 20 GB gp3 | 0.11 USD |

**Budget target.** The account has cost alerts at 1, 5 and 20 USD. The plan below keeps November
**below the 5 USD alert**. The 20 USD alert stays the hard ceiling.

**Requested operating window:** from now until 30 November 2026, 23:59 Istanbul. This is the window
of the 16 November package. Use after 30 November, including the final demo date, needs a separate
decision.

| Scenario for the rest of November (from 18 November, 15:30 Istanbul) | Host hours | Month total (estimate) | Below 5 USD |
|---|---|---|---|
| Host running continuously; smoke volumes kept | 296 | about 9.4 USD | no |
| Host running continuously; smoke cleaned by 20 November (#180) | 296 | about 8.3 USD | no |
| **Recommended:** host stopped now; from 23 November it runs only 09:00–21:00 Istanbul for QA (8 days × 12 h); smoke cleaned by 20 November | 96 | **about 4.8 USD** | **yes** |
| Same, but smoke volumes kept | 96 | about 6.0 USD | no |

**Update, 20 November 2026 (checkpoint reforecast).** The host was stopped at 10:38 UTC (see the
header). The #180 cleanup finished at 10:51 UTC: both smoke instances and both smoke volumes are
gone, so the smoke line above no longer applies. AWS Budgets reports 1.159 USD actual spend month to
date. Budget data can lag by up to a day. For the rest of the window (from 10:38 UTC on 20 November
to 23:59 Istanbul on 30 November, about 250 hours) the forecast is:

| Item | Estimate |
|---|---|
| Actual spend to date (Budgets) | 1.159 USD |
| Public IPv4, about 250 h at 0.005 USD/h | about 1.25 USD |
| 20 GB gp3 for the rest of the window | about 0.58 USD |
| Host hours: at most 96 h of QA windows (8 days x 12 h, decision C) at 0.0172 USD/h | at most about 1.65 USD |
| **November total** | **about 3.0 USD without QA starts; at most about 4.6 USD with 96 QA hours** |

Both totals stay **below the 5 USD planning target**. Only separately approved QA windows add host
hours. Any extension past 30 November needs its own decision.

The totals include the 0.681 USD already spent, about 5 host hours today, the public IPv4 address
(about 1.48 USD) and the 20 GB gp3 volume (about 0.69 USD) for the whole window. The address and
the volume are fixed while the stack is retained; only host hours and the smoke volumes can be
reduced. A stopped host keeps the Elastic IP, and so the future Atlas allowlist entry.

Daily start and stop are manual operator commands (`aws ec2 start-instances` /
`stop-instances`), each recorded with its time. No scheduler is proposed: it would add a new IAM
role and a new AWS change.

**Stop impact.** Run `aws ec2 stop-instances --instance-ids i-0fe57c4321877900b`. No data is lost:
the host holds none. Docker stays installed on the root volume. A start takes about a minute and
keeps `13.51.244.223`. The instance charge stops. The IPv4 and volume charges continue.

**Rollback impact.** Each step needs separate approval, in this order:
1. Disable termination protection on the host stack, then delete it. This terminates the instance
   and its volume, **releases `13.51.244.223`** (a new address would be needed and any allowlist
   entry would be invalid), and deletes the role, instance profile, host policy, security group,
   launch template and the empty log group.
2. Only then the storage stack: its managed policy cannot be deleted while it is attached to the
   host role. The bucket is retained (`DeletionPolicy: Retain`) and empty. Removing it is a
   separate step.

The residual cost after a full rollback is about 0 USD (an empty bucket). The smoke resources are
not affected (#180).

### 10.6 Approval points and exact corrective diffs (nothing is executed by this package)

**A. Accept the deviations in 10.4 and retain both stacks** under the disposition conditions until
30 November. Owner: Efe.

**B. Budget alert.** Choose one:
1. Keep the existing 1, 5 and 20 USD alerts and do not create the USD 30 budget. With decision C
   option 2 the month stays below 5 USD, so the 5 USD alert signals any overrun.
2. Create the proposed USD 30 monthly cost budget with actual-cost alerts at 80% and 100%.

Owner: Efe. My recommendation is option 1: a USD 30 budget would sit above every existing alert.

**C. Host state and hours.** Choose one:
1. Keep the host running continuously: about 8.3–9.4 USD for November, above the 5 USD alert.
2. Stop it now. From the authorized #161 release (estimated 23 November), run it only
   09:00–21:00 Istanbul on QA days and stop it outside those hours: about 4.8 USD for November,
   with #180 cleaned by 20 November.

Owner: Efe authorizes the stop and the daily window; Emirhan executes. My recommendation is
option 2.

**D. CORS-only origin update (#141).** Run only after #101 confirms the browser-trusted origin (Emirhan and Barkın):

```bash
aws cloudformation create-change-set --region eu-north-1 \
  --stack-name hiretrack-staging-resume-storage \
  --change-set-name origin-<yyyymmdd> --change-set-type UPDATE \
  --use-previous-template --capabilities CAPABILITY_IAM \
  --parameters ParameterKey=FrontendOrigin,ParameterValue=https://<agreed origin>
aws cloudformation describe-change-set --region eu-north-1 \
  --stack-name hiretrack-staging-resume-storage --change-set-name origin-<yyyymmdd> \
  --query 'Changes[].ResourceChange.[Action,LogicalResourceId,Replacement,Scope,Details[].Target.Name]'
```

Execute the change set only if it shows exactly one change:
- `Modify ResumeBucket`, `Replacement: False`, scope `Properties`, target `CorsConfiguration`;
- no change to `ResumeBucketPolicy` or `RuntimeResumeAccessPolicy`.

The template does not change (`--use-previous-template`). The diff is the single parameter value
`https://pending.invalid` → `https://<agreed origin>`. Owners: Efe authorizes; Emirhan executes.

**E. Optional host hardening.** Before the release, disable `sshd` with
`systemctl disable --now sshd` through SSM Session Manager. Access stays through SSM only. This is
defense in depth: port 22 is already unreachable. It can be a #161 runbook step. Owner: Efe
authorizes; Emirhan executes.

**F. Merge #141 and #156 at the deployed heads** (`dce93c8`, `4afa1b6`) without further changes.
Owner: the PM merges after the existing approvals.

The later #144 item 3 steps (TLS origin, #161 release, Compose, Atlas and SecureString handoffs)
are not part of this package. Each one keeps its own authorization.

## 11. Release gates after the #144 checkpoint (21 November 2026)

This section records the #144 release gates after the [Gate 2c go-ahead](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7051103649).
Earlier sections stay as the 18 November record. The section 8 rows for the Atlas allowlist and the
SSM parameters were marked "Blocked" on 18 November; they are now done (Gate 2a/2b below). Times are UTC.

### 11.1 Gate status

| Gate | Scope | Status | Evidence |
|---|---|---|---|
| 1 | #161 release runbook and #205 shared release lock merged to `main` | Done (PM-confirmed) | [PM confirmation](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7051103649) |
| 2a | Atlas IP access list `13.51.244.223/32`; `hiretrack_api_role` / `hiretrack_setup_role` review | Done (PM-confirmed) | [role review](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7047403106) |
| 2b | SecureString parameters `/hiretrack/runtime/api/mongodb-uri:1` and `/hiretrack/runtime/api/jwt-secret:1` (`alias/aws/ssm`) | Done (PM-confirmed); names and versions only | [role review](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7047403106) |
| 2c | Immutable Arm64 `api` and `web` images from one green `main` SHA | **Done 21 November** | 11.2; [#144 record](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7063296970), [provenance](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7063502127) |
| 3 | Host start in a bounded window; Compose plugin; `/opt/hiretrack` sync; `prepare_runtime_indexes --prepare`; `bootstrap_admin` | **Done 21 November** | 11.4; [PM authorization](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7063779354), [Gate 3 completion](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7064692594), [post-Gate 3 cleanup](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7064837931) |
| 4 | Let's Encrypt staging then production certificate; `openssl s_client`; #141 CORS change set | **Gate 4a authorized for 22 November 10:00–14:00 Europe/Istanbul** | [#144 Gate 4a authorization](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7064913335) |

### 11.2 Gate 2c release images

| Item | Value |
|---|---|
| Source | `main` `9813023770e6bcc00445dfa365c38c44e26170d2`; the `CI` workflow on this SHA finished `success` |
| Build | Clean `git archive` of the source SHA; `docker buildx build --platform linux/arm64 --provenance=false --push`, the same flags as `deploy-staging.yml`. The API stage ran under QEMU on an x86-64 workstation |
| `hiretrack-smoke-lsoviwpo/api` | tag = full source SHA, `sha256:26685215d5d929ff81b3d8af75647474fffd58bd012e056962857a63433bf826`, `linux/arm64`, pushed 2026-11-21 13:21:51 |
| `hiretrack-smoke-lsoviwpo/web` | tag = full source SHA, `sha256:189539d496537da026ec37ae4d87d0aa0df100ec51a2ffda9ba0ea038bc4fc79`, `linux/arm64`, pushed 2026-11-21 13:22:43 |
| Repositories | `eu-north-1`, tag mutability `IMMUTABLE` |
| Read-back | `aws ecr describe-images` digests match the local image IDs; `docker image inspect` reports `linux/arm64` for both |
| Base images | `python:3.12-slim@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b`, `node:22.13.0-bookworm-slim@sha256:f5a0871ab03b035c58bdb3007c3d177b001c2145c18e81817b71624dcf7d8bff`, `nginx:stable-alpine@sha256:901e593c95dc85f5a729f5765516321366ef4ac401821431d408897e95287d0a` (multi-platform references) |
| API runtime | `Python 3.12.16`. `pip list --format=freeze` matches all 66 pinned packages of `backend/requirements.lock`; the only extra is `pip==25.0.1`. The lock still includes test tools (runbook section 2) |

The runtime host `i-0fe57c4321877900b` stayed `stopped` during Gate 2c.

### 11.3 Gate 3 authorization request

Requested from the PM (Efe): one bounded window for the Gate 3 steps below, within the decision C
hours (09:00-21:00 Europe/Istanbul). **Proposed window: 22 November 2026, 10:00-13:00
Europe/Istanbul**, or any other window the PM sets. Each step follows
[EC2_RELEASE_RUNBOOK.md](EC2_RELEASE_RUNBOOK.md); nothing here is executed by this record.

| # | Step | Runbook | Stop condition |
|---|---|---|---|
| 1 | Confirm the region and instance against the #156 stack output; start `i-0fe57c4321877900b` | section 9 of this record | Instance or region mismatch |
| 2 | Install Docker Compose `v5.7.1` (`docker-compose-linux-aarch64`, pinned SHA-256) through SSM | 3.1 | Checksum mismatch |
| 3 | Check clock sync (`chronyc tracking`); sync the reviewed `compose*.yaml` and `deploy/staging/` to `/opt/hiretrack`; write `release.env` with the 11.2 digests | 3.2-3.3 | Digest or file mismatch |
| 4 | `python -m app.prepare_runtime_indexes --prepare` from the API image with the setup identity in a separate tmpfs env file, deleted afterwards | 5 | Non-zero exit (see `RUNTIME_INDEX_SETUP.md`) |
| 5 | `bootstrap_admin` | #144 | Non-zero exit |
| 6 | Record the results on #144; stop the host at the end of the window unless Gate 4 is authorized in the same window | section 9 of this record | Window end |

After Gate 3 the PM removes the Atlas `hiretrack_setup` user, as stated on #144. Gate 4 keeps its
own authorization.

### 11.4 Gate 3 execution and post-Gate 3 cleanup (21 November 2026)

Executed under the [PM Gate 3 authorization](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7063779354)
for the 21 November 2026, 17:15–20:15 Europe/Istanbul (14:15–17:15 UTC) window. Full operator and PM
records are on #144 ([Gate 3 completion](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7064692594),
[post-Gate 3 cleanup](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7064837931)). No
secret values are included here.

| Item | Verified outcome |
|---|---|
| Host & window | Region `eu-north-1`, instance `i-0fe57c4321877900b`, Elastic IP `13.51.244.223`. Started `14:15:06 UTC` (`running` `14:15:28 UTC`, SSM `Online` `14:15:30 UTC`); stopped `15:07:19 UTC` (`stopped` verified `15:07:41 UTC`). |
| Docker Compose plugin | `v5.7.1` (`docker-compose-linux-aarch64`), SHA-256 `f2f49f903240895fa764c0dca3a14548b754ad9426f6b609ccaf55ec5a3aa2a5` verified (`OK`). Host Docker engine `25.0.18`. |
| Clock synchronization | `chronyc tracking` synchronized (`169.254.169.123`, stratum 4, offset `< 1 µs`), `NTPSynchronized=yes`. |
| Host files & `release.env` | `compose.staging.yaml`, `compose.https.yaml`, and `deploy/staging/` synced from `9813023` (`core.autocrlf=false`), manifest digest `d61f2771d1ebc77051f14b6059dc0a98a7df35179e37612d086bd62e9375a733`. `release.env` written under `/opt/hiretrack/.release.lock` with the Gate 2c API and web `sha256` digests. |
| Runtime index preparation | `python -m app.prepare_runtime_indexes --prepare` exited `0`; `--check` exited `0` (all five manifest indexes verified on `Cluster0 > hiretrack`). |
| Initial administrator bootstrap | `python -m app.bootstrap_admin` exited `0` (`"Initial administrator created."`) via private interactive SSM session using a `0400` tmpfs file under `/run/hiretrack-setup` (`shred`-removed after each run). |
| Post-Gate 3 Atlas cleanup | PM deleted the temporary `hiretrack_setup` MongoDB Atlas database user on 21 November 2026 (~`15:19 UTC`) after confirming host stop. `internal_users` contains `1` document (the bootstrapped administrator); all other runtime collections contain `0` documents. |
| Next authorized gate | **Gate 4a** (Let's Encrypt staging TLS certificate issuance & runbook section 7 verification) authorized for **22 November 2026, 10:00–14:00 Europe/Istanbul (`07:00–11:00 UTC`)** ([authorization](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7064913335)). |
