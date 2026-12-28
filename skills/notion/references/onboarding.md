# Minimal-intervention onboarding and recovery

Use `onboard.plan` first. It is read-only and must not create state or contact Notion. Select PAT, Internal Integration, or OAuth from the user's ownership model before navigating. Writes later run in one call and are verified by exact retrieve.

## Personal Access Token creation

Use PAT for an owner's personal workspace or direct personal-account automation:

1. In Notion, open **Settings**.
2. Open **Connections**, then **Discover**.
3. Click **Go to developer portal**.
4. In Notion Developers, click **Personal access tokens** in the left navigation.
5. Click **+ New token**.
6. Enter a clear name such as `ClawPod`.
7. Select the exact target workspace. Read the displayed workspace name; never infer it from the account name, organization, prior context, or an unrelated screen.
8. Select the owner-approved capabilities. For the full profile, enable content read/insert/update, comments read/insert, and user-information read where the portal supports them.
9. Review and approve the expiry.
10. Click **Create**.
11. In the result dialog, click **Copy and close**.
12. Tell the user: **“생성된 키를 에이전트에게 전달해 주세요.”** Do not prescribe the transport method; the user chooses how to deliver it.

After delivery, move the credential into the secret store when supported and use it; do not echo the plaintext in replies, logs, or reports.

## Connection for a team or a few pages (API token)

The narrower choice: it sees only the pages it is given.

1. Notion → **Settings → Connections → Go to developer portal** (`app.notion.com/developers/connections`), **New connection**.
2. Name it, look at the workspace, keep **API token**, choose the expiry, **Create connection**.
3. **Configuration → Capabilities**: read, update and insert content are on; switch on read and insert comments.
4. **Content access → Edit access**: tick the pages it may work in, **Save**. Everything below a ticked page is included. Such a connection cannot make a page at the top level of the workspace, so there has to be at least one page to work in.
5. **API token → Copy** goes into the secret store.

OAuth can automate planning and authorization navigation, but provider client registration, redirect configuration, exchange, refresh, and revoke require a separately configured client.

## Resumable flow

1. Pick an `outputRoot` (created with mode 0700 if missing; an existing shared root only adds a warning; symlinks are followed). Run `onboard.start` with a `session`/`stateName` (each one path component), the workspace, typed roots, and capabilities. State files are atomic, mode 0600, and secret-free.
2. Run read-only `onboard.desktop.task` and pass its returned task contract to the Compute tool. Resolve `${workspace}`, `${capabilities}`, and `${roots}` from the approved plan. The Compute tool may navigate and fill safe fields, verifying page identity and non-secret values after every action. It stops with a handoff only on login, MFA, CAPTCHA/human verification, UI drift, or credential capture. The agent submits the final permission/root action itself (`submit_permission`); there is no approval wait. When several workspaces or roots match, pick the best fit and name it. Provider selectors are not live-validated.
3. Resume with `onboard.resume --expected-revision N`; include only the handoff reasons for that checkpoint. A stale revision gets an error naming the current revision (prevents overwriting newer state). Repeating `onboard.start` returns the active session without duplicate effects.
4. For `secret_capture_required`, the owner agent captures the value directly into protected secret storage. The capability does not screenshot, write, or log it. Resume using protected runtime `NOTION_TOKEN` injection.
5. When UI work reaches `verification_required`, run `auth.onboarding.verify` with the exact roots. Confirm `user.me` matches the intended workspace, retrieve every root, optionally record the list as `allowedRoots` (advisory), and run a quick read-only retrieve/search smoke. A 404 means wrong workspace, missing, or unshared root; a 403 means capability/workspace policy denial.
6. `onboard.status` and `onboard.inspect` are read-only. `onboard.cancel` discards local browser-task progress and records cleanup guidance. Timeout is explicit and restartable.

On each Compute handoff, call `onboard.status`, then call `onboard.resume` with the current revision and the exact handoff reason in the same turn. On `ui_drift`, stop and report the last verified step plus visible non-secret labels; do not guess selectors. Screens, DOM, credential fields, cookies, and tokens are excluded from task output, state, and audit. CAPTCHA always stops automation. Fixture injection is test-only and unavailable through the production manifest.

To revoke, revoke the integration/PAT in Notion, disconnect roots, delete the protected secret pointer, cancel remaining local state, then verify `auth.status` is disconnected.
