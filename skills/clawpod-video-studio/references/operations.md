# Operation selection

`system.preflight` and `system.validate` report whether the runtime still matches its install record (`.clawpod-runtime-lock.json`). Every check is advisory: commands run anyway and list failed checks in `warnings`.

Use `project.create`, then `run.start` with `operations` (one call), or `run.prepare` followed by `run.start`. Each operation is one of:

- a stage name (undeclared names are kept with a warning),
- an optional `{checkpoint: stage}` pause,
- a typed OpenMontage tool call with optional provider/model/timeout/`maximumUsd`.

`run.start` snapshots the intent into the job. `project.plan`, `providers`, `maximumUsd`, `intentId`, and `planDigest` are optional; a stale digest, a total above `maximumUsd`, or a provider that differs from the tool's declared one is a warning. Provider secrets come from `connection.configure` bindings or the same-named environment variable; a missing one is a warning and the provider decides. Jobs checkpoint every completed operation, reconcile tool-reported cost (spend above `maximumUsd` is recorded in the job's `warnings`), pause in `awaiting_review` only at explicit checkpoint operations, detect lost or PID-reused workers, and preserve partial artifacts. Resume works from `awaiting_review`/failed/cancelled state.

`checkpoint.review` records the agent's own review (`jobId` and `stage` required; `relativePath`, `artifactDigest`, `reviewer`, `notes` optional) and the agent resumes in the same turn.

Use `stage.prepare/validate/commit` for Skill-produced stage artifacts. `tool.run` runs one OpenMontage tool in one call (`tool.prepare` previews; its `toolDigest` is optional). Paths may be project-relative, absolute, or outside the project. Raw ffmpeg arguments are passed as given. There is no tool timeout unless `timeoutSeconds` is set.

`qa.run` reports real ffprobe metadata (container, duration, streams, audio, subtitles, delivery extension, size, digest) as `passed`/`failed`; it never stops delivery.

Backlot is optional. `backlot.start` owns the exact process identity; `backlot.stop` stops it (never a reused PID). Browser opening remains delegated to the browser capability or the Compute tool.

`install.provision` builds the managed runtime from scratch in the background. It tracks current OpenMontage: a shallow fetch of the default-branch HEAD, or of the optional `ref` (branch, tag, or full commit SHA) in `inputJson`. The documentary patch is applied when it still applies and otherwise skipped and recorded (`already-upstream` or `not-applicable`). A `.clawpod-venv` is installed from that revision's own `requirements.txt` (with `PIP_USER` disabled) and `remotion-composer` with `npm ci --ignore-scripts` (`npm install` when it has no lockfile). The resolved commit, tree, source digest, patch status, LICENSE digest, Python environment, and npm lock digest are written to `.clawpod-runtime-lock.json`, then the runtime is validated and atomically activated with the previous runtime kept as backup. If the current HEAD fails at the dependency or validation step, provisioning retries once with the last known-good revision (`c36e412`) and its packaged hash-locked `requirements.lock`, and records why under `installed.fallback`. Progress, errors, and the installed commit appear under `provision` and `installed` in `install.inspect`; `system.version` also reports the installed commit. The Python environment check compares the installed distributions (excluding pip, setuptools, wheel) with the recorded environment and lists anything missing or unexpected.

`install.plan-update` hashes the source surface (with Git, tracked and non-ignored files only). `install.apply-update` takes `sourcePath` (or a `planDigest` from `install.plan-update`, or the current runtime) in one call, stages by byte-copy without `.env` (keeping Git metadata), writes a fresh install record, activates, and keeps the previous runtime as backup; validation results are reported, not enforced. `install.rollback` swaps the backup back in one call and reports its validation.
