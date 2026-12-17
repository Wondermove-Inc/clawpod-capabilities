# ClawPod Image Studio

CLI Harness for OpenAI Images, with Vertex Imagen, BFL FLUX, and Recraft available for binding and estimates. Version 0.6.0 removes the local gates: `image.generate`, `image.compare` and `job.start` run in one call with only `prompt` and `output`. No connection record, prepared digest, cost ceiling, expiry, policy labels, confirmation, or non-billable flag is required. Concerns (estimate above `maxUsd`, a changed prepared intent, a past `expiresAt`, unknown fields, a plaintext key, an unrecognized output format) come back in the envelope's `warnings`, and the call proceeds. OpenAI options pass straight through, and OpenAI decides what it accepts. Version 0.5.0 routes to OpenAI unless a provider is named, accepts any OpenAI image model name, prices OpenAI by size and quality, and draws contact sheets as a grid of the real images.

## Generating

`image.generate` sends one `POST /v1/images/generations` with the runtime `OPENAI_API_KEY` and a 110-second timeout (inside the Gateway's 120 s run limit; use `job.start` for slower work). It accepts base64 results and HTTP(S) result URLs. Relative `output` paths land under `<root>/artifacts`; absolute paths are written as given. Artifacts carry MIME type, dimensions when detectable, SHA-256, and provenance.

`request.validate`, `request.estimate` and `request.prepare` are optional previews. If you pass a `preparedDigest` to a run, a mismatch is only a warning: the request in the run is what executes.

`image.compare` takes `legs` directly (any number) and prepares and runs them in one call. An `aggregateDigest` from `request.prepare` also works.

Provider errors are passed through with clear codes: 401/403 → `PROVIDER_AUTH_FAILED`, 429 → `PROVIDER_RATE_LIMITED`, other 4xx → `PROVIDER_REJECTED`. A timeout, connection loss, 5xx or malformed success after submission is `BILLING_AMBIGUOUS` and is never retried automatically. Bindings and estimates work for Vertex, BFL and Recraft, but this harness has no transport for them and says so (`NETWORK_DISABLED`). Editing (`image.edit`) has no live transport either.

## Detached OpenAI generation

`job.start` takes the same request plus an optional `timeoutSeconds` (any positive integer, default 600) and returns a `jobId` after a short worker bootstrap. `job.status` and `job.collect` are local and credential-free. They never resubmit. Starting the same request again starts another paid run, with a warning that names the earlier job.

## Professional studio

The local Studio commands cover a production path:

`project.create` → `brief.save` → `brief.approve` → `shot.compile` →
`generation.register`/`candidate.register` → `qa.evaluate` → `critic.input` →
`select.record` → `revision.plan` → `finish.record` → `master.approve` →
`contact_sheet.create` → `delivery.prepare` → `delivery.package` → `audit.verify`.

Every step is optional, so skip what the job doesn't need. Brief, shot, QA, critic and approval checks are advisory: missing fields, a missing approval, failing QA or changed bytes become warnings. `expected*Revision` fields are optional optimistic-concurrency checks. Registration reads relative paths under `<root>/artifacts` or `<root>/studio/inputs`, or any absolute path. `delivery.package` creates the durable root if it does not exist.

All commands accept `--input-json OBJECT` and optional `--root PATH`, and return one JSON envelope with secrets redacted. Tests use injected HTTP openers and `mock-*` modes, never provider calls.
