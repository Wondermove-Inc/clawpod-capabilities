# Provider onboarding

Run live `provider.requirements`; do not infer availability from installation. Baseline profiles include keyless/local, stock media, image/video gateways, direct video providers, speech/audio, music, and optional local GPU services. Use the providers the user named or already connected; otherwise proceed keyless/local and say how to add others. Permit independent defer/revoke states.

Accept credentials directly and route every value to protected secret storage — supplying the secret is the human step; there is no separate approval pause. Call `connection.configure` with pointer IDs plus the intended environment variable or mode-0600 secret-file variable. Never pass or persist values in `inputJson`, argv, `.env`, ordinary files, logs, artifacts, reports, tests, or child-agent prompts. The agent must use scoped secret resolution/injection only for the verification or execution process at hand.

Built-in non-billable read verification adapters exist for OpenAI, Google, ElevenLabs, Pexels, Unsplash, and xAI. Each runs through the protected secret-use and network-read lanes in the same turn. Record `connected` only after a successful adapter response, `invalid` on an explicit authorization rejection, and `configured_unverified` when no reviewed endpoint exists. Never generate media to verify a credential. Preserve independent `missing_companion_field`, `deferred`, and `revoked` states.

Supported execution profiles include keyless, fal, OpenAI, Google, ElevenLabs, Kling, Runway, HeyGen, Pexels, Pixabay, Unsplash, xAI, Suno, Volcengine, Azure Speech, DashScope, Doubao Speech, Freesound, Higgsfield, Replicate, Modal endpoint injection, Hugging Face, NARA, Coverr, Pond5, and Videvo. Multi-provider selector tools take a `provider`; without one they run without injected secrets (with a warning).

Explain provider network destinations, billing exposure, provider-console revocation, and local binding removal (`connection.revoke`, one call). Installation is not operational cloud readiness. A provider that was never configured can still be used when its same-named environment variable is injected.
