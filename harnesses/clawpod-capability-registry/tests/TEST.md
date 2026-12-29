# ClawPod Capability Registry test evidence

Validated locally without network, installation into live roots, publication, or credentials.

## Coverage

- Optional type selection for inspect/install/update/validate; a shared skill/harness id selects the Skill.
- Backward-compatible omitted-type routing for single Skill or Harness candidates, including type-specific destination and provenance evidence.
- Standalone Skill and Harness install, validation, update, and rollback.
- Typed linked Harness metadata with independent exact Harness version.
- Linked Skill plus Harness transactional install and validation using explicit roots.
- Digest mismatch and partial-failure rollback.
- Linked install/validate with one root installs that part and warns; install over an existing copy, update of a missing copy, advisory validate drift, rollback from any backup directory, WORKFLOW creation and marker repair, uncapped search limit, and registry install without `--workflow-path` all proceed (regression tests per removed refusal).
- Skill install record in the ClawPod platform's format, with and without a linked Harness.
- Harness entrypoint executable mode and provenance secret-field exclusion.
- Deterministic local list and not-found behavior without canonical-registry network access.
- Repository synchronization enforces exact linked Harness existence for every currently paired Skill, including pairs whose Skill and Harness versions differ.

## Commands

See the repository and GitHub Harness `TEST.md` evidence for the final focused/full suite commands and counts. All tests use temporary roots and mocked payloads; no capability is installed into live agent state.
