# ClawPod Capability Registry Harness

This Harness searches, inspects, installs, updates, validates, and rolls back packages from the canonical `Wondermove-Inc/clawpod-capabilities` registry.

`list`, `search`, and `inspect` preserve the Registry's `descriptionI18n` map
alongside the legacy English `description`. Search matches IDs and descriptions
in both English and Korean, returning each matching entry once. Older entries
without translations remain searchable by ID and the legacy description.

## Type selection

`inspect`, `install`, `update`, and `validate` accept optional `--type skill|harness`.

- If both a Skill and Harness share the requested id/version and `--type` is omitted, the Skill is selected (it carries its linked Harness).
- `--target-root` is routed according to the selected registry entry type. Linked Skill/Harness units use `--skills-root` and `--harnesses-root`; with only one root, that part is installed and the result has a `warnings` entry for the skipped part.
- `install` over an existing copy replaces it with a backup; `update` of a missing copy installs it. `validate` reports `valid` and `mismatches` instead of failing. `rollback --backup` accepts any backup directory.
- `workflow-activate` creates a missing workflow file and repairs stray managed markers (with a warning). Installing the registry itself without `--workflow-path` installs and warns that the policy was not activated.
- Install and validation evidence includes the selected `type`, exact `version`, and resolved destination. Installed provenance (`.clawpod-install.json`, which the ClawPod runtime reads) also records canonical repository, type, source path, and file digests. A Skill also keeps the ClawPod platform's own install record (`.clawpod-capability.json`: source, version, and the Harness installed with it), so the platform shows its version, updates it, and removes its Harness with it.

Package writes remain digest-bound (a download whose digest differs from the registry is not installed). Selection or installation does not authorize capability invocation, credentials, external side effects, or production changes.
