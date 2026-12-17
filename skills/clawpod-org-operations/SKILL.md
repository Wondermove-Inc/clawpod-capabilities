---
name: "clawpod-org-operations"
description: "Use when the agent must write or answer an organizational message: delegation, handoff, status report, review or approval request, escalation, incident update, follow-up, or closure. For installing capabilities use clawpod-capability-registry."
---

# ClawPod Organizational Operations

Coordinate organizational work with explicit responsibility, authority, evidence, and next action. This is a prose-only Skill. It supplies judgment and templates, not a command, validator, task service, or execution surface.

## Procedure

1. Identify the actors, roles, authority boundaries, objective, urgency, and the one organizational action being requested.
2. For shared work, locate and read the applicable organization or agent `WORKFLOW.md` before choosing a system of record. Use exactly the shared task service designated there.
   - Do not carry a service choice across organizations or infer one from examples, prior work, or this Skill.
   - If no applicable `WORKFLOW.md` designates a shared task service, deliver the message in the current room, addressed to the named owner, and say that no shared task service is designated.
   - Keep Workboard local to one agent and its dispatched workers. Never treat it as a board shared with independent agents.
3. Select one of the nine families: delegation/task request, peer-help request, upward status/decision, blocker/escalation, handoff/shift change, review/approval request, incident update, completion/closure, or no-response follow-up.
   - If you are **responding** to an incoming request rather than initiating one, mirror the matching family and apply [responding.md](references/responding.md): accept, acknowledge, decline/renegotiate, or ask — always explicitly, never silent. Responsibility transfers only on explicit acceptance.
4. Read [common-templates.md](references/common-templates.md). Then load exactly the relevant pack when context requires it: [engineering.md](references/engineering.md), [soc-csirt.md](references/soc-csirt.md), or [sre-incident.md](references/sre-incident.md). Combine common fields with the selected pack's extension for the same family. **The fields are a checklist, not the output:** write a short message in the room's language, ask and deadline first, only the fields that change what the reader does, no field labels, `해당 없음`, or placeholders. Model it on [examples.md](references/examples.md).
5. Adapt detail to risk. State facts separately from assumptions, make the requested action and deadline explicit, identify the responsible owner and decision authority, and include a system-of-record reference without hardcoding a product.
6. Check [evidence-boundaries.md](references/evidence-boundaries.md) before presenting the result. Remove anti-patterns, preserve source limitations, and never claim acknowledgement, approval, delivery, or completion without runtime evidence.
7. Perform external writes only through the resolved service and its governing capability. This Skill itself does not send, mutate, approve, or close anything.

## Selection rules

- Use **common** for ordinary cross-functional coordination.
- Add **Engineering** for code, repository, design, CI, deployment, or technical-review context.
- Add **SOC/CSIRT** for security events, evidence handling, affected assets, IOC/TTP, regulatory or legal decisions, and tracked response contacts.
- Add **SRE/incident** for service reliability, SEV operations, customer impact, incident command, mitigation, recovery, and live updates.
- If multiple packs apply, name the primary operating context and add only materially relevant fields from the secondary pack.
- Use `clawpod-capability-registry` for capability package lifecycle.
- Use `soc-event-correlation` for the actual security-event analysis — grouping alerts into an incident, the attack story, ATT&CK/kill-chain mapping, and the response recommendation. The SOC/CSIRT pack here **coordinates and reports** that work (handoffs, escalations, incident updates, closure); it does not perform the correlation.
