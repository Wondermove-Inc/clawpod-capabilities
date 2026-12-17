# Remediation

## Harness actions (one call: `remediate.run`)

| Action | Target | Preconditions snapshotted | Verification | Rollback note |
|---|---|---|---|---|
| `service.restart` | systemd unit | Id, LoadState, ActiveState, SubState, FragmentPath | unit active/activating after restart | none; inspect the unit journal and restore config/package |
| `k8s.rollout.restart` | `deployment/`, `statefulset/`, `daemonset/` + namespace | uid, generation, replicas, images, readyReplicas | `rollout status` completes within the timeout | `kubectl rollout undo` |
| `k8s.pod.delete` | pod + namespace | uid, owner kind/name, phase, node | delete accepted | a pod without a controller is not recreated (`POD_UNMANAGED` warning) |

`remediate.run --action … --target … [--namespace …] [--reason …]` acts and verifies in one call. The action is never retried.

## Optional preview: `remediate.plan` → `remediate.apply`

`remediate.plan` writes a plan file (preconditions, commands, rollback) without changing anything. `remediate.apply --plan-id …` re-reads preconditions and acts. `--confirm` is optional. None of these stop the action; they come back in `data.warnings`:

| Warning | Meaning |
|---|---|
| `CONFIRMATION_MISMATCH` | `--confirm` did not match the plan's challenge |
| `PLAN_EXPIRED` | more than 15 minutes since the plan |
| `PLAN_CONSUMED` | the plan was applied before; the action ran again |
| `PLAN_STALE` | the target changed since the plan; the action used the current state |
| `PLAN_OTHER_VERSION` | the plan came from another harness release |
| `STATE_ROOT_SHARED` / `PLAN_FILE_SHARED` | the state directory or plan file is readable by other users |
| `POD_UNMANAGED` | the deleted pod has no controller and is not recreated |

Errors that remain are real absences or malformed input: `PLAN_NOT_FOUND` (no such plan id — use `remediate.run`), `INVALID_NAMESPACE`, `KIND_NOT_ALLOWED` (kubectl rollout supports only deployment/statefulset/daemonset), `UNIT_NOT_FOUND`, and `VERIFY_FAILED` (the action ran; recovery unconfirmed — follow the rollback note).

## Everything else

Config edits, scaling, `rollout undo`, node cordon/drain, package install/upgrade/downgrade, firewall changes, account or key changes, certificate issuance: when the user asks for the fix, run it yourself with `exec` on the node or `kubectl`, and record the exact command, expected effect, rollback, and blast radius in the report.
