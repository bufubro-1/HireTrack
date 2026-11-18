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

This gap is recorded on #144 for PM disposition. Do not rely on this record for acceptance until the
PM records that disposition. This record documents what was executed. It does not establish that
the execution was authorized as #144 requires.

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

The smoke resources were not changed, replaced or deleted. Their cleanup is **untracked**: no Issue
or PR covers it yet. #170 covers synthetic MongoDB records and S3 object versions, not this
infrastructure. A future cleanup item should include the open `launch-wizard-1` security group.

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
| Add `13.51.244.223/32` to the Atlas IP access list | Efe | **Blocked.** Waits for the PM disposition on #144 and then the separate approval for this Atlas change. Use Atlas project network access, not the runtime host. | Every database call from the host |
| Create the SecureString parameters `/hiretrack/runtime/api/mongodb-uri` and `/hiretrack/runtime/api/jwt-secret` (AWS-managed `aws/ssm` key) and report only names and versions | Efe stores values; Emirhan supplied the names | **Blocked.** Waits for the PM disposition on #144 and then the separate approval for creating runtime secrets. Then run `ssm put-parameter --type SecureString` from an authorized operator identity, never from the runtime role. | #161 step 4 |
| Pre-execution authorization gap: no linked contemporaneous approval of the change-set IDs, source SHAs and the temporary `FrontendOrigin` | PM (Efe), disposition; Emirhan, records it on #144 | PM disposition on #144. If a retrievable approval exists, link it in the header. Otherwise keep it `UNVERIFIED`. | Acceptance reliance on this record |
| Install the Docker Compose plugin on the host | Emirhan | Pinned, checksum-verified install in step 3 of the #161 runbook (`c731085`). It is not done through user data, because changing #156 user data would replace the instance. Separately approved, after the #144 disposition. | #161 release start (step 6) |
| Replace the `FrontendOrigin` placeholder | Emirhan, Barkin (#101) | Reviewed #141 stack update after browser-trusted HTTPS works | Browser resume upload |
| Scoped `ses:SendEmail` for the runtime role | Emirhan | #90 policy PR (separate) | #90, #106 live checks |
| Smoke-resource cleanup, including the open `launch-wizard-1` security group | Emirhan | **Untracked.** Open a dedicated Issue with its own approval. #170 does not cover it. | Cost and hygiene only |
| Merge #141 and #156 with the deployed source unchanged | PR authors, PM | Review and merge | Source/stack consistency |

## 9. Rollback and stop

- **Stop compute:** run `aws ec2 stop-instances --instance-ids i-0fe57c4321877900b`. The Elastic IP
  stays allocated, so the Atlas allowlist entry stays valid.
- **Remove a stack:** first disable termination protection, then delete the stack. Each step needs
  separate approval. The resume bucket and its data are retained (`DeletionPolicy: Retain`) and need
  their own decision. Deleting the runtime-host stack releases the Elastic IP, which invalidates the
  Atlas allowlist entry.
- This record authorizes no further change.
