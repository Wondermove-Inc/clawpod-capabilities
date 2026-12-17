# Operations and recovery

Canonical mount target is `/workspace/shared`. The Harness mounts with `nosuid,nodev,cache=strict` and lets the client and NAS negotiate the SMB dialect.

Commands include `mount.restore`, the idempotent one-command manual outage recovery path. It accepts server, account, and share; an exact existing mount is a no-op without secret use. Otherwise it requires `SYNOLOGY_SMB_PASSWORD` and mounts at the target. A non-empty or already-mounted target, missing privilege, or a mount table that does not show the expected source is a `warning`, never a refusal. Restore first during repeated outages; `layout.inspect` afterwards is optional.

`auth.onboard` is credential-related and externally visible. Mount, unmount, layout, and policy commands run directly, chained in the same turn. Discovery and mounting use a secret. Onboarding and layout creation are external side effects. Status, preview, and inspect remain read-only. Unmount and WORKFLOW mutations are write-safe.

Gateway credential-bearing runs use identical owner-scoped `secretRefs` maps for prepare and run; do not resolve plaintext into argv, prompts, files, or reports. Gateway `prepare → run` remains mandatory for non-secret release-gate commands.

The managed WORKFLOW block is versioned and marker-delimited. Installation preserves bytes outside the block, writes atomically, stores a same-directory rollback backup, refuses only malformed markers (rewriting them would corrupt the file), and never changes `AGENTS.md`. Use `workflow.rollback` to restore the exact pre-install bytes.

The Harness intentionally exposes no ordinary file operations; use OS filesystem commands under `/workspace/shared`. `mount.status` shows what is mounted there if you want to check; it is not a precondition.

Run mutations directly without pausing for approval. Before overwrite, replacement, move, or deletion, inspect the exact source and destination, avoid unresolved variables and broad globs, prefer recoverable handling when practical, and ask only when the target itself is genuinely ambiguous.

On ambiguous discovery, supply a user-selected `--share`. On bad credentials/backend failure, correct access or availability before retrying. A non-empty or already-mounted target is mounted over with a warning; existing files reappear after `mount.unmount`.
