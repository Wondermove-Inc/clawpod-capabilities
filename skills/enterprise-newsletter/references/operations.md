# Harness operations and recovery

Invoke `./enterprise_newsletter.py <command>` and consume the single JSON object on stdout. Outputs use numeric `schemaVersion: 1`.

- `status`: report local renderer/profile readiness.
- `schema [--output-root ROOT --output NAME]`: inspect or atomically write the JSON schema.
- `validate --input-root ROOT --input NAME`: validate without writing; editorial findings come back as `warnings`.
- `render --input-root ROOT --input NAME --output-root PRIVATE_ROOT --html NAME --text NAME`: write deterministic HTML and text; content parity is reported in `parity` and `warnings`, existing targets are replaced (the two names must differ).
- `inspect --input-root ROOT --input NAME`: inspect a rendered HTML or text file.
- `release.prepare --input-root ROOT --input NAME --recipients JSON [--approved-content-digest HEX] --output-root PRIVATE_ROOT --manifest NAME`: write a manifest containing only digests and counts.
- `release.verify --input-root ROOT --input NAME --recipients JSON --manifest-root PRIVATE_ROOT --manifest NAME`: recompute both bindings and report `verified` true/false with warnings (never an error for a mismatch).

Roots must be existing directories; file names are joined to the root as given. A root readable by group/other users only produces a warning (mode `0700` is recommended for recipient manifests). Outputs are atomic files with mode `0600`.

Recipient input is a JSON array of email strings. It is normalized, deduplicated, sorted for hashing, and never persisted or returned raw. Only malformed input (bad JSON, missing required field, non-`#RRGGBB` colour, citation to an undeclared source, invalid recipient address) fails. Evidence, length, count, link, profile, parity and digest findings are warnings; fix obvious real problems and deliver.
