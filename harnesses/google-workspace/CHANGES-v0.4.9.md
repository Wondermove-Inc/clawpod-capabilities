# 0.4.9 — never refuse a command locally for OAuth scopes

The harness no longer blocks a call because the credential's scopes look insufficient. It sends the request and lets Google decide; a real 403 still maps to `INSUFFICIENT_SCOPE` with the re-consent remediation. When the scopes look short, the result carries a `SCOPE_MAY_BE_MISSING` warning naming them.
