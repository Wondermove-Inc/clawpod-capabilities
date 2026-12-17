# Operations

For one local PNG/JPEG/PPM/PGM image with no custom export or remote review, use one `ocr.quick` invocation. It returns text (one OCR line per line), confidence, `coverage`, `reviewRequired`, `reviewReasons`, cache state, source digest, dimensions, engine/language, validation, and raw-preservation state while retaining a completed job/result.

Use `document.inspect → ocr.prepare → ocr.start → result.validate` for PDFs, multi-page work, layout tooling, or recovery. Use detached jobs for multi-page or uncertain-duration work.

## OCR result report

Use `report.create` after OCR completes. Pass `jobIds` as one comma-separated string of 1–50 unique job IDs, plus matching owner, bounded `outputRoot`, relative `.docx` output, optional `documentId`, and `securityLabel`. The command refuses malformed, duplicate, foreign, incomplete, missing-result, source-mismatched, oversized, escaping, symlinked, or existing outputs.

The report is Korean-first (A4, Malgun Gothic): summary with per-file verdict on page 1, then per file the extracted text, corrected text when present, and the original image at full width; Appendix A holds raw OCR with digests. A file is `통과` only when confidence ≥ `threshold` (default 0.75) and coverage ≥ 0.8; pages without a coverage value (other than text-layer PDF pages) are `검토 필요`. Presentation keeps OCR line boundaries and turns `label: value` lines into two-column rows; tokens are never changed. `result.json` is never changed.

For tables use `references/table-to-word.md` instead of the report.

For optional remote review use `review.export-low-confidence → review.prepare → review.start → correction.inspect → correction.apply`. The intent digest binds exact source/page-image details. Raw OCR remains canonical evidence.