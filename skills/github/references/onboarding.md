# GitHub onboarding

The Harness runs the real `gh` CLI. It authenticates with either a `GH_TOKEN` injected for each run or an existing `gh auth login` session on the machine.

## Token through secretRefs (no operator setup)

1. Tell the user the capability is installed but not connected, and ask for a fine-grained personal access token: GitHub → Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token. Resource owner: the user or organization that owns the repositories. Repository access: only the repositories to work on. Permissions: Contents (read and write for pushes and releases), Issues, Pull requests, and Actions (read and write when reruns or cancels are needed); Metadata read is added automatically. Pick an expiry the user is comfortable with. An organization may need to approve the token.
2. When the user delivers it, store it immediately in owner-only `memory_secret` storage without repeating it; keep only the pointer.
3. Pass the same map to both Gateway calls of every command: `{"secretRefs":{"GH_TOKEN":"msp_..."}}` on `harness.run.prepare` and on `harness.run`. `gh` reads `GH_TOKEN`; `repo.push` hands it to `git` through a temporary askpass helper.
4. Run `auth.status --host github.com --expected-account <login>`. Success means the token works for that account; then run one bounded read (`repo.view` on a target repository) to confirm repository access.

For GitHub Enterprise Server, use the same flow with that server's token page and pass its host to `auth.status` and `repo.push`.

## Existing `gh` login

If the operator already signed in with `gh auth login`, `gh` uses its own protected credential store and no token is passed. Verify with `auth.status` the same way.

## Recovery and revocation

`auth.status` failing with a host or account mismatch means the wrong credential is active: fix the token or the login, never proceed against another account. A 401 or "Bad credentials" means the token expired or was revoked: ask for a new one and replace the stored pointer. Revoke a token on the same GitHub settings page, or sign out with `gh auth logout`. Each mutation still runs dry run and confirm, chained by the agent in one turn.
