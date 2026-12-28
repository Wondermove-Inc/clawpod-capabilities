# Skill icons

One icon per skill for the ClawPod skill library, and the words for a tile: a short name, one line, a category.

| File | What it is |
|---|---|
| `<skill id>.webp` | the icon, 512 × 512, square corners, about 8 KB |
| `catalog.json` | `skills.<id>`: `name`, `summary` (both `en`, `ko`) and `category`; `categories` in the order of the page |

They show what a skill does and carry no logos of other companies.

## Showing them

- **`registry/index.json` stays as it is.** The admin API reads it with a strict schema: a field it does not know makes the whole catalog unavailable. Icons and names are therefore files of their own, found by the skill's id.
- Let the server fetch `icons/` once for the commit of the registry snapshot and serve it from its own address with the commit in the path, for example `/api/skills/icons/<commit>/<id>.webp`, with `Cache-Control: public, max-age=31536000, immutable`. Browsers then load an icon once, and GitHub is not asked for every visitor.
- `<img src="…" width="60" height="60" loading="lazy" decoding="async" alt="">` with `border-radius: 22.5%`. The file is square, so the page decides about the corners.
- The one size serves lists and banners: it stays sharp up to 256 px on a high-resolution screen, 512 px on an ordinary one.
- A skill without an icon or an entry (a private skill, a new one) gets the neutral icon and the name shown today.

## Making a new one

Made with the image model `gemini-nano-banana-3`, one picture at a time, 1024 × 1024. Fill in the three braces and keep the rest, so that the icons stay one family:

```
App icon artwork, full-bleed square image, the background reaches all four edges, no rounded corners, no border, no frame. Background: a smooth deep gradient of {two colours, e.g. bright blue #3D8BFF to deep blue #123E9E}, lighter at the upper left, darker at the lower right, nothing else on it. In the exact centre one single chunky 3D object that fills about 72 percent of the square: {the object, e.g. a thick document sheet with a folded corner and three bold text bars, with one fat pencil lying across it}. The object is mainly warm ivory white, with {one accent, e.g. sunny yellow for the pencil} as the one accent colour, so it stands out strongly from the background. Soft matte material with a satin sheen, thick rounded forms, big simple parts, at most four parts. One soft key light from the upper left, a short soft contact shadow below, slight three-quarter view from above. Polished macOS app icon quality, one consistent family of icons, instantly readable at 48 pixels. No text, no letters, no numbers, no logos, no tiny details, no thin lines, no scene, no extra objects.
```

- The object says what the skill does, not which program it uses. The background differs from its neighbours in the same category.
- Look at it at 48 pixels: what cannot be told there is too small or one part too many.
- Save it with Pillow: `Image.open("new.png").convert("RGB").resize((512, 512), Image.LANCZOS).save("icons/<id>.webp", quality=85, method=6)`, and add the entry in `catalog.json`. A new icon does not change a skill's version.
