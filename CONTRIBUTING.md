# Contributing to HireTrack

Start with an Issue or explicitly tracked task, its owner, requirement, acceptance criteria and blockers. Coordinate scope with the owner and preserve existing work. Use synthetic data in examples and tests.

## GitHub Flow

The team has approved GitHub Flow. Begin from verified current `main` on a short-lived `feature/<issue>-<slug>`, `fix/<issue>-<slug>` or `docs/<issue>-<slug>` branch. Do not migrate or delete existing branches without approval. Use concise imperative commit messages; a type prefix such as `docs:` or `fix:` is recommended.

Open a focused pull request linking its task and requirement, describe impact and actual checks, and request an independent human review. Resolve review feedback and disclose failed or unavailable checks. A human authorizes merging; a merge alone is not acceptance.

## Versioning and release approach

HireTrack uses a four-tier versioning model across releases, API contracts, container artifacts, and persisted domain schemas:

1. **Milestone and release versioning (Semantic Versioning Git tags):**
   - Annotated Git tags follow `v<MAJOR>.<MINOR>.<PATCH>` (with `-rc<N>` pre-release suffixes for staging release candidates):
     - `v0.1.0` — Phase 2 authenticated vertical-slice baseline (milestone baseline; untagged).
     - `v0.2.0-rc1` — Gate 2c / Gate 3 verified staging release candidate (tagged; immutable Arm64 ECR images, AWS CloudFormation storage/runtime-host stacks `#141`/`#156`, EC2 release composition `#161`, and live Atlas index/admin bootstrap completion `#144`).
     - `v1.0.0` — Planned final frozen course deliverable release (`#77`).
2. **API contract versioning:**
   - All HTTP endpoints are versioned under the `/v1` URI path prefix and governed by [`api/openapi.yaml`](api/openapi.yaml) (`info.version: 0.3.0-week-5-draft`), alongside the FastAPI application version in [`backend/app/main.py`](backend/app/main.py) (`0.1.0`) and frontend package metadata in [`frontend/package.json`](frontend/package.json) (`0.1.0`); final version-string alignment is tracked with the release freeze (`#77`).
3. **Container and deployment artifact versioning:**
   - Staging releases never deploy mutable tags such as `:latest`. Backend (`api`) and frontend (`web`) Arm64 images are built from a clean `git archive` of a CI-passing `main` commit, tagged with the full 40-character Git SHA in immutable Amazon ECR repositories, and referenced by `@sha256:<64-hex>` manifest digest in `release.env` ([`docs/operations/EC2_RELEASE_RUNBOOK.md`](docs/operations/EC2_RELEASE_RUNBOOK.md), [`.github/workflows/deploy-staging.yml`](.github/workflows/deploy-staging.yml)).
   - AWS SSM Parameter Store secrets are read exclusively by pinned `name:version` selectors (`deploy/staging/secrets.ref.example`, `deploy/staging/worker-secrets.ref.example`).
4. **Dependency and domain schema versioning:**
   - Python 3.12 backend dependencies are pinned with SHA-256 hashes in [`backend/requirements.lock`](backend/requirements.lock) (`pip install --require-hashes -r requirements.lock`); frontend dependencies are locked in [`frontend/pnpm-lock.yaml`](frontend/pnpm-lock.yaml) (`pnpm install --frozen-lockfile`).
   - Application state transitions enforce atomic expected-state preconditions, submitted interview scorecards create immutable versioned records, and AI assessments record explicit `model_version`, `prompt_version`, and `schema_version` metadata.

## Completion

- Meet the agreed acceptance criteria and update relevant documentation and API contracts.
- Run proportionate tests, including negative authorization and privacy cases where relevant; report commands and results honestly.
- Review security, dependency, data and deployment impacts, and identify remaining limitations.
- Have a person review and test AI-assisted changes, including correctness, privacy and generated content. Do not submit sensitive prompts or candidate data.
- Record review and acceptance evidence in the Issue and appropriate weekly report when authorized. Coordinate shared decisions with the responsible owners; see [decisions](docs/decisions.md) when available.
