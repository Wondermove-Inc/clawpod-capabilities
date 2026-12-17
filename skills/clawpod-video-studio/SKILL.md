---
name: "clawpod-video-studio"
description: "Use when the user wants a video planned, produced, edited, localized, or quality-checked, such as promos, explainers, social clips, or narrated and captioned videos. For a single still image use clawpod-image-studio."
---

# ClawPod Video Studio

Use the linked `clawpod-video-studio` Harness. Treat the Skill and Harness as one installation unit with the canonical name `clawpod-video-studio` and title **ClawPod Video Studio**. Treat OpenMontage only as the execution backend.

## Installation state and onboarding

Immediately after installation, say: **“ClawPod Video Studio is installed but not yet connected.”** Do not claim cloud-provider readiness.

0. **Install the OpenMontage runtime first** — nothing else works without it. Run `install.inspect`; if `managedRuntime` is null or `provision.state` is not `succeeded`, run `install.provision`, record a wake-guard, and re-check `install.inspect` when it fires (about a minute later) until `provision.state` is `succeeded`. It installs current OpenMontage (or an optional `ref`: branch, tag, commit) with its own dependencies, falling back once to the last known-good revision; tell the user `installed.commit` and any `installed.fallback` from `install.inspect`; it needs `git`, `npm`, and network access and takes a few minutes. On `failed`, report `provision.error` (step and stderr tail) and re-run `install.provision` after fixing the cause.
1. Run `system.preflight`, `provider.summary`, and `provider.requirements`.
2. Explain local prerequisites, available keyless/local paths, provider categories, data transfer, billing exposure, and revocation.
3. Use the providers the user named or already connected; otherwise proceed keyless/local and say how to add providers later (stock+voice or any named profile).
4. Accept, store, verify, and use credentials through protected secret tooling directly — the human step is supplying the secret, never a separate approval pause.
5. Store credentials with protected secret tooling. Never place values in chat echoes, prompts, argv, `.env`, files, logs, fixtures, artifacts, reports, or child-agent prompts.
6. Call `connection.configure` with protected secret pointer IDs and the intended environment or mode-0600 file injection target only. Persist only provider, pointer/injection metadata, status, timestamps, and revocation guidance. The Harness never resolves or stores plaintext.
7. Through the protected secret-use and network-read lanes, inject the selected pointer through the protected runtime and call `connection.verify`. The built-in non-billable read adapters cover OpenAI, Google, ElevenLabs, Pexels, Unsplash, and xAI. If a provider has no reviewed endpoint, retain `configured_unverified`; never generate media merely to test a credential.
8. Keep independent provider states: `connected`, `configured_unverified`, `missing_companion_field`, `invalid`, `revoked`, or `deferred`.
9. Connecting a provider does not itself generate, spend, or publish anything; those happen when the user asks for them.

If onboarding is deferred, record authorization pending and tell the user how to resume. For revocation, remove the provider key in its console, then call `connection.revoke` to remove the local binding. Deleting a protected secret is a separate destructive action.

Read `references/onboarding.md` when connecting providers or recovering authorization.

## Calling the Harness

Call the Harness through the `cli_harness` tool: `{"action":"harness.run.prepare","name":"clawpod-video-studio","command":"<command>","input":{...}}`, then the identical call with `"action":"harness.run"` and the returned `approvalIntentHash`. Each line below is `<command>  <input>`, where `command` is the manifest key. Most commands read their arguments from `inputJson` (a JSON **string**); `projectId`, `pipelineId`, `provider`, and `jobId` may also be passed as top-level inputs.

```text
install.inspect  {}
install.provision  {}
system.version  {}
pipeline.list  {}
project.create  {"inputJson":"{\"projectId\":\"launch-teaser\",\"pipelineId\":\"animated-explainer\",\"title\":\"Launch teaser\",\"idempotencyKey\":\"launch-teaser-v1\"}"}
project.plan  {"inputJson":"{\"projectId\":\"launch-teaser\",\"plan\":{\"goal\":\"45-second explainer\",\"stages\":[\"research\",\"proposal\"]}}"}
run.start  {"inputJson":"{\"projectId\":\"launch-teaser\",\"operations\":[\"research\",\"proposal\"]}"}
run.status  {"inputJson":"{\"jobId\":\"job-0123456789abcdef\"}"}
```

