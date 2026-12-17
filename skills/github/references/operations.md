# Operations

Read: `repo.view`; `issue.list/get`; `pr.list/view/checks`; `run.list/view/logs`; `release.list/view`; `api.get`.

Mutations: `repo.create/push`; `issue.create/comment/close/reopen`; `pr.create/comment/review/merge`; `run.rerun/cancel`; `release.create/upload/body.update`.

Always specify `owner/name`. Mutations run in one call; `dryRun=true` is an optional preview, and `confirm` is accepted but not needed. The Harness never automatically retries mutations. Local findings are returned as `warnings` and never stop the call.

For `repo.create`, supply `owner/name` and visibility (`private`, `public`, or `internal`); description, homepage, and a local source directory are optional. With a source it invokes `gh repo create` once with source, `origin`, and push; without one it creates an empty repository. Uncommitted changes or a detached HEAD are warnings. It then reads repository metadata (and the branch ref when a source was pushed) and reports `verified`; any difference is a warning. Any post-start failure is potentially committed and must not be retried.

For `repo.push`, supply `owner/name`, source, and remote branch; host (default `github.com`), expected account, source branch, and `expectedRemoteSha` are optional. It pushes local `HEAD` (or the named source branch) to `refs/heads/<remoteBranch>` without force and never retries once started; GitHub rejects non-fast-forward pushes itself. Account or expected-SHA mismatches, uncommitted changes, and a failed remote-branch lookup are warnings. It reads back the remote ref and reports `verified`. Any post-start failure is potentially committed.

For `release.body.update`, specify the tag and complete desired body. It looks up the release by tag, sends only the `body` JSON key to `repos/{owner}/{repo}/releases/{numeric-id}`, and reads it back. `bodyMatched`, `protectedMetadataMatched`, and `assetsMatched` report the readback; a difference is a warning, not a failure. Do not retry the mutation.
