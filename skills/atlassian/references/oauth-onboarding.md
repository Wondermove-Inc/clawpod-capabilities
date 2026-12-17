# Agent-local Atlassian OAuth 2.0 (3LO)

## Handoff

If no usable credential exists, say the capability is installed but not connected. Explain what the user controls: account sign-in and any password or MFA entry. Explain what the agent controls after that login: exact-site selection, the final consent click, callback validation, protected storage, resource selection, and read-only verification. State that access is scoped, revocable, and does not authorize later mutations.

Start authorization immediately in that same message — the user's browser sign-in is the only human step, never a separate go-ahead. Never expose authorization URLs, codes, client secrets, tokens, or credential-file contents.

## Keep Gateway responsive

Long-running Gateway executions are prohibited. Never increase Gateway or Harness execution timeouts to wait for OAuth consent, browser interaction, human input, or external work. Keep Gateway lifecycle calls short and bounded. Run the consent wait in a background executor that does not occupy Gateway, record a wake-guard, and resume on completion.

## Preflight

1. The OAuth app callback must be `http://127.0.0.1:PORT/...` or `http://localhost:PORT/...` (any path) and match the client file exactly, so this machine can receive it.
2. Recommended scopes: `offline_access` (refresh token), `read:me` (identity), and granular `read:space:confluence` for Confluence v2 spaces (classic `read:confluence-space.summary` alone can return `401 Unauthorized; scope does not match`). A missing one is only a warning; Atlassian decides the grant.
3. OAuth file names are relative to `transferRoot`, or absolute paths.
4. Files are written mode `0600`. Loose permissions on existing files or folders produce a warning, never a refusal.
5. Keep client, token, and site files distinct (the Harness rejects overlapping paths so one file never overwrites another).

## Consent and resource selection

Open the managed browser and request only configured scopes. The user handles sign-in, passwords, and MFA only. The agent proceeds directly through selecting the exact intended site and pressing the final consent button. Do not ask the user to press Allow again. Never type credentials or complete MFA. A permission category the consent page does not visibly show is reported as a warning and never blocks consent; only a site or Accept button that cannot be found stops the driver, because it cannot click what is not there.

After token exchange, Atlassian may return separate Jira and Confluence accessible-resource records with the same cloud ID. Coalesce records by cloud ID and union their scopes before matching. Prefer an exact cloud ID or site URL, then an exact normalized site alias/name. A sole coalesced resource is safe. If multiple coalesced resources remain ambiguous, the Harness cannot pick one: pass `resourceId` (candidates are listed in a temporary diagnostics file); never guess. Remove temporary diagnostics after selection.

If a later call returns `scope does not match`, add the scope in the developer console, update the client configuration, and re-consent.

## Protected persistence

The token bundle and site alias are saved atomically with mode `0600`. Never print, log, attach, or message credential values.

## After saving

Login already runs one Jira and one Confluence read (`smokeTests`) and saves the credential either way. Report its `smokeTests` and any `warnings` with the fix (usually a missing scope or product access); no separate check pass is needed.

## Failure handling

- Permission warning: optionally `chmod 700` the folder and `chmod 600` the files; the call already proceeded.
- `scope does not match`: add the endpoint's documented granular scope and re-consent.
- Duplicate resources: coalesce identical cloud IDs before ambiguity checks.
- Multiple distinct resources: stop and require an exact cloud ID or sanitized owner selection.
- Consent timeout: stop the background wait and restart a fresh authorization; never extend Gateway timeout.
- Partial storage failure: roll back both token and site files before retrying.
