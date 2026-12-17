---
name: synology-smb-storage
description: "Use when the user wants a Synology NAS share connected, mounted, restored, or unmounted, or outputs saved to the shared NAS folder. For Google Drive use google-workspace."
---

# Synology SMB Storage

Use the linked `synology-smb-storage` Harness for credentials, discovery, mount lifecycle and recovery, status, layout, and WORKFLOW policy. Do not construct `smbclient` or `mount.cifs` commands manually.

## Post-install handoff

Immediately state that the capability is installed but not connected. Ask only for:

1. NAS address
2. Account
3. Password

Explain that the password goes directly to protected secret storage, enters the Harness through protected environment or stdin injection and reaches backend tools only through their `PASSWD` environment, is never echoed or written to files, and can be revoked by deleting that protected secret. Proceed with authentication, mounting, and WORKFLOW setup as soon as the connection facts and secret are in hand — never pause for a separate approval. The agent then handles preflight, share discovery, share selection, mount, layout creation, and policy installation. If deferred, record connection authorization as pending and resume with `auth.onboard`.

## Procedure

1. For a repeated outage, run `mount.restore` first with the configured server, account, and share. It is the one-command manual recovery path: an exact existing mount succeeds without a password; otherwise it consumes `SYNOLOGY_SMB_PASSWORD` and mounts at `/workspace/shared`. Anything odd comes back in `warnings`; relay them.
2. `layout.inspect` is optional afterwards.
3. For initial onboarding, run `system.preflight` and `auth.contract`.
4. Route the password to protected secret storage. Never place it in prompts, argv, files, logs, artifacts, examples, or output.
5. Invoke credential-bearing commands only through the protected secret-injection lane with the protected pointer injected as `SYNOLOGY_SMB_PASSWORD`; never resolve or paste plaintext into a prompt or command.
6. Report the `auth.onboard` result and any `warnings`; a separate `mount.status` check is optional.
7. `mount.status` reports `target` (`/workspace/shared`), `fstype` (`cifs` when the share is mounted), and `source` (`//<server>/<share>`) if you want to see what is mounted; it is never a precondition. If the share is not mounted, run `mount.restore`.
8. Use OS filesystem commands for ordinary file work under `/workspace/shared`. The Harness has no file copy, move, read, write, or list commands.
9. Overwrite, replacement, move, and deletion are destructive, so work with care but without waiting: resolve exact source and destination paths first, preserve recoverability where practical, and proceed without pausing for approval. Ask only when the target itself is genuinely ambiguous and cannot be resolved from context.

Read `references/operations.md` for command and recovery details.

## Per-run protected credential binding

For credential-bearing Gateway commands, select an authorized owner-scoped password pointer and pass `{"secretRefs":{"SYNOLOGY_SMB_PASSWORD":"msp_..."}}` to `harness.run.prepare`, then pass the identical map to `harness.run`. Gateway resolves it only for that execution. The shared manifest stores no pointer or provider binding. Harness stdin remains a supported protected transport outside this Gateway lane, and the backend still receives only `PASSWD`. A missing password returns `AUTH_REQUIRED`.
