# SonarQube analysis and mitigation

Course testing deliverable [#76](https://github.com/bufubro-1/HireTrack/issues/76), quality tracking [#103](https://github.com/bufubro-1/HireTrack/issues/103). Scanned source `d4566d300a6f09a7aec7e6b33749ea550c5363f2` at **00:28 Europe/Istanbul on 24 November 2026**.

## Executed analysis

- Local SonarQube Community Build **26.11.0.134175** and SonarScanner CLI **8.5.0.16571**. The scanner read a mounted checkout and submitted the result to the local server.
- The scanner indexed **76 files** in `backend/app` and `frontend/src`, excluding Python caches and frontend test/spec files. The scanner analyzed Python with its default 3.10–3.14 compatibility range. Deployment files, dependencies and the test suites are outside this scan.
- Scanner exit **0**, compute task **SUCCESS**. The [sanitized API export](sonar-evidence.json) records the image digests, scope, counts, issue location and gate response.
- The [PM tool decision](https://github.com/bufubro-1/HireTrack/issues/103#issuecomment-7015114970) requires SonarQube. See [SonarScanner CLI documentation](https://docs.sonarsource.com/sonarqube-community-build/analyzing-source-code/scanners/sonarscanner) for scanner usage.

| Metric | Scan result |
|---|---:|
| Non-comment lines of code | 10,825 |
| Bugs | 0 |
| Vulnerabilities | 1 |
| Security hotspots | 0 |
| Code smells | 4 |
| Duplicated lines density | 3.9% |
| Quality gate API status | OK |

The first local baseline's quality gate returned an empty conditions list. The blocker finding remains open. Runtime code coverage is recorded separately in the [coverage report](../coverage/CODE_COVERAGE.md). The scanner's text/secret sensor analyzed the identified source files. Its scope excludes repository history and other folders.

## Blocker review and mitigation

| Rule and location | Source review and proposed mitigation |
|---|---|
| `python:S6437`, BLOCKER security impact. [`backend/app/recruitment.py:102`](../../../backend/app/recruitment.py#L102). | SonarQube flagged the static bcrypt dummy digest passed to `checkpw`. The login path uses it when an active account is missing or a stored digest is malformed. The dummy path keeps verification work comparable. The success path requires an active account and its stored hash, and the exception path forces validation failure. Review found no account credential associated with the dummy digest. |

**Proposed implementation:** Generate a dummy bcrypt digest once at process startup using cryptographically random input and the approved work factor. Discard the random input and retain the digest in memory. Reuse the same digest for the missing-account and malformed-hash branches so the path continues to perform comparable bcrypt work. Review startup cost and observable behavior across failed login paths.

**Evidence for closure:** After authorization and review, verify valid login and rejection of unknown, inactive, wrong-password and malformed-hash cases with equivalent public responses. Compare timing distributions with synthetic accounts, then rescan the same scope. The authentication owner and the #103 quality owner should record the disposition and evidence. The current scan records the finding and mitigation proposal.

**Existing behavior check:** On the same revision, the focused Windows
authentication and recruitment selection passed 13 tests with one existing
deprecation warning. This check establishes the exercised current behavior.
The proposed replacement still requires implementation and timing verification.

```powershell
python -m pytest tests/requirements/test_nfr03_authentication.py tests/test_recruitment_read.py -q -ra --tb=line -p no:cacheprovider
```
