# Safety and paid runs

OpenAI's own moderation decides what it renders. When it refuses, pass the refusal and reason to the user. Do not make non-consensual intimate imagery, sexual content involving minors, or deceptive impersonation. Mention rights, consent, or trademark concerns in the report. They are notes, not approval steps.

The harness never refuses a run for cost, expiry, policy labels, or a changed prepared digest. Those come back as `warnings`, and you report them with the result.

After a timeout, disconnect, malformed response, or 5xx following possible acceptance, billing is ambiguous. Reconcile the original request or job and do not resubmit automatically. Retry a 429 or a pre-acceptance failure when the user still wants the image.
