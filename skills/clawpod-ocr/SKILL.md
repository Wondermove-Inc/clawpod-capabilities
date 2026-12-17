---
name: "clawpod-ocr"
description: "Use when the user wants text extracted from a scanned PDF, photo, or screenshot in Korean or English, or OCR results exported as text, a searchable PDF, or a comparison DOCX. For PDFs that already contain text use pdf."
---

# ClawPod OCR

Use the linked `clawpod-ocr` Harness. Treat the Skill and Harness as one installation unit with the canonical name `clawpod-ocr` and title **ClawPod OCR**. The Harness owns files, OCR processes, jobs, provenance, comparison reports, and correction state.

## Route first

- **Table photo or scan → editable Word table**: follow `references/table-to-word.md`. You read the photo and write cell JSON (rowspan/colspan), `scripts/table_to_docx.py` writes a native Word table and reports arithmetic mismatches and cells Tesseract did not see as advisory findings; optionally render it once and compare with the photo. Page OCR loses table structure, so do not use it to fill cells.
- **Fast local image path**: one image (any format Tesseract reads), immediate text, no remote review. `ocr.quick` on a PDF or text file runs the standard workflow automatically.
- **Standard workflow**: PDFs, multi-page inputs, detached work, exports, recovery, or Ollama review.

## Fast local image path

1. Call `ocr.quick` once with input root, image path, language, owner, and timeout.
2. Reuse verified engine state. Do not repeat onboarding for every image.
3. Read `reviewRequired`/`reviewReasons`. `low-coverage` means Tesseract found text regions it could not read (typical for tables and tilted photos); `low-confidence` means the words it read are uncertain. `coverage-unknown` means the only unread block was the photo background, so coverage cannot be measured. Open the image, fix obvious misses, and say what is missing. Coverage only counts regions Tesseract detected.
4. Return text immediately and preserve the completed job/result so it can feed `report.create`.
5. On failure, report Tesseract's or the system's reason. Read `data.warnings` and mention anything relevant.

## Installation and onboarding

If `tesseract` is missing, install it once per session without pausing: `command -v tesseract || (apt-get update -qq && apt-get install -y -qq poppler-utils tesseract-ocr tesseract-ocr-kor tesseract-ocr-eng tesseract-ocr-osd)`. `ocrmypdf` is optional. `engine.verify` and `system.preflight` are optional checks; OCR runs without them and reports a missing tool or language as a warning or Tesseract's own error. Recommend local-only by default. Ollama remains optional; once its endpoint and secret are configured, use it without per-document pauses. Never persist plaintext tokens.

## Standard OCR workflow

1. Clarify input, languages, sensitivity, output, layout, and review needs.
2. Optionally run `document.inspect` for type, pages, and dimensions. There are no local size, page, pixel, path, or file-type limits; Tesseract and Poppler decide what they can read.
3. Run `ocr.start`; use detached mode for multi-page or long work.
4. Track detached work with jobs, checkpoints, Workboard, and completion events rather than polling loops.
5. Prefer embedded PDF text; rasterize only pages without text at 200 DPI, one page at a time, one worker, `OMP_THREAD_LIMIT=1`.
6. Preserve raw OCR (`result.validate` is an optional check). `result.json` keeps each page's `lines` (text, `bbox` [left, top, width, height], confidence), `coverage`, and `unreadRegions`.
7. Normally finish with `report.create`: a comma-separated `jobIds` string, owner, output root, `.docx` output, document ID, and security label.
8. Use TXT/Markdown/JSON/TSV/hOCR/searchable PDF only when specifically useful.

## OCR result report (DOCX)

`report.create` is local, credential-free, and deterministic. An existing output is replaced (with a warning); source-hash mismatches are shown in the report, not refused. The report is Korean-first, A4, Malgun Gothic:

- Page 1: title, document ID/time/security label, a summary with each file's verdict (`통과` only when confidence **and** coverage pass), reasons for `검토 필요`, then the first file's extracted text.
- Per file: extracted text (line boundaries only, no character changes), a separate corrected section only when `result.corrected.json` exists, then the original image at full text width.
- Appendix A: raw OCR exactly as in `result.json`, with SHA-256, size/pages, language/engine, cache, validation, and raw-preservation state.

Never alter `result.json`. Optionally render a preview copy once and look at page 1: `python3 scripts/preview_font.py report.docx /tmp/preview.docx` then `wordcraft-cli render /tmp/preview.docx p1.png` (the delivered file keeps Malgun Gothic). Read `references/operations.md` for command contracts and `references/errors-and-recovery.md` for recovery.

## Optional Ollama review

Use Ollama for low-confidence page-image review. `review.start` runs in one call (`review.prepare` and its digest are optional). Treat model output as a proposal; `correction.apply` applies the selected IDs/pages, or all corrections when none are given, into a separate corrected result; raw OCR is preserved. Consult `references/safety-and-privacy.md` as needed.

## Safety and completion

- Local OCR and DOCX report generation use no network or credentials.
- Keep source files immutable.
- Never expose private paths, tokens, endpoints, or secret values.
- Retry only safe transient failures and preserve completed pages/results.
- Do not claim handwriting recognition or layout reconstruction beyond evidence; tables go through the table route.

Report completion with the document ID or output file, per-file verdict with confidence and coverage, what you compared against the image, and what remains unverified.
