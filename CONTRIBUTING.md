# Contributing

## General Rules

- Reuse or improve an existing capability before creating a duplicate.
- Keep names lowercase and hyphenated.
- Keep package instructions concise and operational.
- Never commit plaintext secrets, credentials, private endpoints, or customer data.
- Submit changes through pull requests after the initial repository bootstrap.

External contributions are welcome. Pull requests from contributors without
repository access may remain open for review, but only repository administrators
may merge pull requests. Merge authority is enforced through repository branch
protection, not by automatically closing pull requests based on their author.

## AgentSkill Package

Place each Skill under `skills/<name>/`.

Required:

- `SKILL.md` with valid frontmatter containing `name` and a short routing `description` that starts with "Use when", names the requests that belong here, and names at most one neighbour for the nearest confusion (about 240 characters).
- Instructions that state prerequisites, procedure, verification, and failure handling.
- No human approval waits: the agent chains preview/dry-run → confirm itself in the same turn. Ask a person only for sign-in, MFA, or a secret.
- Every referenced support file must exist.

Use `references/`, `scripts/`, `assets/`, or `examples/` only when they materially improve reuse.

## CLI Harness Package

Place each Harness under `harnesses/<name>/`.

Required:

- `harness.json` with command, argument, output, and safety contracts.
- An executable entrypoint.
- Stable machine-readable JSON output.
- Tests for success, invalid input, backend failure, and timeout, plus preview/confirm digest chaining where applicable.
- No embedded credentials.

## Package Metadata and Registry Generation

Every package must include `capability.json` beside `SKILL.md` or `harness.json` with:

- `schemaVersion`
- semantic `version`
- concise Registry `description`
- `descriptionI18n.ko`: a Korean translation of the effective English description
- `compatibility`
- `safety`

Do not edit `registry/index.json` or `registry/presentation.json` by hand. The package folders and their metadata are the source of truth. Generate the Registry locally with:

```bash
python3 scripts/sync_registry.py
```

Check that the committed Registry is current with:

```bash
python3 scripts/sync_registry.py --check
python3 scripts/validate.py
```

For authorized same-repository pull requests, GitHub automatically regenerates and commits `registry/index.json` when package files change. Required CI blocks merge until the generated Registry, package metadata, files, and SHA-256 digests agree.

### Localized descriptions

Keep `description` in English. For Skills with
`descriptionSource: "skill-frontmatter"`, the effective English description comes
from `SKILL.md`; otherwise it comes from `capability.json`. Write its Korean
translation in `capability.json` as `"descriptionI18n": {"ko": "한국어 설명..."}`.
Preserve scope, prerequisites, safety qualifications, and routing exclusions in
the translation. Review the Korean text whenever the English source changes.

Do not author `descriptionI18n.en` in package metadata: the generator copies the
effective English description into both Registry `description` and
`descriptionI18n.en`. Every generated entry includes `en` and `ko`. Translations
must be 10–500 characters with no surrounding whitespace. Other language keys
require an explicit schema and validator extension. CI rejects missing or invalid
translations and mismatched generated English descriptions; translation accuracy
still requires review.

The v1 schemas and generator accept historical entries without localization for
backward compatibility. The repository coverage test requires Korean metadata
and both generated languages for every current package, including newly added
packages.

Metadata-only translations do not change installed package files or their
digests. Bump package versions when distributable files change, and update exact
`linkedHarness` versions when releasing a changed Harness. A linked Harness has
the same name as its Skill and belongs to that Skill alone.

### What the skill library shows

`description` tells an agent when to pick a Skill. People browsing the library
read `presentation` in `capability.json` instead:

- `category`: `documents`, `media`, `tools`, `research`, `security`, or `clawpod`
- `name`, `summary`: what people call it, and one line on what it does.
  Write the line as a short sentence with a verb, not a list of nouns
- `headline`: the large text of its banner. The library opens with two skills a day, so every Skill needs one that stays true
- `examples`: 1–3 sentences a person can send an agent unchanged, as many in `en` as in `ko`
- `about`: 1–3 sentences on what it does and what it works with
- `requires`: only when something must be connected first, such as an account

Every text has `en` and `ko`. Do not promise what `SKILL.md` does not do.

`icon.webp` beside `capability.json` is its icon; without one the library shows a
plain tile. Make it a lossy WebP, 512 by 512 pixels, at most 16 KB, with the
background filled to the edges and square corners: the library rounds them itself.

Icons say what a skill does and carry no logos of other companies.

The generator writes both into `registry/presentation.json`. They are not
installed on agents, so changing them needs no version bump, and `index.json`
stays as it is.

#### Making an icon

Made with the image model `gemini-nano-banana-3`, one picture at a time, 1024 × 1024. Fill in the three braces and keep the rest, so that the icons stay one family:

```
App icon artwork, full-bleed square image, the background reaches all four edges, no rounded corners, no border, no frame. Background: a smooth deep gradient of {two colours, e.g. bright blue #3D8BFF to deep blue #123E9E}, lighter at the upper left, darker at the lower right, nothing else on it. In the exact centre one single chunky 3D object that fills about 72 percent of the square: {the object, e.g. a thick document sheet with a folded corner and three bold text bars, with one fat pencil lying across it}. The object is mainly warm ivory white, with {one accent, e.g. sunny yellow for the pencil} as the one accent colour, so it stands out strongly from the background. Soft matte material with a satin sheen, thick rounded forms, big simple parts, at most four parts. One soft key light from the upper left, a short soft contact shadow below, slight three-quarter view from above. Polished macOS app icon quality, one consistent family of icons, instantly readable at 48 pixels. No text, no letters, no numbers, no logos, no tiny details, no thin lines, no scene, no extra objects.
```

- The object says what the skill does, not which program it uses. The background differs from its neighbours in the same category.
- Look at it at 48 pixels: what cannot be told there is too small or one part too many.
- Save it with Pillow: `Image.open("new.png").convert("RGB").resize((512, 512), Image.LANCZOS).save("skills/<id>/icon.webp", quality=85, method=6)`. A new icon does not change a skill's version.

### Generator format changes

The `registry-sync` workflow deliberately uses the generator on `main`, not the
PR's generator. When extending package metadata, first merge backward-compatible
generator support, then add metadata using the new format in a follow-up PR.
The support change must preserve existing index output until the new metadata is
present. Do not switch the write-enabled workflow to executing a candidate
generator to bypass this ordering. Strict frontend schema consumers must also
accept new fields before an index containing them is published.
