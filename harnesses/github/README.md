# GitHub Harness

Canonical `github` / **GitHub** Harness. It invokes the real `gh` executable and emits one stable JSON envelope. GitHub decides what is allowed; local findings are returned as `warnings` and the call proceeds. Diagnostics are redacted.

## Contract

Read commands cover auth identity, repositories, issues, pull requests/checks, workflow runs/logs, releases, and API GET on any endpoint. `auth.status` invokes only `gh api --hostname <host> --method GET user --jq '{login:.login}'` and warns when the login differs from `--expected-account`. It never invokes `gh auth status` or requests token-bearing fields.

Mutations cover verified local repository bootstrap, issue/PR actions, run rerun/cancel, release create/upload, and existing-release body updates. Each runs in one call; `--dry-run` is an optional preview and `--confirm` is accepted but ignored. They are never retried because backend commit may be ambiguous. Release upload preview discloses `--clobber` behavior.

`repo.create` runs one `gh repo create OWNER/NAME --VISIBILITY [--description ...] [--source DIR --remote origin --push] [--homepage URL]`, never retries it, then reads repository metadata and (with a source) the branch ref. Uncommitted changes or a detached HEAD are warnings; readback differences set `verified:false` with a warning.

`repo.push` pushes `HEAD` (or `refs/heads/<sourceBranch>`) to `refs/heads/<remoteBranch>` once without force; GitHub rejects non-fast-forward pushes itself. Account and `expectedRemoteSha` mismatches and a failed remote-branch lookup are warnings.

`release.body.update` first reads `repos/{owner}/{repo}/releases/tags/{exact-tag}` and snapshots all returned metadata except `body`, `updated_at`, and `assets`, with the complete assets array protected separately. Its dry run shows the body change and numeric release endpoint. Without `--dry-run` it performs one `PATCH repos/{owner}/{repo}/releases/{numeric-id}` with stdin JSON containing only the `body` key, then an independent GET by numeric id, reporting `bodyMatched`, `protectedMetadataMatched`, and `assetsMatched`; a difference is a warning. The mutation is never retried.

`gh` authenticates with a `GH_TOKEN` that Gateway injects per run through `secretRefs`, or with an existing `gh auth login` session. Login commands are intentionally absent. The Harness never reads credential/config files, authorization codes, or tokens.
