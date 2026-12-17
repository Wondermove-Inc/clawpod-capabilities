# Harness operations

The Harness reads JSON through explicit input roots and writes beneath explicit, already-existing output roots (any directory; symlinks are followed). In the Gateway contract only `inputRoot` and `outputRoot` are path arguments. `snapshot`, `manifest`, `output`, `capture`, `sources`, `claims`, and `bundle` are relative-name strings, preventing Gateway path normalization from turning them into rejected absolute paths. Root/name pairs must be complete and a child name is relative to its root (use another root to write elsewhere). Existing outputs are kept unless `overwrite` is true. No host, port, size, or count is blocked by the Harness; `maxBytes` applies only when you pass it.

- `source.fetch`: any HTTP(S) `url` (localhost, private hosts and any port included; URL credentials are sent as Basic auth with warning `URL_CREDENTIALS_SENT`), optionally `outputRoot` plus `snapshot`; the latter stores an exact `<snapshot>.bytes` file and a JSON source record.
- `source.batch`: `inputRoot` plus a nonempty URL `manifest`; when output is requested, every successful item receives a deterministic exact-byte snapshot path. Any failed item returns `PARTIAL_FAILURE` while retaining successes and listing exactly which snapshots were written.
- `source.import`: `inputRoot` plus local `capture`; optional `sourceUrl` is syntax-checked without live DNS for offline use. Output stores exact bytes and the source record.
- `bundle.build`: source and claim JSON inputs plus explicit output. It always writes the JSON bundle and escaped Markdown (claims, evidence, exact quotes and lines, contradictions, issues, warnings, source metadata, URLs, hashes, snapshot inventory) and returns `valid`, `issues`, and `warnings`; findings never block the write.
- `bundle.validate`: `inputRoot` plus `bundle`, optionally `asOf` for future-date checks. It performs no network requests and rechecks referenced snapshots.
- `bundle.inspect`: read-only summary.

A URL manifest is `{ "urls": ["https://…"] }`. `bundle.build` takes two files, each an object with one list (a bare list is rejected with `MALFORMED_INPUT`):

```json
{"sources": [ <the "source" record from source.fetch/source.import, unchanged>, … ]}
```

```json
{"claims": [{"id": "c1", "text": "2025년 최저임금은 시간당 10,030원이다.", "status": "verified", "confidence": "high",
  "evidence": [{"sourceId": "<sources[].id>", "startLine": 12, "endLine": 12, "quote": "<exact text of lines 12-12>"}],
  "contradictions": [{"claimId": "c4", "reason": "다른 기준일의 수치"}]}]}
```

`contradictions[].claimId` must be the string ID of another claim in the same file. Claims use closed statuses `supported`, `verified`, `unsupported`, `unresolved`, or `conflicted`; a supported/verified claim with no valid evidence gets warning `SUPPORTED_WITHOUT_VALID_EVIDENCE`; `conflicted` passes only when it and at least one claim in its `contradictions[]` both carry valid evidence (reported as warning `CONFLICTED_CLAIM_RECORDED`); `unresolved` is always reported as issue `UNRESOLVED_CLAIM`. `confidence` is optional: `high`, `medium`, `low`, or a number 0-1. Pages starting with `<meta charset>` or `<meta http-equiv>` import normally. Evidence quote text must exactly equal the normalized `startLine` through `endLine` span.

No search provider is included. For JavaScript-only pages, use OpenClaw browser capture, save the readable text under a declared input root, then import it. The Harness validates deterministic evidence integrity, not semantic truth.
