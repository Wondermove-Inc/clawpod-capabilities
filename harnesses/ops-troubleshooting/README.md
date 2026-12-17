# Ops Troubleshooting Harness

Canonical `ops-troubleshooting` / **Ops Troubleshooting** Harness. Version 0.1.6.

Bounded, read-only diagnostics for Linux hosts, networks, Kubernetes clusters, and security hygiene, plus one-call remediation for three actions (service restart, rollout restart, pod delete). Python 3 standard library only; no shell, no network beyond the tools it wraps.

## Contract

Every command emits one JSON envelope: `{ok, schemaVersion, command, data, effects}` on success, `{ok:false, …, error:{code, message, kind, details}}` on failure. `data.evidence` always records the exact `argv` of every external tool executed, its exit code, duration, truncation and timeout flags, whether redaction fired, and notes about degraded sections. Findings are typed (`severity`, `code`, `message`) so a Skill can act on them without parsing prose.

Non-fatal conditions are listed in `data.warnings` and never stop the command. Exit codes: `0` ok · `2` invalid input · `3` tool unavailable · `5` precondition failed · `6` tool/verify failure · `7` timeout.

### Read-only groups

| Group | Commands | Tools |
|---|---|---|
| `host.*` | `overview`, `disk`, `processes`, `services`, `journal` | `/proc`, `df`, `ps`, `systemctl`, `journalctl` |
| `net.*` | `ports`, `dns`, `reach` (+TLS), `route` | `ss`, resolver, sockets/ssl, `ip -j` |
| `security.*` | `logins`, `auth-events`, `users`, `updates` | `last`, `journalctl`, `/etc/passwd`+groups, `apt`/`dnf` |
| `change.*` | `recent` | `find` (any absolute root, default `/etc`), apt history / `rpm -qa --last` |
| `k8s.*` | `context`, `nodes`, `pods`, `describe`, `logs`, `events`, `rollout` | `kubectl` (JSON output, `--request-timeout`) |
| `triage.*` | `host`, `k8s` | one bounded pass over the groups above; sections fail independently, and any section that could not run (no systemd, no journal, missing tool) is listed in `summary.unchecked` with `status: "degraded"`, `healthy: null` unless findings already make it `unhealthy` |

Output bounds (truncate, never refuse): per-tool timeout (default 15 s, capped at 60 s to stay inside the 90 s Gateway execution limit), text output ≤ 256 KiB, JSON ≤ 8 MiB, journal ≤ 500 lines, logs ≤ 1000 lines, events ≤ 200, pods ≤ 500. Time windows and pattern lengths are not limited. Names, namespaces, units, kinds, and selectors are syntax-checked so they cannot be read as flags. `k8s.describe` accepts any kind. Text output is redacted for bearer tokens, `token=`/`password=` pairs, JWTs, and private keys; JSON is parsed unredacted and only summarized fields are emitted.

`--tool-root <dir>` pins every external tool to one directory (used by the tests and by operators who ship a vetted toolchain). Without it, tools resolve from `PATH`.

### Remediation

`remediate.run --action <service.restart|k8s.rollout.restart|k8s.pod.delete> --target … [--namespace …]` snapshots the target's preconditions, runs exactly one action, then verifies (unit active; rollout status complete; delete accepted) — one call. Deleting a pod without a controller owner proceeds with a `POD_UNMANAGED` warning.

Optional preview: `remediate.plan` writes the snapshot into a `0600` plan under `--state-root/plans/` with a `confirmationChallenge`; `remediate.apply --plan-id … [--confirm …]` re-snapshots and acts. A confirm mismatch, an expired (15 min) or already-applied plan, drift since planning, and a state root shared with other users are `data.warnings`, never refusals. The action is never retried. `effects` lists what changed; `data.rollback` states how to undo.

## Safety classes

All diagnostics are `readOnly`. `remediate.plan` is `readOnly` + `writeSafe` (writes only the plan file). `remediate.run` is `externalSideEffect`; `remediate.apply` is `writeSafe` + `externalSideEffect`.

## Development

`scripts/generate_manifest.py` renders `harness.json` from the option tables in `ops_troubleshooting.py`; `--check` verifies they agree. Tests: `python3 -m unittest tests.test_harness` from this directory (fake tools only, no host access).