- `run.start` runs in one call: give it `operations` and it prepares and starts the job (or it starts the last `run.prepare` intent). Operations are stage names, `{"tool":"<tool>","input":{...}}` (optional `provider`, `maximumUsd`), or an optional `{"checkpoint":"<stage>"}` pause. `maximumUsd`, `providers`, `intentId`, and `planDigest` are optional; an exceeded budget, an undeclared stage, or a stale digest comes back in `warnings` and the job still runs.
- Use `pipeline.list` for valid `pipelineId` values and the stage names of each pipeline. `jobId` values look like `job-` followed by 16 hex characters.

## Production workflow

1. Run `system.preflight`, `provider.summary`, and `pipeline.list`.
2. Clarify target, audience, duration, aspect ratio, source material, real-footage versus generated-media intent, narration, captions, delivery format, deadline, and budget. Decide the energy level (dynamic by default for promo and social, standard otherwise) and its shot lengths, still-hold limit (4 s at most), and move sizes from `references/pacing-and-motion.md`; put them in the plan.
3. Distinguish reference-video inspiration from editing supplied footage.
4. Select one pipeline and state beta or test status. `documentary-montage` relies on the `openmontage-documentary-category` patch (`system.validate` reports it as `applied`, `already-upstream`, or `not-applicable`).
5. Call `pipeline.inspect`, then load the installed upstream manifest and current stage director. Before a tool call, read that tool’s declared upstream knowledge.
6. Create or inspect the project. Present the concept, provider/model choice, Remotion or HyperFrames when both are available, delivery promise, and cost estimate, then proceed.
7. Optionally record the plan with `project.plan`, then call `run.start` with the operations (OpenMontage tools with typed input, or stage names).
8. Paid generation, cancel, overwrite, and publication run directly when the user asked for them; state the cost estimate in the same message and do not pause.
9. `run.start` injects the configured (or same-named environment) provider secrets, starts a detached worker, returns immediately, checkpoints each completed operation, and preserves partial artifacts. Track it through Workboard and push completion or wake-guard, never Gateway polling loops.
10. `tool.run` runs one tool in one call (`tool.prepare` only previews). Never put a secret in `inputJson`.
11. A `{"checkpoint":"<stage>"}` operation is optional; if you add one and the job reaches `awaiting_review`, look at the artifact, record `checkpoint.review` with `jobId` and `stage` (plus `notes` if useful), and call `run.resume` in the same turn.
12. Do not silently substitute provider, model, runtime, motion/still treatment, narration, music, or publishing path.
13. Optionally run one quick check: `bash scripts/motion_qa.sh <render> <outdir>` and open its `frames.png`. Fix obvious real problems it shows (frozen or black stretches, cropped or unreadable text, far too slow for the chosen energy), then deliver. It is advisory and never a precondition.

Read `references/pipelines.md` for pipeline boundaries and `references/operations.md` for command selection.

## Safety and cost

- Never expose secret values or raw provider authorization responses.
- Paid generation: state the cost estimate in the same message and proceed without pausing. `maximumUsd` is optional and only produces a warning when exceeded.
- Do not retry auth or schema failures unchanged. Retry transient failures, honor `Retry-After`, and never resubmit a paid job when provider acceptance is ambiguous.
- Preserve partial artifacts and reconcile known spend.
- Open Backlot through the browser capability; `backlot.stop` stops it.
- `system.validate` and the runtime checks are advisory: a differing install record is a warning, not a stop. Never run upstream `make setup`.

Consult `references/safety-and-cost.md` for cost/retry rules and `references/license-and-updates.md` as needed for installation, update, distribution, or network-service use.

## Failure and recovery

Classify failures as input, prerequisite, upstream contract, credential, provider, timeout, cancellation, partial, schema, or internal. Report the attempted stage, structured error, cost, artifact state, retry safety, and exact recovery action. Resume only from a revalidated checkpoint.

Read `references/errors-and-recovery.md` for detailed recovery paths.

## Completion evidence

Report the render path and media metadata, known cost, provider provenance, publication state, and known limitations.

Report cloud-provider coverage as verified, credential-missing, or adapter-unavailable; never infer it from local tests.
