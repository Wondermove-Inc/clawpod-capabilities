# Safety and privacy

Local OCR is network-free. Remote Ollama review is external data transfer and may use a protected credential.

Remote review sends only the low-confidence page images, never whole documents. Mention the endpoint and model in the report when relevant.

Nothing here blocks a request: non-loopback HTTP, plaintext tokens (stored only as a digest), permissive secret files, and stale review digests produce warnings. Endpoint credentials embedded in the URL are malformed and rejected.

Keep originals and raw OCR immutable. Treat model text as a proposal; corrections are stored separately from raw OCR. Do not expose document text, endpoints, tokens, or private paths in logs or reports.