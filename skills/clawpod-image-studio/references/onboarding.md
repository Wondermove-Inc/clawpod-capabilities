# Onboarding

## What is needed

Only the provider key, supplied through protected secret tooling and injected at runtime. Never ask for a plaintext key in chat. Questions about uses, budget, rights, or publication are optional context; they never hold up a run.

## Provider credentials

- OpenAI: protected `OPENAI_API_KEY` binding.
- BFL: protected `BFL_API_KEY` binding.
- Recraft: protected `RECRAFT_API_KEY` binding.
- Vertex: ADC/OAuth/service account (or an API key) with project and location.

`connection.bind` and `connection.verify` are optional. `connection.bind` stores pointer metadata; if it is given a plaintext key, it stores only the hash and warns. Report `connected`, `configured_unverified`, `deferred`, or `revoked` when asked.

## One call

Generation, comparison, and jobs each run in one call. Prepared digests are optional previews.