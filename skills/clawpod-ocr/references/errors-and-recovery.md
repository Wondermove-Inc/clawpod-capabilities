# Errors and recovery

Classify failures before retrying. Install a missing tool or language when Tesseract reports it; resume interrupted jobs from checkpoints.

## Comparison report failures

- Empty or malformed `jobIds`: correct the comma-separated list.
- Job without `result.json`: wait for or resume OCR completion.
- Source-hash mismatch: the report still builds and marks the file `검토 필요`.
- Missing image preview for PDF/text jobs: the report may still use digest provenance and explicitly mark the preview unavailable.
- Invalid DOCX/package validation: preserve OCR jobs/results, remove only failed temporary output, and retry after fixing the artifact defect.

Remote review failures never replace local OCR. Retry `review.start` directly; no fresh `review.prepare` is needed.