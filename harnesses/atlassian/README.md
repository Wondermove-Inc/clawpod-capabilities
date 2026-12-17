# Atlassian CLI Harness

Dependency-free typed Jira and Confluence commands, one-call mutations (optional `--dry-run` preview), and agent-local OAuth 3LO.

## Asynchronous OAuth onboarding

The preferred Gateway-safe flow is `auth.oauth.start`. It validates inputs, creates a private job, starts a detached worker, and returns immediately with only a random job ID and relative status path. The worker runs for `workerTimeout` seconds (default 300, any positive value).

```sh
./atlassian.py auth.oauth.start \
  --transfer-root /private/root --client-path oauth-client.json \
  --output-path token.json --sites-output-path sites.json \
  --site-alias example --resource-url https://example.atlassian.net \
  --managed-browser-devtools-url http://127.0.0.1:9222

./atlassian.py auth.oauth.job.status \
  --transfer-root /private/root --job-id JOB_ID
```

Status is one of `pending-login`, `pending-consent`, `completed`, or `failed`. Status documents never contain authorization URLs, codes, client credentials, tokens, cookies, or callback state.

The worker opens the managed Chromium endpoint. It observes login and MFA pages but never types into them. After the user finishes account login, it selects the requested site when needed and presses Accept. Requested scopes the consent page does not visibly show are reported as `warnings`, never a refusal. It then validates the loopback callback state and picks a single cloud resource. Duplicate accessible-resource rows with the same cloud ID are coalesced and their scopes unioned. Distinct cloud IDs need an explicit `resourceId`.

Site approval is based only on a uniquely selected/displayed site marker, never
generic body text or hidden options. If none is selected, the driver opens a
native or Atlaskit selector, chooses one exact hostname match, waits for the UI
to settle, and re-reads the selected marker before accepting. Missing,
unsettled, or multiple matches fail closed.

Atlassian abbreviates scope codes in consent UI. The CDP driver maps the live
client scope set to the observed tokens `me`, `jira-user`, `jira-work`,
`confluence-content.all`, `confluence-space.summary`, `confluence`,
`confluence-content`, `confluence-file`, and `spaces` (`offline_access` is not
rendered). An unmapped scope or absent token is only a warning; Atlassian
decides the grant.

The loopback fake-provider seam is unavailable through Harness arguments. It
requires both the unmistakable process-level `ATLASSIAN_INTERNAL_TEST_MODE=1`
flag and a private mode-0600 config path under `transferRoot`; the worker also
rejects non-loopback provider origins. Residual risk: a process owner who can
set both environment values can opt a worker into synthetic consent, so these
variables must never be present in a production Gateway environment.

Token and site files are atomically written mode 0600. Jira and Confluence smoke reads run first; a failed read, a missing refresh token, an unreadable `/me`, or a missing recommended scope (`offline_access`, `read:me`, `read:space:confluence`) is a warning and the credential is still saved. Temporary job configuration and resource diagnostics are removed. The legacy bounded blocking `auth.oauth.login`, credential `auth.oauth.status`, and all existing commands remain available.

### Limits

Atlassian may change consent-page markup or wording. The driver stops when it cannot find exactly one site option or Accept button, because it cannot click what is not there. The OAuth callback must be `http://127.0.0.1:PORT/...` or `http://localhost:PORT/...` (any path) so this machine can receive it; a non-loopback DevTools endpoint only warns. OAuth paths may be relative to `transferRoot` or absolute; loose file or folder permissions only warn.

## No local gates (0.3.10)

Mutations and `auth.oauth.refresh` run in one call; `--dry-run` is an optional preview and `--confirm` is accepted but ignored. Attachments upload from any readable path with no harness size cap (Atlassian enforces its own). Timeouts, retries, `--max-pages`, `--max-items`, and batch length have no upper caps; `--all-pages` fetches every page unless you set a cap. A failed batch item never skips the rest. Loose permissions on site, credential, and OAuth files and plain-HTTP site URLs are `warnings` in the output envelope, not refusals.

Per-run Gateway credential contract: select owner-authorized pointers and pass the identical `secretRefs` environment-name map to prepare and run. Expected environment: `ATLASSIAN_EMAIL and ATLASSIAN_API_TOKEN for direct basic/PAT only`. The shared Harness stores no pointer/provider binding and returns `auth_missing` when a required direct credential is unavailable.

## Output bounds (0.3.5)

Response data is masked for secrets (sensitive keys, `Basic`/`Bearer` values) but **never truncated** — Confluence page bodies, Jira descriptions, and comments round-trip at full length, on both single requests and `--all-pages` pagination (which previously skipped masking entirely). Only error/diagnostic messages remain bounded at 512 characters. Before 0.3.5 every string field in every response was silently cut at 512 characters.
