# Test plan and evidence

Planned fixture tests cover credential providers, recursive redaction, one-call mutations with optional dry-run, warnings instead of local gates, tenant isolation, rate-limit retry, timeouts and ambiguous mutation commits, stable partial-failure errors, command inventory, and real CLI subprocess behavior. No test accesses Atlassian Cloud.

Run `pytest -q harnesses/atlassian/tests` and `python scripts/validate.py`. Final results are recorded in the implementation commit report.

## 0.3.5

- `redact()` split into masking (unbounded, applied to all response data including paginated results) and `diagnostic()` (masked + 512-char bound, error messages only). New tests prove a 5000-char field and a 4096-char response field round-trip intact through `execute`, paginated items are masked, and diagnostics stay bounded.
- Repaired two stale pre-existing tests: `test_secretrefs_metadata_contract` pinned version 0.3.1 (failing since 0.3.2), and the suite was never collected by CI (pytest-style; CI runs unittest discover). Run locally: 37 passed, 1 skipped (capsys).

## 0.3.10

- Removed local gates: dry-run→confirm token flow, transfer-root/symlink/size gate on uploads, file-permission refusals, HTTPS-only site URLs, timeout/retry/pagination/batch upper caps, batch stop after an auth failure, OAuth scope pre-checks, smoke-read failure blocking credential save, non-loopback DevTools refusal, fixed 127.0.0.1 callback path, consent-page scope verification refusals, 600 s OAuth cap. Each is now removed or a `warnings` entry; one regression test per gate.
- Fixed: a long inline `--batch` JSON crashed (`File name too long`) before parsing.

## 0.4.0

- `test_api.py` (unittest, loopback mock) covers `api.request`, `api.run`, paging styles, downloads without the credential on another host, error texts, masking, write retries, and that the generator reproduces the committed manifest. Run `python3 -m unittest harnesses/atlassian/tests/test_api.py`.
