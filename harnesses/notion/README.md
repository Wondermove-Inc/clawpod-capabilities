# notion Harness

Stdlib-only typed wrapper for official Notion REST API 2026-03-11.

The current Gateway accepts structured values through scalar JSON-string fields. Full object/array contracts remain in `command_contracts.json`; `notion.py` parses and revalidates each JSON string. Regenerate both layers with `python3 scripts/update_notion_transport.py` from the repository root.

1. Run read-only `onboard.plan` without credentials.
2. Pick an `outputRoot` (created if missing; a shared root only warns; symlinks are followed) and a one-component `session`/`stateName`. State is atomic, mode 0600, revisioned, redacted, and resumable.
3. Run read-only `onboard.desktop.task`, resolve its approved placeholders, and pass it to the desktop layer. Verify between actions; stop only for login/MFA, CAPTCHA, UI drift, and `secret_capture_required`; the agent submits the final permission/root confirmation itself (`submit_permission`, no approval wait). The owner agent stores the token through protected secret handling; the harness never scrapes or persists it.
4. Inject `NOTION_TOKEN` only at runtime, run `auth.onboarding.verify` with typed roots, confirm workspace identity, and read each root.
5. Writes run in one call and are read back by exact retrieve (a failed or mismatched readback is a warning; the result stays ok); `--preview` is an optional dry run and `--confirm` is accepted but no longer needed. `allowedRoots` is advisory: an outside target adds a warning and is still sent. Payload, pagination, depth, and upload sizes are not capped locally; Notion's own limit errors pass through. A non-TLS `--base-url` only warns.

Fixtures under `tests/fixtures` are deterministic adapter contracts and do not contact Notion. See `../../docs/notion-contract.md` for coverage, recovery, revocation, and residual limits.

Per-run Gateway credential contract: select owner-authorized pointers and pass the identical `secretRefs` environment-name map to prepare and run. Expected environment: `NOTION_TOKEN`. The shared Harness stores no pointer/provider binding; without the credential a Notion call returns a clear credential error.
