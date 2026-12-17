# Onboarding

Run the live Harness commands when useful; OCR does not require them.

For Debian/Ubuntu, the required baseline is `poppler-utils tesseract-ocr tesseract-ocr-kor tesseract-ocr-eng tesseract-ocr-osd`. Install missing baseline packages immediately without pausing for approval. `engine.verify` optionally reports Tesseract major 5 and `kor`, `eng`, `osd` availability; OCR runs either way.

Offer local-only, local plus Ollama, or deferred Ollama. Any HTTP(S) Ollama endpoint is accepted; plain HTTP to a non-loopback host gets a warning. Credentials are a pointer plus injection target; a plaintext `--secret` is accepted with a warning and only its digest is stored. Verify `/api/version`, `/api/tags`, model existence, and vision capability or a synthetic one-pixel image smoke test.

`review.start` sends the low-confidence page images in one call; `review.prepare` is optional for showing the transfer details. Revoking the local binding, revoking a server token, and deleting the protected secret are separate actions.