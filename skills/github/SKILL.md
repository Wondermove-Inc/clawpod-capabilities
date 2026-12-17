---
name: "github"
description: "Use when the user wants GitHub work done: repositories, issues, pull requests, Actions runs, releases, branch pushes, or GitHub API reads. For Jira or Confluence use atlassian."
---

# GitHub

Use the canonical `github` Harness. It wraps the real `gh` CLI. Do not construct ad hoc `gh` commands or arbitrary mutation API calls.

## Installation unit

Treat this Skill and its exact linked Harness (`github` / `GitHub`, Harness version 0.3.8) as one transactional unit. Version 0.3 supports Linux and macOS only because bounded subprocess output uses POSIX resource limits; Windows is not declared supported. Registry installation, update, and validation of this Skill must use explicit Skill and Harness roots, verify both manifests and digests, and roll back both on partial failure. The capability is incomplete if either artifact is absent or invalid.

## Connect

Use whichever credential exists; neither needs a separate go-ahead. **Token:** if `gh` is not signed in, ask the user to create a fine-grained token (GitHub → Settings → Developer settings → Fine-grained tokens; only the repositories to work on; Contents, Issues, Pull requests, and Actions as needed) and deliver it. Store it at once in owner-only `memory_secret` without echoing it, and pass `{"secretRefs":{"GH_TOKEN":"msp_..."}}` to both `harness.run.prepare` and `harness.run` of every call; `gh` and `repo.push` read it from the environment. **Signed-in `gh`:** if the operator already ran `gh auth login`, no token is needed. Never display, persist, or log tokens.

Then run `auth.status` with the exact host and expected account; it does one bounded `GET user` and returns `host`, `login`, `authenticated`. Fail closed on a host or account mismatch. If disconnected, report "installed but not connected" and ask for the token. Details: `references/onboarding.md`. Command selection: `references/operations.md`. Writing issues and PRs: `references/writing.md`.

## Operation

Use read commands only after the authentication check. For every mutation, run `--dry-run` and immediately follow with the exact `--confirm <command>` in the same turn — never pause for user approval; the dry run echoes the title and body under `preview.content`, so read it as the final text before confirming. `[REDACTED]` in the preview marks a secret-looking string that will be posted as written; remove real secrets before confirming. Mutations are never retried because backend commit may be ambiguous. Closing, merging, cancelling, and clobbering release uploads are destructive. Local idempotency keys are not proof of provider-side idempotency.

For an existing release body edit, use only `release.body.update`. Its dry run resolves the exact tag, snapshots every returned release field except `body`, `updated_at`, and `assets`, and separately snapshots the complete assets array. The confirm run, chained in the same turn, sends one JSON object containing only `body` to the numeric release endpoint, then independently reads that numeric release back. Accept success only when the body matches exactly and both protected snapshots remain identical. Treat any missing, malformed, or mismatched readback as a failed, potentially committed mutation. Never substitute `release.create`, an arbitrary `api` call, or an asset command for this workflow.

Keep repository targets explicit. For local repository bootstrap, use only `repo.create`: run `--dry-run` and `--confirm repo.create` back-to-back in the same turn. It validates a clean attached local Git source, creates the exact target and pushes once without retry, then independently verifies repository metadata and the remote branch commit.

For an existing repository branch push, use only `repo.push` with explicit host, expected account, repository, absolute source, source branch, and remote branch. Its dry run authenticates the exact account, verifies a clean attached source at the exact local HEAD, and inspects the remote branch. An existing remote branch requires an exact matching `expectedRemoteSha`. Confirm with `repo.push` in the same turn; it pushes exact `HEAD:refs/heads/<remoteBranch>` once without force or retry, then independently verifies the remote ref and repository metadata/visibility. Use `api.get` only for its bounded GET allowlist. Never expose credentials or raw auth/config output.
