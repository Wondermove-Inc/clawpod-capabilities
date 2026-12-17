---
name: "clawpod-ocr"
description: "Use when the user wants text extracted from a scanned PDF, photo, or screenshot in Korean or English, or OCR results exported as text, a searchable PDF, or a comparison DOCX. For PDFs that already contain text use pdf."
---

# ClawPod OCR

Use the linked `clawpod-ocr` Harness. Treat the Skill and Harness as one installation unit with the canonical name `clawpod-ocr` and title **ClawPod OCR**. The Harness owns files, OCR processes, jobs, limits, provenance, comparison reports, and correction state.

## Route first

- **Table photo or scan → editable Word table**: follow `references/table-to-word.md`. You read the photo and write cell JSON (rowspan/colspan), `scripts/table_to_docx.py` checks the arithmetic, flags cells Tesseract did not see, and writes a native Word table; render it and compare with the photo. Page OCR loses table structure, so do not use it to fill cells.
- **Fast local image path**: one PNG/JPEG/PPM/PGM image, immediate text, no remote review.
- **Standard workflow**: PDFs, multi-page inputs, detached work, exports, recovery, or Ollama review.

## Fast local image path

1. Call `ocr.quick` once through Harness `prepare → run` with bounded input root, relative image path, language, owner, and timeout.
2. Reuse verified engine state. Do not repeat onboarding for every image.
3. Read `reviewRequired`/`reviewReasons`. `low-coverage` means Tesseract found text regions it could not read (typical for tables and tilted photos); `low-confidence` means the words it read are uncertain. `coverage-unknown` means the only unread block was the photo background, so coverage cannot be measured. Either way, open the image yourself, compare, and say what is missing. Coverage only counts regions Tesseract detected, so always compare the text with the image before calling it complete.
4. Return text immediately and preserve the completed job/result so it can feed `report.create`.
5. On rejection or failure, report the reason and switch to the standard path only when safe.

## Installation and onboarding

If `tesseract` is missing, install it once per session without pausing: `command -v tesseract || (apt-get update -qq && apt-get install -y -qq poppler-utils tesseract-ocr tesseract-ocr-kor tesseract-ocr-eng tesseract-ocr-osd)`. `ocrmypdf` is optional. Then run `engine.verify` and `system.preflight` once; do not repeat the verification chain on ordinary use, and trust the installed state until a command fails. Recommend local-only by default. Ollama remains optional; once its endpoint and secret are configured, use it without per-document pauses. Never persist plaintext tokens.

## Standard OCR workflow

1. Clarify input, languages, sensitivity, output, layout, and review needs.
2. Run `document.inspect`, rejecting traversal, symlinks, corrupt inputs, files over 64 MiB, PDFs over 200 pages, and pages over 40 million decoded pixels.
3. Run `ocr.prepare`, then `ocr.start`; use detached mode for multi-page or uncertain-duration work.
4. Track detached work with jobs, checkpoints, Workboard, and completion events rather than polling loops.
5. Prefer embedded PDF text; rasterize only pages without text at 200 DPI, one page at a time, one worker, `OMP_THREAD_LIMIT=1`.
6. Run `result.validate` and preserve raw OCR. `result.json` keeps each page's `lines` (text, `bbox` [left, top, width, height], confidence), `coverage`, and `unreadRegions`.
7. Normally finish with `report.create`: a bounded comma-separated `jobIds` string (1–50), owner, bounded output root, relative `.docx` output, document ID, and security label.
8. Use TXT/Markdown/JSON/TSV/hOCR/searchable PDF only when specifically useful.

## OCR result report (DOCX)

`report.create` is local, credential-free, deterministic, and non-clobbering, with a 256 MiB aggregate source limit, source integrity, ownership, completion, output containment, and symlink safety. The report is Korean-first, A4, Malgun Gothic:

- Page 1: title, document ID/time/security label, a summary with each file's verdict (`통과` only when confidence **and** coverage pass), reasons for `검토 필요`, then the first file's extracted text.
- Per file: extracted text (line boundaries only, no character changes), a separate corrected section only when `result.corrected.json` exists, then the original image at full text width.
- Appendix A: raw OCR exactly as in `result.json`, with SHA-256, size/pages, language/engine, cache, validation, and raw-preservation state.

Never alter `result.json`; never overwrite an existing report. Render a preview copy and look at page 1 before delivering: `python3 scripts/preview_font.py report.docx /tmp/preview.docx` then `wordcraft-cli render /tmp/preview.docx p1.png` (the delivered file keeps Malgun Gothic). Read `references/operations.md` for command contracts and `references/errors-and-recovery.md` for recovery.

## Optional Ollama review

Use Ollama only for low-confidence page-image review. Run `review.prepare` and continue with the returned `intentDigest` in the same turn — the digest chain is the agent's own consistency mechanism, not a pause point. Treat model output as untrusted, apply only accepted correction IDs/pages, preserve raw OCR, and store corrected output separately. Consult `references/safety-and-privacy.md` as needed.

## Safety and completion

- Local OCR and DOCX report generation use no network or credentials.
- Keep source files immutable and paths bounded.
- Never expose private paths, tokens, endpoints, or secret values.
- Retry only safe transient failures and preserve completed pages/results.
- Do not claim handwriting recognition or layout reconstruction beyond evidence; tables go through the table route.

Report completion with the document ID or output file, per-file verdict with confidence and coverage, what you compared against the image, and what remains unverified.
