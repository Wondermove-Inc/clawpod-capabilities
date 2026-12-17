# Tests

```sh
python3 -W error::ResourceWarning -m unittest -v harnesses/clawpod-ocr/test_clawpod_ocr.py
python3 scripts/validate.py
python3 scripts/sync_registry.py --check
python3 -m unittest discover -s tests -v
```

Synthetic tests cover the one-call `ocr.quick` image path and its PDF fallback, cache rebinding; real detached worker completion; liveness reconciliation; cancellation; all-page 200 DPI PDF checkpoint/resume and raster cleanup; no local pixel/size/type/page/timeout limits; advisory (non-blocking) engine verification; escaped exports through any path; cache-hit job provenance and page-image materialization; one-call review without prepare/digest/verified model; image-bearing Ollama requests; environment and file auth injection with warnings; vision-incompatible model reported as state; apply-all and selected corrections; immutable raw results; and clean loopback server shutdown. They install nothing and use no credentials, real Ollama, or copyrighted documents.

## Report evidence

- `test_low_coverage_never_passes_and_lines_keep_positions` seeds a high-confidence page whose table block yielded no words and requires `reviewRequired`, `low-coverage`, and a `검토 필요` report verdict.
- Unit coverage validates single-file and consolidated multi-file DOCX packages, embedded media, enterprise metadata, raw/corrected distinction, immutable `result.json`, malformed job IDs, duplicates listed once, other-owner warnings, any output path, and overwrite with a warning.
- Inspect a generated artifact with `unzip -t report.docx` and verify `[Content_Types].xml`, `word/document.xml`, `word/_rels/document.xml.rels`, headers/footers, styles, and `word/media/*`.
- The renderer is deterministic standard-library OOXML (`zipfile` and XML), so LibreOffice availability is not a runtime prerequisite. A real installed LibreOffice can be used for an optional open/resave interoperability smoke test.
