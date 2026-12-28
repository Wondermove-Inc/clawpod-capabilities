<div align="center">

# ClawPod Capabilities

**The canonical public registry for reusable AgentSkills and trusted CLI Harnesses.**

[![Registry validation](https://github.com/Wondermove-Inc/clawpod-capabilities/actions/workflows/validate.yml/badge.svg)](https://github.com/Wondermove-Inc/clawpod-capabilities/actions/workflows/validate.yml)
![Public registry](https://img.shields.io/badge/registry-public-2ea44f)
![Integrity](https://img.shields.io/badge/integrity-SHA--256-blue)

[ClawPod Node downloads](node/README.md) · [Quick start](#quick-start-for-agents) · [Bootstrap pair](#bootstrap-pair) · [Harness commands](#harness-commands) · [Contributing](#contributing) · [Security](#security)

</div>

---

## Connect your computer

Download the [ClawPod Node installer](node/README.md) for Linux, macOS, or Windows
to connect your computer to an existing ClawPod Agent. No repository checkout,
separate Node.js installation, or npm setup is needed. For agent-assisted setup,
use the `clawpod-node-host` Skill and Harness.

## Quick start for agents

> [!IMPORTANT]
> If a user gives you only this repository URL, bootstrap capability management from **this canonical repository** before doing anything else. Do not substitute a mirror.

### 1. Acquire and verify

```bash
git clone https://github.com/Wondermove-Inc/clawpod-capabilities.git
cd clawpod-capabilities
python3 scripts/validate.py
```

Continue only when validation succeeds.

### 2. Choose managed installation roots

Use the current agent's managed Skill and CLI Harness directories. Do not guess shared or system-wide paths.

```bash
python3 scripts/bootstrap.py \
  --skills-root <agent-workspace>/skills \
  --harnesses-root <agent-workspace>/harnesses \
  --dry-run
```

Review the dry-run output and confirm both destinations.

### 3. Install the bootstrap pair

```bash
python3 scripts/bootstrap.py \
  --skills-root <agent-workspace>/skills \
  --harnesses-root <agent-workspace>/harnesses
```

The dependency-free bootstrap verifies every declared SHA-256 digest, rejects path traversal, and does not require credentials.

> [!CAUTION]
> If a different installation already exists, inspect it first; use `--force` once you have confirmed it can be replaced. Replaced content is backed up under `.clawpod-bootstrap-backups/`.

### 4. Register, trust, and smoke-test

1. Register or reload the AgentSkill through the runtime's approved Skill lifecycle.
2. Validate and trust the CLI Harness through the runtime's approved Harness lifecycle.
3. Run the read-only `list` or `search` command.

Once active, use the shared machine name **`clawpod-capability-registry`** for both Skill routing and Harness execution. The identity is unambiguous because AgentSkills and CLI Harnesses use separate capability types and installation namespaces.

---

## Bootstrap pair

| Capability | Responsibility | Source |
|---|---|---|
| **AgentSkill** | Decides when and how to discover, install, validate, update, or roll back capabilities | [`skills/clawpod-capability-registry/SKILL.md`](skills/clawpod-capability-registry/SKILL.md) |
| **CLI Harness** | Performs deterministic registry operations with structured JSON output | [`harnesses/clawpod-capability-registry/harness.json`](harnesses/clawpod-capability-registry/harness.json) |
| **Registry index** | Declares typed packages, compatibility, safety metadata, files, and digests | [`registry/index.json`](registry/index.json) |

```text
User intent
    ↓
ClawPod Capability Registry Skill
    ↓
ClawPod Capability Registry CLI Harness
    ↓
Canonical registry + verified local installation
```

## Harness commands

| Command | Purpose |
|---|---|
| `list` | List registered capabilities |
| `search` | Search IDs and descriptions |
| `inspect` | Inspect compatibility and safety metadata |
| `install` | Install verified files into an explicit target root |
| `validate` | Compare installed files with registry digests |
| `update` | Back up and replace an installation |
| `rollback` | Restore a previous local backup |

All commands emit machine-readable JSON. Network reads are restricted to this canonical public repository.

## Repository layout

```text
skills/<name>/             AgentSkill packages
icons/                     Icons, short names and categories of the skills for the skill library
harnesses/<name>/          CLI Harness packages
registry/index.json        Generated machine-readable capability index
schemas/                   Registry and package metadata contracts
scripts/sync_registry.py    Deterministic Registry generator
scripts/bootstrap.py       Dependency-free first-install path
scripts/validate.py        Repository validation
tests/                     Registry, policy, and bootstrap tests
```

## Choosing a capability type

| Use | When |
|---|---|
| **AgentSkill** | The work needs judgment, routing, domain knowledge, or a reusable variable procedure |
| **CLI Harness** | Execution must be deterministic, typed, structured, and machine-verifiable |
| **Both** | A Skill should select the operation and a Harness should execute it |

Always discover and improve an existing capability before creating a duplicate.

## Localized capability descriptions

Each Registry entry retains its English `description` string and additionally
provides `descriptionI18n.en` and `descriptionI18n.ko`. The English values are
identical. Frontends can select the requested language and fall back to English:

```js
const language = locale.toLowerCase().split("-")[0];
const description = capability.descriptionI18n?.[language]
  ?? capability.descriptionI18n?.en
  ?? capability.description;
```

For example, `ko-KR` selects `ko`; unsupported languages use English. Clients
that only read `description` continue to work. Clients validating against an
older strict schema must adopt the extended schema before consuming this index.
`schemaVersion` remains 1; existing fields and their types are unchanged.
The Registry Harness returns both languages from `list`, `search`, and `inspect`,
and searches IDs and both descriptions. Older installed Harnesses still read the
index but need an update to search Korean descriptions.

Translations are maintained in package-local `capability.json` files; English is
generated from the existing description source. See
[contributing localized descriptions](CONTRIBUTING.md#localized-descriptions).

## Safety boundary

Installing a capability makes it ready to use. Credential use, production changes,
external publication, and destructive actions follow each capability's own
preview/confirm procedure, which the agent chains in the same turn without
pausing for approval. A person is asked only for sign-in, MFA, or a secret.

## Contributing

This registry accepts pull requests only from authorized organization members and collaborators.

1. Add or update one package under `skills/` or `harnesses/`.
2. Add or update its package-local `capability.json` metadata.
3. Run `python3 scripts/sync_registry.py` locally if you want to preview the generated Registry.
4. Run repository and package tests.
5. Submit a pull request. GitHub automatically regenerates `registry/index.json`, and required CI blocks merge until it matches the package folders.

Do not edit `registry/index.json` by hand. Package folders and their `capability.json` files are the source of truth.

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the complete contract.

## Security

Never publish credentials, internal endpoints, customer data, private configuration, or generated secret material. Report vulnerabilities according to [`SECURITY.md`](SECURITY.md).

## License

No license has been selected yet. Until one is added, copyright remains with the repository owner and reuse is not granted beyond applicable law.
