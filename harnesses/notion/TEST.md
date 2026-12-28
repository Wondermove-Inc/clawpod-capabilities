# Test

The focused suite rejects unsupported `argMap.valueType` values, invalid boolean flags/path roles, and structured inputs that are not mapped through scalar string transport.

Run:

```text
python3 -m pytest -q harnesses/notion/tests
python3 -m unittest harnesses/notion/tests/test_api.py
python3 harnesses/notion/tests/onboarding_smoke.py
python3 scripts/sync_registry.py --check
python3 scripts/validate.py
```

Tests use deterministic adapter fixtures and loopback mock HTTP only. They cover login/MFA/secret-capture/CAPTCHA handoffs, former approval gates that no longer wait, one-call writes, advisory allowedRoots warnings, no local size/bound/path refusals, workspace and 403/404 root failures, revision/restart/cancel/timeout behavior, redaction, pure plan/status, and API errors. No test contacts Notion or uses a real credential.
