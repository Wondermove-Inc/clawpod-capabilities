# Errors and recovery

Classify failures before retrying:

- Input/contract: `INVALID_ARGUMENT`, `NOT_FOUND`, `CONFLICT` (project exists with another pipeline, or the job is still running), `SCHEMA_VIOLATION`, `UPSTREAM_CONTRACT_INVALID` (unreadable pipeline manifest), `TOOL_NOT_FOUND`.
- Runtime: `RUNTIME_NOT_FOUND`, `PROVISION_FAILED`, `PREREQUISITE_MISSING`.
- Credential/provider: `AUTH_REQUIRED` (only `connection.verify`, which needs the secret), `AUTH_INVALID`, `VERIFIER_UNAVAILABLE`, `PROVIDER_UNAVAILABLE`, `UPSTREAM_TOOL_FAILED`, `UPSTREAM_EXCEPTION`, `UPSTREAM_PROTOCOL_ERROR`.
- Lifecycle: `TIMEOUT` (only when the caller set `timeoutSeconds`), `CANCELLED`, `PARTIAL_FAILURE`, `WORKER_LOST_OR_PID_REUSED`, `BACKLOT_START_FAILED`, `INTERNAL_ERROR`.

Budgets, stale digests, undeclared stages or providers, loose secret-file modes, missing injected secrets, and runtime integrity differences are returned in `warnings` (job warnings for detached runs); the call still runs.

Do not retry input, auth, or schema failures unchanged. Retry retryable network/provider failures and honor provider backoff. Never resubmit a paid request when provider acceptance is ambiguous.

Preserve partial outputs and the completed-operation checkpoint. Report attempted stage/tool, known spend, artifact state, external-side-effect ambiguity, and the recovery action. `run.resume` continues a failed, cancelled, or awaiting-review job from its checkpoint (from the start when none was written).
