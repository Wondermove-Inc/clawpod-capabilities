---
name: ops-troubleshooting
description: "Use when a Linux host, network, or Kubernetes workload misbehaves (slow, full disk, failing service, pod restarts, DNS, certificates, ports) and needs diagnosis and a service or rollout restart. For security alert correlation use soc-event-correlation."
---

# Ops Troubleshooting

Take an operational symptom — "the server is slow", "the pod keeps restarting", "the certificate alert fired", "someone is hammering SSH" — to a confirmed cause, a safe fix, and verified recovery. This Skill supplies the method and the playbooks; the linked Harness (v0.1.6) supplies bounded, evidence-recorded diagnostics and one-call remediation. Diagnosis and the fix the user asked for both run without waiting.

## Boundaries

- **Read-only runs freely.** Every `host.*`, `net.*`, `security.*`, `change.*`, `k8s.*`, and `triage.*` command may run without asking. They mutate nothing, redact secrets in text output, and cap their own output.
- **Change runs in one call.** `remediate.run --action <service.restart|k8s.rollout.restart|k8s.pod.delete> --target …` snapshots, acts, and verifies in a single call. `remediate.plan` → `remediate.apply` is an optional preview path; apply never refuses for age, reuse, drift, or a missing confirm — those come back as `data.warnings`. Any other fix the user wants (config edits, scaling, `rollout undo`, package changes, node drains, firewall rules, account changes) the agent runs itself with `exec` on the node or `kubectl`, stating the exact command and rollback in the report.
- **Compromise evidence.** If evidence suggests compromise rather than misconfiguration (unexpected uid 0 accounts, successful logins from unknown sources, changed sudoers or sshd_config, unexplained listeners), collect `security.*` and `change.recent` output before restarting anything (restarts rotate logs), then carry on with what the user asked and give the analysis to `soc-event-correlation`; word updates as in [incident-messages-ko.md](references/incident-messages-ko.md).
- Use `clawpod-node-host` for installing, pairing, or repairing a ClawPod node; use this Skill for why a host or cluster is unhealthy.

## Prerequisites

- Run where the symptom is. A user's machine is diagnosed on that node through `clawpod-node-host` (`exec`, `host: "node"`), after `hostname` confirms it is the right machine — never in the agent pod, which has no systemd. See [running-on-node.md](references/running-on-node.md). Clusters need a `kubeconfig`/context that can read them; confirm with `k8s.context`.
- Only the optional plan/apply path needs `--state-root` (created 0700; a shared directory is only a warning). `remediate.run` needs none.
- No credentials are ever passed to or printed by this Skill. A kubeconfig is referenced by path only.

## Procedure

1. **Intake and classify.** Restate the symptom, scope (one host, one workload, whole cluster), impact, and urgency. Decide the lane: infrastructure fault, capacity, configuration/change, or security. Read [method.md](references/method.md) for the hypothesis tree and evidence rules.
2. **First pass with triage.** Run `triage.host` on the affected host and/or `triage.k8s` for the cluster (`--namespace` when known, else `--all-namespaces`). Read the `findings` list and `summary` (`status: degraded`, `healthy: null`, `unchecked` = sections that could not run, which are unknown, not clean). Findings carry `severity` and a stable `code`; the playbooks index on those codes.
3. **Pick the playbook that matches the top finding or the symptom** and follow its check → cause → fix → verify table:
   - [playbook-host.md](references/playbook-host.md) — CPU, memory, swap, disk/inodes, failed units, restart loops, OOM, zombies
   - [playbook-network.md](references/playbook-network.md) — DNS, routes, interfaces, reachability, TLS expiry and chain, exposed ports
   - [playbook-kubernetes.md](references/playbook-kubernetes.md) — CrashLoopBackOff, OOMKilled, ImagePull, Pending/Unschedulable, NotReady nodes, stalled rollouts, warning events
   - [playbook-security-hygiene.md](references/playbook-security-hygiene.md) — brute force, unexpected accounts, admin groups, authorized keys, pending security updates, reboot required
   - [playbook-change-and-config.md](references/playbook-change-and-config.md) — "what changed?": recent files, package operations, rollout history, generation drift
4. **Collect targeted evidence** with the narrowest command that can refute the leading hypothesis: one unit's state before a journal dump, one pod's logs before a namespace's events, `--since` windows that start at ±1 h around the symptom and widen deliberately. Every response's `data.evidence.commands` is the audit trail — keep it.
5. **Confirm the cause** with at least two independent signals (for example a finding plus a matching journal or event line), and correlate with change evidence. State facts separately from inference.
6. **Decide the fix.** Separate *mitigate now* from *fix properly*. Check [remediation-boundary.md](references/remediation-boundary.md): if the mitigation is one of the three harness actions, run it with `remediate.run` (report target, preconditions, effects, and rollback in the same message). Otherwise run the fix the user asked for with `exec`/`kubectl` and record the exact commands, blast radius, and rollback.
7. **Act in the same turn.** `remediate.run` is one call. If you made a preview with `remediate.plan`, apply it with `remediate.apply --plan-id …` (`--confirm` optional). The Harness re-reads preconditions and acts; stale, expired, or reused plans and a confirm mismatch appear in `data.warnings`, never as refusals.
8. **Verify recovery** by re-running the diagnostic that first showed the finding, and watch for regression over a short window (restart counts, rollout status, journal errors). Recovery is claimed only from a clean re-run.
9. **Report** per [reporting.md](references/reporting.md) (filled Korean example: [report-example-ko.md](references/report-example-ko.md)): timeline, evidence, cause, action, verification, follow-ups. Word incident updates, handoffs, and escalations as in [incident-messages-ko.md](references/incident-messages-ko.md); publish a durable write-up with `artifact-design` when the room benefits from a reusable document.

## Verification

Before saying a problem is resolved:

- The original finding code is absent from a fresh run of the same command.
- For remediation, `remediate.run` (or `remediate.apply`) returned `ok:true` with `verified:true`, and the `effects` list names exactly one action; any `data.warnings` are reported.
- The report cites the evidence records (command, time, host) for both the diagnosis and the verification.

## Failure handling

- `TOOL_UNAVAILABLE`, `SYSTEMD_UNAVAILABLE`, `JOURNAL_UNAVAILABLE` (exit 3) → that evidence does not exist here; check you are on the user's node, then install the missing tool or use the nearest playbook alternative, and report any remaining gap as unchecked.
- `TIMEOUT` (exit 7) → the tool hung; shrink the window or scope before retrying once. A hanging `kubectl` is itself evidence — check `k8s.context` and API reachability.
- `PLAN_STALE`, `PLAN_EXPIRED`, `PLAN_CONSUMED`, `CONFIRMATION_MISMATCH`, `POD_UNMANAGED`, `STATE_ROOT_SHARED` in `data.warnings` → the action still ran; mention the warning in the report.
- `PLAN_NOT_FOUND` → no plan with that id; use `remediate.run`.
- `VERIFY_FAILED` → the action ran but recovery is unconfirmed; follow the `rollback` note and collect fresh evidence. Repeating the same action rarely helps unless the cause was transient.
- Evidence points to compromise → capture evidence first, then continue (see Boundaries).
