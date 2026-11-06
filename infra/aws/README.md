# HireTrack synthetic AWS staging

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
