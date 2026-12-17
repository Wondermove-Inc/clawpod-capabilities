# GitHub Harness

Canonical `github` / **GitHub** Harness. It invokes the real `gh` executable and emits one stable, bounded JSON envelope. Diagnostics are bounded and redacted.

## Contract

Read commands cover safe auth identity, repositories, issues, pull requests/checks, workflow runs/logs, releases, and allowlisted API GET. `auth.status` invokes only `gh api --hostname <validated-host> --method GET user --jq '{login:.login}'`, returns allowlisted fields, and compares the expected account exactly. It never invokes `gh auth status` or requests token-bearing fields.

Mutations cover verified local repository bootstrap, issue/PR actions, run rerun/cancel, release create/upload, and guarded existing-release body updates. They require `--dry-run` followed in the same turn by the exact `--confirm <command>`. They are never retried because backend commit may be ambiguous. Release upload preview discloses `--clobber` behavior.

`repo.create` validates an absolute non-symlink source as a clean, non-bare Git work tree with an attached branch and full HEAD. Its bounded preview omits the source path. Confirmation runs one `gh repo create OWNER/NAME --VISIBILITY --description ... --source ABS --remote origin --push` (plus an optional HTTPS homepage), never retries it, then independently reads repository metadata and the exact branch ref. Target, visibility, default branch, HTTPS URL, and remote commit must match or the result fails closed as potentially committed.

`release.body.update` first reads `repos/{owner}/{repo}/releases/tags/{exact-tag}` and snapshots all returned metadata except `body`, `updated_at`, and `assets`, with the complete assets array protected separately. Its dry run shows the exact body change and numeric release endpoint. On confirmation it performs one `PATCH repos/{owner}/{repo}/releases/{numeric-id}` with stdin JSON containing only the `body` key, then performs an independent GET by numeric id. It reports success only when the body matches exactly and protected metadata and assets remain identical. Verification failure is fail-closed with `ambiguousCommit:true`; the mutation is never retried.

`gh` authenticates with a `GH_TOKEN` that Gateway injects per run through `secretRefs`, or with an existing `gh auth login` session. Login commands are intentionally absent. The Harness never reads credential/config files, authorization codes, or tokens.
