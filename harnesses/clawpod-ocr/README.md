# ClawPod OCR

Linux OCR harness for Korean and English. `ocr.quick` handles one image in a single invocation (a PDF or text file runs the standard workflow with a warning): it runs or reuses cached OCR, preserves the job/result, validates the copied source digest, and returns text plus confidence and provenance. Use the detailed workflow for PDFs, exports, recovery, or remote review. Text PDFs use `pdftotext`; scanned PDFs are rasterized at a fixed 200 DPI, one declared page at a time, OCRed, checkpointed, and immediately cleaned. `ocr.start --detached` launches an owned process and persists its PID, Linux start identity, and nonce. Status reconciles liveness, cancellation sends SIGTERM then SIGKILL to the matching process, and resume starts at the next unfinished page.

Required Debian/Ubuntu packages: `poppler-utils tesseract-ocr tesseract-ocr-kor tesseract-ocr-eng tesseract-ocr-osd`. Optional searchable PDF export requires `ocrmypdf`. `engine.verify` and `system.preflight` are optional checks of Tesseract major 5 and `kor`, `eng`, `osd`. OCR never requires them: a failed probe is a warning and Tesseract reports its own errors.

Ollama is optional. Any HTTP(S) endpoint is accepted; plain HTTP to a non-loopback host is a warning. Configuration stores a `secret:<pointer>` plus an injection target (a plaintext value is accepted with a warning and stored only as its digest). The harness never resolves pointers. Inject a token through the declared environment variable or a file-path environment variable (mode 0600 recommended; other modes warn). `ollama.verify` reports model and vision state as data and warnings. `review.prepare` optionally lists each low-confidence page image digest and size and returns an `intentDigest`. `review.start` runs in one call and sends the **page images** through Ollama's `images` field; a supplied digest that no longer matches is a warning. Cache-hit jobs are rebound to the current job ID and materialize verified page images on demand. Raw OCR is immutable; corrections are diff-only and `correction.apply` applies the selected IDs/pages or all corrections.

No local size, page, pixel, transfer, response, timeout-ceiling, file-type, path, or symlink limits: one worker, a 0.1-second minimum timeout, and the engines decide the rest. hOCR text is HTML-escaped; Markdown export uses explicit page headings.

## OCR result reports

`report.create` writes a real OOXML Word document from one or more OCR jobs. Pass a comma-separated `jobIds` value, an `outputRoot`, and an `output`. An existing file is replaced with a warning.

```bash
./clawpod_ocr.py report.create --state-root .state --job-ids job-1,job-2 --owner analyst --output-root ./deliverables --output report.docx --security-label INTERNAL
```

The standard-library OOXML backend writes a Korean-first A4 report in Malgun Gothic: summary and per-file verdicts on page 1, extracted text, separate corrected text when available, the source image at full width, and one raw-OCR appendix with digests. Each OCR page in `result.json` keeps `lines` (text, bbox, confidence), `coverage` (share of Tesseract's detected layout-block area that produced words), and `unreadRegions`. A word-less block covering at least 90% of the page (the photo background) is not counted; when it is the only unread block, coverage is `null` and the reason is `coverage-unknown`. A file passes QA only when confidence and coverage (≥ 0.8) both pass, so a high-confidence read of a few words from a table photo is `검토 필요`, not a pass. No network, credentials, LibreOffice, or additional Python packages are required.
