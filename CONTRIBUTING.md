# Contributing to HireTrack

Start with an Issue or explicitly tracked task, its owner, requirement, acceptance criteria and blockers. Coordinate scope with the owner and preserve existing work. Use synthetic data in examples and tests.

## GitHub Flow

The team has approved GitHub Flow. Begin from verified current `main` on a short-lived `feature/<issue>-<slug>`, `fix/<issue>-<slug>` or `docs/<issue>-<slug>` branch. Do not migrate or delete existing branches without approval. Use concise imperative commit messages; a type prefix such as `docs:` or `fix:` is recommended.

Open a focused pull request linking its task and requirement, describe impact and actual checks, and request an independent human review. Resolve review feedback and disclose failed or unavailable checks. A human authorizes merging; a merge alone is not acceptance.

## Completion

- Meet the agreed acceptance criteria and update relevant documentation and API contracts.
- Run proportionate tests, including negative authorization and privacy cases where relevant; report commands and results honestly.
- Review security, dependency, data and deployment impacts, and identify remaining limitations.
- Have a person review and test AI-assisted changes, including correctness, privacy and generated content. Do not submit sensitive prompts or candidate data.
- Record review and acceptance evidence in the Issue and appropriate weekly report when authorized. Coordinate shared decisions with the responsible owners; see [decisions](docs/decisions.md) when available.
