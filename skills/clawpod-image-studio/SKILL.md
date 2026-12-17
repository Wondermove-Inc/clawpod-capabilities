---
name: "clawpod-image-studio"
description: "Use when the user wants an image generated or edited by an AI model (photo, illustration, product shot, campaign visual) or image results compared or checked. For slide decks use frontend-slides; for video use clawpod-video-studio."
---

# ClawPod Image Studio

Use the linked `clawpod-image-studio` Harness v0.5.0. Treat the Skill and Harness as one installation unit with the canonical title **ClawPod Image Studio**.

## What runs today

- **Live:** OpenAI image generation (`gpt-image-1` by default; another OpenAI image model name is accepted, and its estimate carries a `pricingStale` warning).
- **Not live:** Recraft, Vertex Imagen, and BFL FLUX can be bound and estimated but have no transport; `request.validate` returns `liveRunnable: false`. Editing, masks, and reference images are not wired either. Say so plainly when asked, and offer: generate with OpenAI, then composite the supplied photo, logo, or text with ImageMagick (`references/finishing.md`).
- Route to OpenAI unless the user names another provider. Never substitute a provider or model silently.

## Onboarding

Immediately after installation, say: **"ClawPod Image Studio is installed but not yet connected."** Then run `provider.list`, `provider.requirements`, and `onboarding.interview`, and ask in small groups about intended uses, budget per request, data and rights constraints, and publication plans (`references/onboarding.md`). Capture `OPENAI_API_KEY` with protected secret tooling only (never chat, argv, files, logs, or child prompts); supplying the key is the only human step. Bind it with `connection.bind` (safe pointer metadata only), inject it as a protected runtime environment value with identical `secretRefs` for prepare and run, and call `connection.verify` with `nonBillable: true` (a model-readiness read, never a generation). Report each provider as `connected`, `configured_unverified`, `deferred`, or `revoked`. Vertex keeps its ADC/OAuth/service-account lifecycle.

## Calling the Harness

Call the Harness through the `cli_harness` tool: `{"action":"harness.run.prepare","name":"clawpod-image-studio","command":"<command>","input":{...}}`, then the identical call with `"action":"harness.run"` and the returned `approvalIntentHash`. Each line below is `<command>  <input>`, where `command` is the manifest key. `inputJson` is a JSON **string** whose fields are exactly those the command accepts; a rejection lists `accepted` and `required`.

```text
provider.list  {"inputJson":"{}"}
request.validate  {"inputJson":"{\"prompt\":\"Studio product photo of a ceramic mug on a walnut table\",\"output\":\"mug.png\",\"provider\":\"openai\",\"count\":1,\"options\":{\"size\":\"1024x1024\",\"quality\":\"medium\"},\"safetyPolicy\":\"standard\",\"rightsPolicy\":\"owned-or-licensed\",\"publicationPolicy\":\"internal\"}"}
request.estimate  {"inputJson":"{\"prompt\":\"Studio product photo of a ceramic mug on a walnut table\",\"output\":\"mug.png\",\"provider\":\"openai\",\"count\":1,\"options\":{\"size\":\"1024x1024\",\"quality\":\"medium\"},\"safetyPolicy\":\"standard\",\"rightsPolicy\":\"owned-or-licensed\",\"publicationPolicy\":\"internal\"}"}
job.status  {"inputJson":"{\"jobId\":\"job_0123456789abcdef0123456789abcdef\"}"}
job.collect  {"inputJson":"{\"jobId\":\"job_0123456789abcdef0123456789abcdef\"}"}
```

- Request fields: `prompt` and `output` (a relative path) are required; `safetyPolicy`, `rightsPolicy`, and `publicationPolicy` are short policy labels and must be present before validation passes. Optional: `provider`, `model`, `count`, `format`, `purpose`, `features`, `options` (`size`, `quality`, `background`, `output_format`, `output_compression`, `moderation`), and `inputs`/`mask` (accepted, but editing has no live transport).
- `request.prepare` adds `maxUsd` (at least the estimate) and a future `expiresAt` (`legs` only for a 2–4-way compare) and returns the digests `job.start` needs; pass them through unchanged. `jobId` values look like `job_` followed by 32 hex characters.

## Making an image

1. Pin down the brief: subject, use and channel, target aspect and pixel size, text that must appear, brand colours, references, real people or products, deadline, budget.
2. Write the prompt with `references/prompting.md`: the template, the size and quality table, and the worked briefs. Put the crop plan and empty text areas in the prompt. Never ask the model for Korean or exact text, logos, or product labels; add them afterwards.
3. `request.validate` → `request.estimate` → `request.prepare` (set `options.size` and `options.quality`; `maxUsd` at least the estimate, with headroom when `pricingStale`) → `job.start` with the unchanged prepared fields and digests → `job.status` until terminal → `job.collect`. Run these in one turn; a provider that passed onboarding needs no further approval. Use `image.generate` only when a synchronous call is required. To explore, prepare `count` 2–4 at `low`, then render the chosen direction at `medium` or `high`.
4. **Look at every result.** Open each image at full size with the image tool and check it against the brief: subject and product details, composition and the empty areas, crop safety, stray letters or fake text, hands, eyes and edges, colours. If it fails, change one thing in the prompt that names the defect and prepare a new run. Compare variants side by side with `montage` or `contact_sheet.create`, and open the sheet.
5. Finish with `references/finishing.md`: crop to the target aspect, add Korean text in Noto Sans CJK KR on a darkened area, composite the supplied logo or product, export. Open the finished file again and check text, crop, and pixel size with `identify`.
6. `artifact.inspect` each delivered file (decode, MIME, dimensions, SHA-256, provenance). Store durable deliverables only under the configured shared-storage artifact root.

For a multi-shot campaign with briefs, shot lists, candidate review, masters, and packaged delivery, follow `references/professional-production.md`. Treat publication or external sharing as its own prepared action in the same turn.

## Safety and paid retries

Read `references/safety.md` before real-person work, public-figure or political imagery, copyrighted/trademarked references, adult content, high-impact use, or publication.

- Require separate rights, consent, safety, and publication decisions.
- Block non-consensual intimate imagery, sexual content involving minors, deceptive impersonation, credential imagery, and unlawful use.
- Provider acceptance is not publication approval.
- Never automatically retry after possible paid acceptance. OpenAI timeout, connection loss, 5xx, malformed success response, and result-download failure are ambiguous or already accepted. Mark billing state accordingly and reconcile the original request ID when available.
- Retry only a documented pre-acceptance non-billable transport failure. A new paid submission needs a fresh estimate, prepared and run in one turn.
- Stop on changed intent, changed secret binding, budget overrun, safety rejection, path escape, corrupt output, or provider-contract drift. A stale price is a warning: report the cost as an estimate.

## Completion

Report provider/model, operation, artifact paths and hashes, dimensions/MIME, provenance and safety state, estimate and provider-reported billed cost when available (otherwise mark cost unreconciled), retry safety, publication state, and remaining limitations. The capability is operational only for providers that passed onboarding and documented verification; otherwise report installed-but-not-connected or configured-unverified.

For professional productions also report project/shot IDs, selected and master
hashes, revision-plan exceptions, hash-bound approvals you recorded, QA/critic status,
contact-sheet manifest digest, delivery manifest and package digests, durable
destination, and publication state. State plainly that stochastic generation
cannot guarantee identity, product, logo, typography, palette, or style consistency.
