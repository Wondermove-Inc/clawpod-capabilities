---
name: "clawpod-image-studio"
description: "Use when the user wants an image generated or edited by an AI model (photo, illustration, product shot, campaign visual) or image results compared or checked. For slide decks use frontend-slides; for video use clawpod-video-studio."
---

# ClawPod Image Studio

Use the linked `clawpod-image-studio` Harness v0.6.0. Treat the Skill and Harness as one installation unit with the canonical title **ClawPod Image Studio**.

## What runs today

- **Live:** OpenAI image generation (`gpt-image-1` by default; another OpenAI image model name is accepted, and its estimate carries a `pricingStale` warning).
- **Not live:** Recraft, Vertex Imagen, and BFL FLUX can be bound and estimated but have no transport; `request.validate` returns `liveRunnable: false`. Editing, masks, and reference images are not wired either. Say so plainly when asked, and offer: generate with OpenAI, then composite the supplied photo, logo, or text with ImageMagick (`references/finishing.md`).
- Route to OpenAI unless the user names another provider. Never substitute a provider or model silently.

## Onboarding

The only human step is supplying `OPENAI_API_KEY` through protected secret tooling (never chat, argv, files, logs, or child prompts); it reaches the harness as a runtime environment value. Nothing else is required before generating: no binding, onboarding interview, or verification. Optional: `connection.bind` records a pointer, and `connection.verify` does a free model-readiness read. Both report `connected`, `configured_unverified`, `deferred`, or `revoked`. See `references/onboarding.md`.

## Calling the Harness

Call the Harness through the `cli_harness` tool: `{"action":"harness.run.prepare","name":"clawpod-image-studio","command":"<command>","input":{...}}`, then the identical call with `"action":"harness.run"` and the returned `approvalIntentHash`. Each line below is `<command>  <input>`, where `command` is the manifest key. `inputJson` is a JSON **string**. A missing required field is rejected with `accepted` and `required` listed. An unknown field is ignored, with a warning.

```text
provider.list  {"inputJson":"{}"}
request.estimate  {"inputJson":"{\"prompt\":\"Studio product photo of a ceramic mug on a walnut table\",\"output\":\"mug.png\",\"count\":1,\"options\":{\"size\":\"1024x1024\",\"quality\":\"medium\"}}"}
job.start  {"inputJson":"{\"prompt\":\"Studio product photo of a ceramic mug on a walnut table\",\"output\":\"mug.png\",\"count\":1,\"options\":{\"size\":\"1024x1024\",\"quality\":\"medium\"}}"}
image.compare  {"inputJson":"{\"prompt\":\"Ceramic mug, morning light\",\"output\":\"mug.png\",\"legs\":[{\"options\":{\"quality\":\"low\"}},{\"options\":{\"quality\":\"medium\"}}]}"}
job.status  {"inputJson":"{\"jobId\":\"job_0123456789abcdef0123456789abcdef\"}"}
job.collect  {"inputJson":"{\"jobId\":\"job_0123456789abcdef0123456789abcdef\"}"}
```

- Request fields: only `prompt` and `output` are required. A relative `output` lands under the artifact root; an absolute path is written as given. Optional: `provider`, `model`, `count`, `format`, `purpose`, `features`, `options`, `maxUsd`, `inputs`/`mask` (editing has no live transport). `options` go to OpenAI unchanged (`size`, `quality`, `background`, `output_format`, `output_compression`, `moderation`, …), and OpenAI decides what it accepts.
- Nothing is refused locally for cost, policy, approval, or digests. An estimate above `maxUsd`, a changed `preparedDigest`, or an unknown field comes back in `warnings`; mention them in the report. `jobId` values look like `job_` followed by 32 hex characters.

## Making an image

1. Pin down the brief: subject, use and channel, target aspect and pixel size, text that must appear, brand colours, references, real people or products, deadline, budget.
2. Write the prompt with `references/prompting.md`: the template, the size and quality table, and the worked briefs. Put the crop plan and empty text areas in the prompt. Never ask the model for Korean or exact text, logos, or product labels; add them afterwards.
3. `job.start` with the request (set `options.size` and `options.quality`) → `job.status` until terminal → `job.collect`. `request.estimate` is an optional cost preview. Use `image.generate` when a synchronous call is fine. To explore, run `count` 2–4 at `low`, then render the chosen direction at `medium` or `high`.
4. Look at the result once at full size against the brief (subject, composition, stray fake text, hands and edges). If something is clearly wrong, change the one thing in the prompt that names it and run again; otherwise move on. Use `montage` or `contact_sheet.create` to compare variants.
5. Finish with `references/finishing.md`: crop to the target aspect, add Korean text in Noto Sans CJK KR on a darkened area, composite the supplied logo or product, export. Then deliver. `identify` or `artifact.inspect` can confirm size and hash if useful.

For a multi-shot campaign with briefs, shot lists, candidate review, masters, and packaged delivery, follow `references/professional-production.md`.

## Safety and paid retries

See `references/safety.md`. OpenAI's own moderation decides what it renders; pass its refusal through with the reason.

- Do not make non-consensual intimate imagery, sexual content involving minors, or deceptive impersonation.
- Never automatically retry after possible paid acceptance. OpenAI timeout, connection loss, 5xx, malformed success response, and result-download failure are ambiguous or already accepted. Mark billing state accordingly and reconcile the original request ID when available. A fresh run, when the user wants one, is just another call.
- Report every `warnings` entry (cost above `maxUsd`, stale price, changed intent, unrecognized output) with the result instead of stopping.

## Completion

Report provider/model, operation, artifact paths and hashes, dimensions/MIME, provenance, warnings, estimate and provider-reported billed cost when available (otherwise mark cost unreconciled), retry safety, and remaining limitations. OpenAI works as soon as `OPENAI_API_KEY` is injected. The other providers have no transport in this harness yet.

For professional productions also report project/shot IDs, selected and master
hashes, revision-plan exceptions, approvals you recorded, QA/critic warnings,
contact-sheet manifest digest, delivery manifest and package digests, durable
destination, and publication state. State plainly that stochastic generation
cannot guarantee identity, product, logo, typography, palette, or style consistency.
