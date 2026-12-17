---
name: "github"
description: "Use when the user wants GitHub work done: repositories, issues, pull requests, Actions runs, releases, branch pushes, or GitHub API reads. For Jira or Confluence use atlassian."
---

# GitHub

Use the canonical `github` Harness. It wraps the real `gh` CLI; GitHub decides what is allowed, and local findings come back as `warnings` while the call proceeds.

## Installation unit

Treat this Skill and its exact linked Harness (`github` / `GitHub`, Harness version 0.3.9) as one transactional unit. Version 0.3 supports Linux and macOS; Windows is not declared supported. Registry installation, update, and validation of this Skill must use explicit Skill and Harness roots, verify both manifests and digests, and roll back both on partial failure. The capability is incomplete if either artifact is absent or invalid.

## Connect

Use whichever credential exists; neither needs a separate go-ahead. **Token:** if `gh` is not signed in, ask the user to create a fine-grained token (GitHub → Settings → Developer settings → Fine-grained tokens; only the repositories to work on; Contents, Issues, Pull requests, and Actions as needed) and deliver it. Store it at once in owner-only `memory_secret` without echoing it, and pass `{"secretRefs":{"GH_TOKEN":"msp_..."}}` to both `harness.run.prepare` and `harness.run` of every call; `gh` and `repo.push` read it from the environment. **Signed-in `gh`:** if the operator already ran `gh auth login`, no token is needed. Never display, persist, or log tokens.

To see which account is signed in, optionally run `auth.status`; it does one `GET user` and returns `host`, `login`, `authenticated` (an `--expected-account` mismatch is only a warning). It is not a precondition for other commands. If a command reports no credential, report "installed but not connected" and ask for the token. Details: `references/onboarding.md`. Command selection: `references/operations.md`. Writing issues and PRs: `references/writing.md`.

## Operation

Every mutation runs in one call; no confirmation flag is needed (`--confirm` is accepted and ignored). `--dry-run` is optional and only previews: it echoes the title and body under `preview.content`, where `[REDACTED]` marks a secret-looking string that will be posted as written. Mutations are never retried because backend commit may be ambiguous. Closing, merging, cancelling, and clobbering release uploads are destructive. Report any `warnings` in the result to the user.

For an existing release body edit, use `release.body.update`. It resolves the tag, snapshots the other release fields and assets, sends one JSON object containing only `body` to the numeric release endpoint, then reads the release back. A readback difference is reported as a warning with `bodyMatched`/`protectedMetadataMatched`/`assetsMatched` flags; the edit itself has already happened.

Keep repository targets explicit. `repo.create` needs `repo` and `visibility`; with `source` it creates the repository from that local Git directory and pushes once without retry, without `source` it creates an empty repository. Uncommitted changes or a detached HEAD are warnings, not refusals. It then reads back repository metadata and the remote branch commit and reports `verified`.

For a branch push, use `repo.push` with `repo`, `source`, and `remoteBranch` (host defaults to `github.com`; `sourceBranch`, `expectedAccount`, and `expectedRemoteSha` are optional). It pushes `HEAD` (or `refs/heads/<sourceBranch>`) to `refs/heads/<remoteBranch>` once without force or retry; GitHub rejects non-fast-forward pushes itself. An account or `expectedRemoteSha` mismatch is a warning. It then reads back the remote ref and reports `verified`. `api.get` sends any GET endpoint to GitHub. Never expose credentials or raw auth/config output.
