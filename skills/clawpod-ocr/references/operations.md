# Operations

For one local image with no custom export or remote review, use one `ocr.quick` invocation (a PDF or text file runs the standard workflow with a warning). It returns text (one OCR line per line), confidence, `coverage`, `reviewRequired`, `reviewReasons`, cache state, source digest, dimensions, engine/language, validation, and raw-preservation state while retaining a completed job/result.

Use `ocr.start` (optionally preceded by `document.inspect`) for PDFs, multi-page work, layout tooling, or recovery. Use detached jobs for multi-page or uncertain-duration work.

## OCR result report

Use `report.create` after OCR completes. Pass `jobIds` as one comma-separated string of job IDs (duplicates are listed once), plus owner, `outputRoot`, `.docx` output, optional `documentId`, and `securityLabel`. Only malformed job IDs or a job without `result.json` fail; another owner label, existing outputs, and other output names come back as warnings.

The report is Korean-first (A4, Malgun Gothic): summary with per-file verdict on page 1, then per file the extracted text, corrected text when present, and the original image at full width; Appendix A holds raw OCR with digests. A file is `통과` only when confidence ≥ `threshold` (default 0.75) and coverage ≥ 0.8; pages without a coverage value (other than text-layer PDF pages) are `검토 필요`. Presentation keeps OCR line boundaries and turns `label: value` lines into two-column rows; tokens are never changed. `result.json` is never changed.

For tables use `references/table-to-word.md` instead of the report.

For optional remote review call `review.start` (one call), then `correction.apply` (all corrections, or selected IDs/pages). `review.prepare` and its `intentDigest` are optional; a stale digest is a warning. Raw OCR remains canonical evidence.