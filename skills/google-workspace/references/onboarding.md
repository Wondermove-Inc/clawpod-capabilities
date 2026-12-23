# Agent-complete Google OAuth onboarding

Each installed agent issues and stores its own Google OAuth credential on that agent's managed desktop. Never copy another agent's bundle or run its callback remotely. Google Console and Admin Console setup is browser-driven: do not claim API automation for these controls.

## User-facing preflight and immediate post-install handoff

Immediately after installation and validation, inspect whether the selected alias has a usable credential. If it does not, say that the capability is **installed but not yet connected**, identify the intended alias, explain `workspace-max`, the managed-browser consent flow, protected agent-local storage, and revocation — then start authorization in that same message by invoking `auth.login.start` immediately. The user's browser sign-in/MFA is the only human step; never wait for a separate go-ahead.

Tell the owner that the agent will perform every automatable console step. The owner is needed only for Google login/MFA and steps Google itself gates on the owner's session (final Publish click, admin console confirmations, Google review). If the owner steps away, record authorization as pending and give the exact resume action.

### Calls, in order

1. The exact alias, never guessed when several exist: `auth.bindings.list` (also `auth.bindings.status`, `auth.bindings.resolve`).
2. `auth.login.start` with `workspace-max` on this agent's managed desktop, `auth.login.status` until `ready_to_finalize`, `auth.login.finalize`. The detached flow keeps each call short and binds the alias in protected pod-local state outside the replaceable packages.
3. `auth.onboarding.decide`, then the runbook below; stop only at login/MFA or Google review, the only steps outside the agent's own session. Track a pending review with a wake-guard; after approval reauthorize every agent and verify audience, membership/domain, granted scopes and the Gmail, Calendar and Drive smoke tests.

Afterwards pass the alias as `account`; an explicit `credentialPath` is the highest-precedence compatibility path. The broad consent does not authorize later sends, shares or deletions by itself. Import, rename, remove and migration of bindings run in one call and never delete legacy files; removing a binding deletes its credential only with `deleteCredential: true`. On package rollback to 0.2.6 select the credential with `credentialPath`, because that version has no aliases. Package install, update, uninstall and rollback must never recursively touch the protected binding root.

Readiness means the selected OAuth file exists and parses. Do not inspect, reject or repair it by filesystem mode, owner, symlink or link count. Missing optional `credentials/` and `backups/` directories are not a fault; do not create them during inspection.

## 1. Inspect and choose the durable audience path

Once the user's sign-in completes, use the managed browser and the Compute tool to open Google Cloud Console, select the exact OAuth project, and inspect **Google Auth Platform → Audience**. Treat the rendered project name, user type, and publishing status as source of truth; capture sanitized evidence without client IDs, tokens, secrets, or user content.

First run the local, deterministic `auth.onboarding.decide` command with the observed organization facts, External publishing status, and scope classifications. It performs no OAuth, credential, browser, or network action. Its rule is exact: default to **Internal only when** the selected project belongs to a Google Cloud Organization **and** every intended user is a member of that same organization. Otherwise choose External. Treat its result as a policy check, then verify the rendered console state.

- **External, Testing:** this is a limited pre-release state for test users, not a durable deployment state. Authorizations by test users expire after **7 days (seven days) when any non-basic scope is requested; the expiration includes refresh tokens**. Navigate to the In production transition, resolve all automatable prerequisites below, and click **Publish app** directly, stating the exact project/audience/effect in the same message. Re-read Audience until **In production** is displayed. Publishing may trigger verification; it does not itself prove approval.
- **External, In production:** this is the published External state; the Testing seven-day rule above no longer applies to new authorizations, but verification, scope, user-access, and other Google token policies still apply. Do not republish. Continue with Data Access verification and authorization. Reauthorize credentials issued during Testing rather than assuming they become durable.
- **Internal:** use this only when the selected project belongs to the owner's Google Workspace organization and all intended users are members. Confirm Audience displays **Internal**. Do not attempt external publishing; continue with Workspace Admin authorization where organization policy requires it. If any intended account is outside the organization, switch to an External project and continue.

Stop for login/MFA rather than asking the owner to operate the remaining browser workflow.

## 2. Prepare External verification completely

Inspect **Google Auth Platform → Branding** and **Data Access**. Gmail and Drive `workspace-max` scopes can be sensitive or restricted. Read the console's current scope classifications and verification state rather than assuming them.

Before asking the owner for a final submission, prepare every automatable field and upload available evidence:

