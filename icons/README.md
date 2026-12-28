# Skill icons

One icon per skill for the ClawPod skill library. The words beside it are the `presentation` in the skill's `capability.json` (`CONTRIBUTING.md`).

| File | What it is |
|---|---|
| `<skill id>.webp` | the icon, 512 × 512, square corners, about 8 KB, 16 KB at most |

They show what a skill does and carry no logos of other companies.

## Showing them

- **`registry/index.json` stays as it is.** The admin API reads it with a strict schema: a field it does not know makes the whole catalog unavailable. `scripts/sync_registry.py` writes the icons and the words into `registry/presentation.json` instead, which the admin API reads at the commit of the registry snapshot.
- The library gets each icon inside the list, as a data URL, so there is no request per icon.
- The file is square, so the page rounds the corners (`border-radius: 22.5%`).
- The one size serves lists and banners: it stays sharp up to 256 px on a high-resolution screen, 512 px on an ordinary one.
- A skill without an icon or a `presentation` (a private skill, a new one) gets the neutral icon and the name shown today.

## Making a new one

Made with the image model `gemini-nano-banana-3`, one picture at a time, 1024 × 1024. Fill in the three braces and keep the rest, so that the icons stay one family:

```
App icon artwork, full-bleed square image, the background reaches all four edges, no rounded corners, no border, no frame. Background: a smooth deep gradient of {two colours, e.g. bright blue #3D8BFF to deep blue #123E9E}, lighter at the upper left, darker at the lower right, nothing else on it. In the exact centre one single chunky 3D object that fills about 72 percent of the square: {the object, e.g. a thick document sheet with a folded corner and three bold text bars, with one fat pencil lying across it}. The object is mainly warm ivory white, with {one accent, e.g. sunny yellow for the pencil} as the one accent colour, so it stands out strongly from the background. Soft matte material with a satin sheen, thick rounded forms, big simple parts, at most four parts. One soft key light from the upper left, a short soft contact shadow below, slight three-quarter view from above. Polished macOS app icon quality, one consistent family of icons, instantly readable at 48 pixels. No text, no letters, no numbers, no logos, no tiny details, no thin lines, no scene, no extra objects.
```

- The object says what the skill does, not which program it uses. The background differs from its neighbours in the same category.
- Look at it at 48 pixels: what cannot be told there is too small or one part too many.
- Save it with Pillow: `Image.open("new.png").convert("RGB").resize((512, 512), Image.LANCZOS).save("icons/<id>.webp", quality=85, method=6)`. A new icon does not change a skill's version.
