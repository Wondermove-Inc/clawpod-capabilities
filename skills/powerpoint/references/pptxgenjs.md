# pptxgenjs traps

For parts you draw yourself with `p.s` (the pptxgenjs slide). The kit already handles these in its own components.

- **Colours:** 6-digit hex without `#`. `"#FF0000"` and 8-digit hex corrupt the file. Theme slots work too and follow a palette change: `tx1` ink, `bg1` paper, `tx2` deep, `bg2` tint, `accent1` accent, `accent2` pop, `accent3` mute.
- **Translucency:** `transparency: 0-100` on fills and images, `opacity: 0-1` on shadows. A negative shadow `offset` corrupts the file.
- **Options are mutated in place.** Build a fresh object for every `add*` call.
- **Text boxes have inner padding.** Set `margin: 0` when text must align with a line or shape. Table cell `margin` is in inches.
- **A bold box makes every run bold**, even a run with `bold: false`. Set bold on the runs only.
- **Lists:** `bullet: true` per item and `breakLine: true` on all but the last; space them with `paraSpaceAfter`. Letter spacing is `charSpacing`.
- **`rectRadius`** works only on `roundRect`. **Gradients** are not supported.
- **Stacked charts:** `dataLabelPosition` must be `ctr`, `inEnd` or `inBase`; `outEnd` corrupts the file. A secondary axis needs both `valAxes` and `catAxes`, two entries each.
- **Charts stay native.** Only types PowerPoint does not have (Sankey, network) go in as pictures.
- **Icons:** draw simple ones from shapes, or insert an SVG/PNG with `addImage`. Use them only where they carry meaning.
- **Fonts:** Korean decks use Malgun Gothic only. A Latin-only deck can use `createDeck({ font: 'Calibri', lang: 'en-US' })`; leave 10% slack because the preview substitutes fonts. Aptos is missing from older Office.