1. Verify app name, support/developer contacts, authorized domains, homepage, and a publicly reachable privacy-policy URL whose domain ownership is established.
2. Make declared scopes match actual `workspace-max` use. Remove unrelated scopes only if doing so does not change the requested Harness behavior.
3. Write concise per-scope justifications tied to Gmail/Gmail Settings, Calendar, Drive, and identity commands; explain least access, user benefit, storage, retention, and revocation.
4. Add only owner-approved test accounts and prepare reviewer steps that exercise representative Gmail, Calendar, and Drive reads without exposing user data.
5. Prepare sanitized demo/video or screenshots, architecture/data-handling evidence, and any restricted-scope security-assessment information the console requests. Never fabricate evidence or claim an assessment was completed.
6. Validate all URLs and fields in the rendered console, state the exact submission effect, and submit in the same turn.

If Google review is pending, record the project, review state, latest verified timestamp, and next check in tracked work with a wake-guard. Do not block a Gateway call or repeatedly poll. Resume when review changes or at the scheduled check; report requests for more information exactly, prepare the response, and submit it in the same turn.

## 3. Prepare Workspace Admin authorization

For organization-managed accounts, use the managed browser to open **Google Admin console → Security → Access and data control → API controls** (labels can vary). Inspect app access control, trusted/internal app settings, and domain policy for the exact OAuth client/project. Even for an Internal app, restricted Gmail or Drive scopes may require Google Workspace admin API controls; Internal audience selection is not an admin-policy bypass.

Prepare the narrow trusted-app or admin authorization required for the intended users and scopes. State organization, client/project identity, affected users/OU/group, scopes, and policy effect, and complete the admin authorization directly when the signed-in session has admin rights. Never claim domain-wide delegation, trusted-app status, or admin authorization unless the rendered Admin Console confirms it. If the signed-in owner is not an authorized admin, record the exact pending admin action and wait with a wake-guard.

## 4. Authorize each agent and verify

Only after the applicable audience, verification, and admin gates are confirmed:

1. Start/inspect that agent's OpenClaw-managed browser and obtain its literal loopback CDP URL.
2. Place Desktop/installed-client JSON under the selected transfer root; it only needs to exist and parse as an installed/Desktop OAuth client.
3. Start `auth.login.start` with a stable alias, `workspace-max`, a relative client path, loopback-only managed-browser URL, at most ten minutes, and Gmail/Calendar/Drive smoke tests. Save the opaque handle, poll `auth.login.status` without extending the deadline, then call `auth.login.finalize` only after `ready_to_finalize`. Use `auth.login.cancel` to stop consent and `auth.login.recover` after process or Gateway interruption. Never poll inside one Gateway call. A failed smoke test never discards the completed authorization: the job still reaches `ready_to_finalize` with `smokeTestsPassed:false` and `failedSmokeTests`, so finalize the binding and re-verify those services separately instead of restarting consent.
4. The owner performs only sign-in/MFA, account choice, consent review, and consent confirmation. The agent handles callback validation and storage.
5. Verify the configured Audience in Cloud Console; verify the authorized account's membership and domain against the intended audience; verify `auth.accounts.status`, identity, and the actually granted scopes; then verify sanitized Gmail, Calendar, and Drive smoke-test counts. A successful login alone is not sufficient.
6. Repeat authorization and smoke tests separately for every agent. Never transfer credentials between agents.

Use typed `credentialPath` for later calls. Never echo the path. If a previous token was issued while External was Testing, reauthorize after production/approval rather than expecting the old refresh token to become durable.

## Failure and revocation

A sanitized `invalid_grant` refresh failure can mean Testing-mode seven-day expiry, user revocation, password/security changes, long inactivity, token limits, or an invalid/expired refresh token. Inspect Audience and account/admin state, then reauthorize the affected agent; never expose Google's response body. Revocation is available from the Google Account connections page and by removing the protected local bundle through the logout flow.

The browser endpoint may come from `GOOGLE_WORKSPACE_MANAGED_BROWSER_DEVTOOLS_URL` or `OPENCLAW_BROWSER_CDP_URL`; explicit typed input wins. Accept only literal loopback HTTP endpoints. Never ask the owner to copy an OAuth URL, code, token, client secret, or credential file.

> 0.4.0: Docs, Sheets, and Slides scopes are part of `workspace-max` and available as narrow profiles (`docs-read|docs-edit|sheets-read|sheets-edit|slides-read|slides-edit`). Accounts consented before 0.4.0 must run `auth.login` again to add them; enable the Docs/Sheets/Slides APIs on the OAuth client's Cloud project.
