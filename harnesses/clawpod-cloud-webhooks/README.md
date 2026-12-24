# ClawPod Cloud Webhooks

Version 0.2.12 only updates the pointer to the `preview-link` skill. 0.2.11 removed local refusals: mutations run in one call (`--approve`, `--effect-digest`, and `--idempotency-key` are optional; a stale digest, unknown fields, a payload/target tenant mismatch, `in`/`not_in`/`gt`/`lt`/`gte`/`lte` operators, `message_template`, agent targets without destination evidence, and oversized test bodies only produce `warnings`), onboarding no longer needs `--approve-login` and continues with a `permission_unverified` warning or an unlisted requested tenant, HTTP base URLs and `--insecure-skip-tls-verify` alone proceed with a warning, and the timeout/retry/response/plan-size/step-count caps are gone. Version 0.2.9 adds `lifecycle.execute`, a plan command for full lifecycle workflows without per-command relogin. It logs in exactly once and reuses one in-memory CookieJar. No cookie or session is persisted. Each mutation is read back once; a mismatch, failed readback, missing secret acknowledgement, or unproven event delivery is returned as `verified: false` plus `warnings` and never fails the command or stops a lifecycle plan (checks are advisory). Safe scalar references use `$steps.<name>.readback.id`; arbitrary evaluation is not supported. Execution stops on the first real request error and reports redacted completed work, uncertain state, and only resources created by this plan as cleanup-required. Cleanup is a separate plan.

Rule payload evidence uses numeric `source_id`, `playbook_id`, and `target_room_ids` values. Playbook activation remains unsupported.

CLI-Anything harness for ClawPod Cloud Webhooks portal/API operations through a real HTTP client.

## Safety contract

- Never prints authorization, cookies, URL tokens, signing secrets, provider signatures, or sensitive header values.
- The agent proactively asks for the base URL and non-secret account identifier/prerequisite. It never asks for or accepts a plaintext password/token in chat, searches protected secret pointers first, and stores newly supplied credentials through protected secret input/storage.
- `auth onboard` performs the complete non-mutating sequence: protected credential injection, RSA-OAEP login, legacy or current identity and tenant discovery, tenant selection (or typed ambiguity when several tenants exist and none was named), tenant-admin or Webhook Manager policy readback with legacy permission fallback (missing permission is a `permission_unverified` warning; the portal decides per call), and process-memory-only session readback.
- Authenticated commands read `CLAWPOD_CLOUD_EMAIL` and `CLAWPOD_CLOUD_PASSWORD` only from protected process environment injection. The user is never asked to configure environment variables or run commands.
- Warns (does not refuse) when a local test body exceeds the 1,048,576-byte inbound cap.
- Mutations run in one call. An idempotency key is generated when omitted; an `--effect-digest` from `mutation-preview` is optional and a mismatch is only a warning.
- Source, Playbook, and Rule creates and full-object updates read back typed fields; deletes read back exact-item absence. Readback problems are warnings (`verified: false`), not failures.
- Source/Rule enable/disable and Rule reorder use full-object update/readback. Playbook activation is unsupported because authoritative item readback exposes no activation field. Source rotate/regenerate use the evidenced action routes and redact returned secrets.
- Warns about `in`, `not_in`, `gt`, `lt`, `gte`, `lte`, `message_template`, unknown fields, tenant mismatches, and agent targets without destination-evidence requirements; the request is still sent and the portal decides.
- `event-verify` reports a non-empty Event `error_message` as not delivered (`verification.ok: false`, warning) and exits 0. `audit-config` findings are advisory warnings.
- Rotation/regeneration warnings state that prior credentials may remain valid.

## Install and use

```bash
pip install -e .
cli-anything-clawpod-cloud-webhooks --json system version
cli-anything-clawpod-cloud-webhooks --base-url https://portal.example --json source list --tenant-id TENANT
```

TLS verification is strict by default; an HTTP base URL works with a warning. For an internal CA, prefer `--ca-cert /path/to/ca.pem`; the readable regular PEM is used only to construct this process's client SSL context and is never copied, persisted, or emitted. `--insecure-skip-tls-verify` alone disables certificate verification and adds a warning (`--i-understand-insecure-tls-risk` is still accepted but no longer required); it cannot be combined with `--ca-cert`.

`system version` and `auth contract` require no authentication. Every portal read or mutation fails clearly unless protected credential environment injection is present. Portal resources use the verified `/api/proxy/auth/*` and `/api/proxy/webhook-*` paths; auth setup uses `/api/auth/public-key`, `/api/auth/login`, `/api/auth/refresh`, and `/api/auth/logout`.

Authenticated onboarding and every later authenticated one-shot Gateway command use identical owner-scoped `secretRefs` maps for prepare and run. The agent reuses those pointers automatically; the user does not configure environment variables or repeat credentials. Secrets never enter chat, argv, files, or Harness input. This is not session persistence; each command uses a fresh process-memory session.

Run the typed mutation command directly. `mutation-preview --action create|update|delete|action` is optional; its effect digest may be passed as `--effect-digest`, and a mismatch is only reported as a warning. The full surface is `source|playbook|rule create|get|list|update|delete`, enable/disable for Sources and Rules, `rule-reorder`, `source-rotate-secret`, and `source-regenerate`. Event evidence supports only list/get, redacted inspection, and verification; no replay/retry/delete route is invented. Reads may retry transient failures. Mutations are never blindly retried.

## Tests

```bash
CLI_ANYTHING_FORCE_INSTALLED=1 python3 -m pytest cli_anything/clawpod_cloud_webhooks/tests -v --tb=no
```

Tests use only a local mock HTTPS server with synthetic certificates and credentials. No live portal or secrets are accessed.

Per-run Gateway credential contract: select owner-authorized pointers and pass the identical `secretRefs` environment-name map to prepare and run. Expected environment: `CLAWPOD_CLOUD_EMAIL and CLAWPOD_CLOUD_PASSWORD`. The shared Harness stores no pointer/provider binding and reports `auth_required` when a required direct credential is unavailable.
