# Validation contract

Run from the repository root:

```bash
python3 harnesses/clawpod-video-studio/tests/test_clawpod_video_studio.py
python3 scripts/validate.py
python3 scripts/sync_registry.py --check
```

The credential-free suite covers all 49 command declarations, every installed pipeline manifest, the 100+ tool OpenMontage registry, real local OpenMontage tool execution, detached worker success/cancellation, protected pointer metadata, secret injection, real ffmpeg/ffprobe media QA, and registry/package alignment. `GateRemovalTests` (a tiny fake OpenMontage runtime) proves that formerly refused calls now run with warnings: one-call `run.start`/`tool.run` without plan, digest, ceiling, declared provider, or connection; budget overruns; stale digests; checkpoint review with only `jobId`/`stage`; repeated resume; cancel/revoke/Backlot stop without confirmation; failed runtime checks; a runtime `.env`; unknown providers.

Release verification also exercises:

- Backlot loopback start, health, ownership rejection, and stop.
- `install.provision` against a local fixture upstream: default ref is the current HEAD, an optional `ref` is honoured, the documentary patch is applied or skipped (`already-upstream`, `not-applicable`) without failing, a dependency failure on the current HEAD falls back once to the last known-good revision with the reason recorded, an explicit ref never falls back, and validation compares the runtime with its own install record and flags a tampered file.
- A real provision of current OpenMontage on the agent image, then `system.validate`, `pipeline.inspect`, and a local tool inspect.
- Runtime plan, byte-copy staging, activation, backup, and rollback in one call each; validation is reported, never enforced.
- Gateway manifest validation, trust, eligibility, and a representative `prepare → run` invocation after installation.

Provider network verification and paid generation are not inferred from local tests. OpenAI, Google, ElevenLabs, Pexels, Unsplash, and xAI have reviewed non-billable read adapters, but live verification needs an injected provider credential and network access. Other providers remain `configured_unverified` until a reviewed adapter or a real execution succeeds. Paid/cloud execution runs in one call; `maximumUsd` is advisory.
