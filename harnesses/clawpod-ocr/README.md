# ClawPod OCR

Bounded Linux OCR harness for Korean and English. `ocr.quick` handles one PNG/JPEG/PPM/PGM image in a single invocation: it inspects limits, runs or reuses cached OCR, preserves the job/result, validates the copied source digest, and returns text plus confidence and provenance. Use the detailed workflow for PDFs, exports, recovery, or remote review. Text PDFs use `pdftotext`; scanned PDFs are rasterized at a fixed 200 DPI, one declared page at a time, dimension-checked, OCRed, checkpointed, and immediately cleaned. `ocr.start --detached` launches an owned process and persists its PID, Linux start identity, and nonce. Status reconciles liveness, cancellation signals only the matching process, and resume starts at the next unfinished page.

Required Debian/Ubuntu packages: `poppler-utils tesseract-ocr tesseract-ocr-kor tesseract-ocr-eng tesseract-ocr-osd`. Optional searchable PDF export requires `ocrmypdf`. Run `engine.requirements`, `engine.verify`, then `system.preflight`; verification requires Tesseract major 5 and actual `kor`, `eng`, and `osd` availability and persists the exact result. Every `ocr.start`, including text inputs, requires that persisted verification and a matching current probe.

Ollama is optional. HTTP is accepted only on loopback; all other endpoints require HTTPS. Configuration stores only a `secret:<pointer>` plus an injection target. The harness never resolves pointers. Inject a token separately through the declared environment variable or a file-path environment variable whose file is mode 0600. Verification checks the model and vision capability (or runs an image smoke test if capability metadata is absent). `review.prepare` enumerates each low-confidence page image digest and byte size, source digest, threshold, model, and endpoint identity, then returns an `intentDigest`. `review.start` requires that exact unchanged digest and sends bounded **page images** through Ollama's `images` field. Cache-hit jobs are rebound to the current job ID and materialize verified page images on demand. Raw OCR is immutable; corrections are diff-only and `correction.apply` requires explicit IDs or pages.

Limits: 64 MiB input, 200 PDF pages, 40 million decoded pixels per image/raster page, 8 MiB per reviewed page image, 2 MiB remote response, one worker, and 0.1–60 second command/backend timeout bounds. Relative output paths and symlink traversal are rejected. hOCR text is HTML-escaped; Markdown export uses explicit page headings.

## OCR result reports

`report.create` writes a real OOXML Word document from one or more completed, owner-matched jobs. Pass a bounded comma-separated `jobIds` value (maximum 50), an `outputRoot`, and a relative `.docx` `output`. The command never clobbers an existing file and limits aggregate source bytes to 256 MiB.

```bash
./clawpod_ocr.py report.create --state-root .state --job-ids job-1,job-2 --owner analyst --output-root ./deliverables --output report.docx --security-label INTERNAL
```

The standard-library OOXML backend writes a Korean-first A4 report in Malgun Gothic: summary and per-file verdicts on page 1, extracted text, separate corrected text when available, the source image at full width, and one raw-OCR appendix with digests. Each OCR page in `result.json` keeps `lines` (text, bbox, confidence), `coverage` (share of Tesseract's detected layout-block area that produced words), and `unreadRegions`. A file passes QA only when confidence and coverage (≥ 0.8) both pass, so a high-confidence read of a few words from a table photo is `검토 필요`, not a pass. No network, credentials, LibreOffice, or additional Python packages are required.
