# Handoff: Atlas/SSM review of Efe's #144/#161 staging handoff

Date: 2026-11-20. Mode: read-only review. Nothing was written to SSM, Atlas, GitHub or the repository.

## Scope

Efe sent the staging inputs for #144/#161: the Atlas IP access list, the custom roles and users, and the values for two SSM SecureString parameters (`/hiretrack/runtime/api/mongodb-uri` and `/hiretrack/runtime/api/jwt-secret`, eu-north-1). Emirhan must create these parameters with his authorized operator identity, not with the runtime role.

## Findings

1. **BLOCKING: the secrets were exposed.** The MongoDB connection string, including its password, and the JWT secret were sent in plaintext chat. Treat both values as compromised. The database password is also weak and guessable. The Atlas IP allowlist is not enough protection on its own.
2. **BLOCKING: the URI user does not match the role list.** The connection string authenticates as `hiretrack_app`. The runtime role (`hiretrack_api_role`) is listed under the user `hiretrack_api`. Either the URI names the wrong user, or `hiretrack_app` is another user whose privileges are unknown.
3. **OK: `hiretrack_api_role` matches the code.** A static check of `backend/app` (worker excluded) found no delete, aggregate or drop calls. `ai_assessments` is only read (`find_one`). The `listIndexes` scope matches the four collections in `docs/operations/RUNTIME_INDEX_SETUP.md`. `job_requisitions` needs no index. The server runs TTL cleanup, so the role needs no `remove`.
4. **OK: `hiretrack_setup_role` matches the code.** It has `listIndexes`, `createIndex` and `createCollection` (for the TTL collection) on the indexed collections, plus `find` and `insert` on `internal_users`. The plan to drop `insert` after bootstrap is correct.
5. **OK: the URI has no database name.** `backend/app/config.py` defaults `mongodb_database` to `"hiretrack"`.

## Not verified (UNVERIFIED)

- The live Atlas roles, users and IP access list (static review of Efe's description only).
- The current SSM state.
- That `bootstrap_admin` needs only `insert` on `internal_users`. Its write operations were not checked line by line.

## Open questions for Efe

1. Rotate the Atlas runtime user's password to a strong random value, and send the new connection string over a secure channel, not in chat.
2. Confirm which Atlas user the runtime URI must use (`hiretrack_api` or `hiretrack_app`), and what privileges `hiretrack_app` has if it exists.
3. Confirm that Emirhan generates the JWT secret locally, so the shared value is never used.

## Next exact step

1. Efe rotates the password and confirms the user (questions 1 and 2).
2. Emirhan generates the JWT secret locally: `python3 -c 'import secrets; print(secrets.token_hex(32))'`.
3. Emirhan creates both parameters with his operator identity (Standard tier, SecureString, `alias/aws/ssm`, single-line values).
4. Emirhan posts only the parameter names and their pinned versions to #144 (for example `/hiretrack/runtime/api/mongodb-uri:1`). He posts no values.
