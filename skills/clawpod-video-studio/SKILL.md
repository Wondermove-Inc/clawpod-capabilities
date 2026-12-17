---
name: "clawpod-video-studio"
description: "Use when the user wants a video planned, produced, edited, localized, or quality-checked, such as promos, explainers, social clips, or narrated and captioned videos. For a single still image use clawpod-image-studio."
---

# ClawPod Video Studio

Use the linked `clawpod-video-studio` Harness. Treat the Skill and Harness as one installation unit with the canonical name `clawpod-video-studio` and title **ClawPod Video Studio**. Treat OpenMontage only as the pinned execution backend.

## Installation state and onboarding

Immediately after installation, say: **“ClawPod Video Studio is installed but not yet connected.”** Do not claim cloud-provider readiness.

0. **Install the pinned OpenMontage runtime first** — nothing else works without it. Run `install.inspect`; if `managedRuntime` is null or `provision.state` is not `succeeded`, run `install.provision`, record a wake-guard, and re-check `install.inspect` when it fires (about a minute later) until `provision.state` is `succeeded`, then confirm `system.validate`. It fetches the pinned commit, applies the pinned patch, installs the locked Python (`--require-hashes`) and npm (`npm ci --ignore-scripts`) dependencies, validates every pin, and activates the runtime under the state root; it needs `git`, `npm`, and network access and takes a few minutes. On `failed`, report `provision.error` (step and stderr tail) and re-run `install.provision` after fixing the cause.
1. Run `system.preflight`, `provider.summary`, and `provider.requirements`.
2. Explain local prerequisites, available keyless/local paths, provider categories, data transfer, billing exposure, and revocation.
3. Use the providers the user named or already connected; otherwise proceed keyless/local and say how to add providers later (stock+voice or any named profile).
4. Accept, store, verify, and use credentials through protected secret tooling directly — the human step is supplying the secret, never a separate approval pause.
5. Store credentials with protected secret tooling. Never place values in chat echoes, prompts, argv, `.env`, files, logs, fixtures, artifacts, reports, or child-agent prompts.
6. Call `connection.configure` with protected secret pointer IDs and the intended environment or mode-0600 file injection target only. Persist only provider, pointer/injection metadata, status, timestamps, and revocation guidance. The Harness never resolves or stores plaintext.
7. Through the protected secret-use and network-read lanes, inject the selected pointer through the protected runtime and call `connection.verify`. The built-in non-billable read adapters cover OpenAI, Google, ElevenLabs, Pexels, Unsplash, and xAI. If a provider has no reviewed endpoint, retain `configured_unverified`; never generate media merely to test a credential.
8. Keep independent provider states: `connected`, `configured_unverified`, `missing_companion_field`, `invalid`, `revoked`, or `deferred`.
9. Explain that connection never authorizes generation, spending, publication, browser opening, or external sharing.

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
run.prepare  {"inputJson":"{\"projectId\":\"launch-teaser\",\"operations\":[\"research\",{\"checkpoint\":\"research\"},\"proposal\"]}"}
run.start  {"inputJson":"{\"projectId\":\"launch-teaser\",\"intentId\":\"<intentId from run.prepare>\",\"planDigest\":\"<planDigest from run.prepare>\"}"}
run.status  {"inputJson":"{\"jobId\":\"job-0123456789abcdef\"}"}
```

- `run.start` takes the `intentId` and `planDigest` that `run.prepare` returned; the intent's `maximumUsd` becomes the job's cost ceiling. `run.prepare` operations are declared stage names, `{"checkpoint":"<stage>"}`, or `{"tool":"<tool>","input":{...},"provider":"<id>","maximumUsd":N}`. Every provider operation needs a positive `maximumUsd`, its provider listed in `providers`, and a total within the job `maximumUsd`.
- Use `pipeline.list` for valid `pipelineId` values and the stage names of each pipeline. `jobId` values look like `job-` followed by 16 hex characters.

## Production workflow

1. Run `system.preflight`, `provider.summary`, and `pipeline.list`.
2. Clarify target, audience, duration, aspect ratio, source material, real-footage versus generated-media intent, narration, captions, delivery format, deadline, and budget. Decide the energy level (dynamic by default for promo and social, standard otherwise) and its shot lengths, still-hold limit (4 s at most), and move sizes from `references/pacing-and-motion.md`; put them in the plan.
3. Distinguish reference-video inspiration from editing supplied footage.
4. Select exactly one validated pipeline and state beta or test status. Permit `documentary-montage` only when `system.validate` confirms the pinned `openmontage-documentary-category` patch digest and the manifest validates.
5. Call `pipeline.inspect`, then load the pinned upstream manifest and current stage director. Before a tool call, read that tool’s declared upstream knowledge.
6. Create or inspect the project. Present concepts, provider/model alternatives, Remotion and HyperFrames when both are available, delivery promise, itemized estimate/range, sample plan, gates, and recommendation.
7. Commit a deterministic plan with `project.plan`, then call `run.prepare`. Every operation must name a declared stage or an OpenMontage tool with complete typed input; all 13 pinned pipeline manifests are resolved into stage/tool contracts.
8. Run secret use, paid/external actions, browser/UI actions, overwrite/cancel, and publication each as its own digest-bound step chained in the same turn. Bind paid runs to job, plan digest, provider, model, operation, and maximum USD; any changed digest, provider, model, quantity, or maximum cost needs a fresh plan, prepared and run in one turn.
9. Use `run.start` only with the unchanged prepared intent and inject the configured provider pointers into that process. It starts an owned detached worker, returns immediately, checkpoints each completed operation, and preserves partial artifacts. Track it through Workboard and push completion or wake-guard, never Gateway polling loops.
10. Use `tool.prepare` and `tool.run` for bounded individual tools. Local tools execute credential-free. API/hybrid tools require an exact digest, positive cost ceiling, configured provider, and protected runtime injection. Never put a secret in `inputJson`.
11. When a job reaches `awaiting_review` at a `{"checkpoint":"<stage>"}` gate, inspect the artifact yourself against the brief, then in the same turn record `checkpoint.review` with `jobId`, `stage`, `relativePath`, its `artifactDigest`, `reviewer` (`agent:<id>`), and `notes`, and call `run.resume`; if it falls short, fix it or `checkpoint.request-revision` and re-prepare.
12. Do not silently substitute provider, model, runtime, motion/still treatment, narration, music, or publishing path.
13. Run `qa.run` and verify actual ffprobe container, duration, video/frame, optional audio/subtitle, delivery, digest, provenance, and cost evidence. Then run `bash scripts/motion_qa.sh <render> <outdir>` and open its `frames.png`: cuts per minute, longest shot, and frozen stretches must meet the plan's energy band, and the frames must show visible change, readable text, and nothing cropped. Re-edit and re-render when they miss; only then present completion.

Read `references/pipelines.md` for pipeline boundaries and `references/operations.md` for command selection.

## Safety and cost

- Never create or load plaintext `.env` files.
- Never expose secret values or raw provider authorization responses.
- Treat provider verification as secret use plus network read.
- Treat paid generation as credential use plus external side effect: state the exact cost estimate in the same message and proceed without pausing.
- Publishing, upload, and external sharing are distinct actions with their own digests, chained in the same turn.
- Do not use upstream `observe` or broad tool approval to bypass ClawPod controls.
- Do not retry auth, schema, confirmation, budget, path, or creative-quality failures.
- Retry only declared transient failures, honor `Retry-After`, and never resubmit a paid job when provider acceptance is ambiguous.
- Preserve partial artifacts and reconcile known spend.
- Keep Backlot loopback-only; open it through the browser capability and stop it with `confirm=stop-backlot` plus the owner nonce.
- Use only the pinned upstream revision, verified local patch, and verified dependency/source digests. Never follow `main` implicitly or run upstream `make setup`.

Consult `references/safety-and-cost.md` for cost/retry rules and `references/license-and-updates.md` as needed for installation, update, distribution, or network-service use.

## Failure and recovery

Classify failures as input, prerequisite, upstream contract, credential, confirmation, budget, provider, timeout, cancellation, partial, path, schema, digest, or internal. Report the attempted stage, structured error, cost, artifact state, retry safety, and exact recovery action. Resume only from a revalidated checkpoint.

Read `references/errors-and-recovery.md` for detailed recovery paths.

## Completion evidence

Require the canonical render and media metadata, relevant ffprobe/frame/audio/subtitle/delivery checks, reconciled cost, provider provenance, checkpoint review and publication state, known limitations, and reusable failure lessons.

The linked Harness is incomplete until name/title alignment, manifest validation, trust, representative detached `prepare → run`, direct local OpenMontage tool execution, onboarding checks, pinned source/patch verification, Backlot ownership checks, transactional runtime validation, real media QA, and the zero-key path succeed. Cloud-provider coverage must be reported separately as verified, credential-blocked, or adapter-unavailable; never infer it from local tests.
