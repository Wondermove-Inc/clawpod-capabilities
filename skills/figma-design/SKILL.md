---
name: figma-design
description: "Use when the user wants UI screens, wireframes, prototypes, a design system, print or social layouts, or a visually designed slide deck as an editable Figma-style file, or names Figma or .fig. For an editable .pptx use powerpoint."
---

# Figma Design

ClawPod agents have **FigCraft**: a design app that does what Figma does (Applications → Graphics → FigCraft) and `figcraft-cli`, the same app without a window. New work goes through the kit in this folder: you write a short Python script, the kit writes the file with variables, text styles, components, auto layout and prototype links.

## Pick the route

| The user wants | Do |
|---|---|
| App or web screens, wireframes, a landing page, posters, posts, a logo | The kit: steps below, [references/kit.md](references/kit.md) |
| **Slides**: a designed deck for a pitch, launch, talk or strategy meeting | The kit's `Deck`: [references/slides.md](references/slides.md), and "Placing things freely" in kit.md |
| Their own `.fig` or `.figcraft` changed, a library, dev handoff, a board, advanced prototyping | [references/scripting.md](references/scripting.md) and the nearest script in [examples/README.md](examples/README.md) |
| A design system at enterprise scale | `examples/11-enterprise/` and [examples/enterprise/README.md](examples/enterprise/README.md) |

Decks: a `.pptx` colleagues will edit in PowerPoint is `powerpoint`; a deck that lives in the browser with web animation is `frontend-slides`. FigCraft has no .pptx export. When someone wants this look and a .pptx, say so and offer the two honest ways: rebuild it with the `powerpoint` skill in the same colours and pictures (editable), or put the slide PNGs on blank slides (looks the same, text not editable).

## Making something new

1. **Find the idea before the look.** Read [references/design-craft.md](references/design-craft.md) once. Write one sentence: which picture, taken from this subject, will the design be built on? An oven window for a bakery, a truck that fills up for a freight service, the tide for a house by the sea. It decides crops, charts, page marks and the words on the first screen.
2. **Look at the level to reach.** Open the preview nearest to the job, then read that script.

| Sample (`kit/samples/`) | Preview (`references/previews/`) | What it shows |
|---|---|---|
| `app_bakery.py` consumer app, 9 screens | `app_bakery.jpg` | onboarding, home, map, detail with photo, time picker, checkout, ticket, error, empty |
| `web_admin.py` B2B product, 5 frames | `web_admin.jpg` | home with priorities, table with detail panel, ticked rows with bulk actions and an open select, empty, loading and offline states, form with error |
| `web_landing.py` landing page, 1440 and 390 | `web_landing.jpg` | one script for both widths, photos, a chart instead of feature cards |
| `wireframe.py` low fidelity, 5 screens and a flow map | `wireframe.jpg` | grey for undecided, blue numbered notes for the meeting |
| `brand_festival.py` logo, poster, posts, ticket, banners | `brand_festival.jpg` | one drawing carried through print (bleed, CMYK), social posts and the common ad sizes |
| `deck_pitch.py`, `deck_launch.py`, `deck_brand.py` | `deck_*.jpg` | three decks with nothing in common but their finish |

3. **Choose the personality as its own step**, by audience, not by copying the sample: `references/previews/themes.jpg` shows the eight themes. The user's brand colour and pictures come first (`Kit('civic', brand='#C8102E')`).
4. **Get pictures.** In this order: the user's own; made with `clawpod-image-studio` when it has a key; openly licensed photos, `python3 <this skill>/kit/figkit.py photos "ceramic workshop" out/photos`; drawn ones (`references/previews/art.jpg`). Never a grey box with an icon.
5. **Write one script and run it.**

```python
import sys; sys.path.insert(0, '/abs/path/to/figma-design/kit')
from figkit import Kit
k = Kit('forest', name='숲길')                       # theme, brand=, accent=, mode='dark', platform='ios' | 'android' | 'web'
k.tabs([('산책', 'map-pin', '01 홈'), ('기록', 'book-open')])

@k.component('길')                                   # the first call draws the main component, the next ones are instances
def trail(name, sub, photo):
    return k.row(k.photo(photo, w=72, h=72, radius='md', pad=0), k.col(k.text(name, 'strong', lines=1), k.text(sub, 'label', 'ink2'), gap=2), gap=14)

k.screen('01 홈', k.landscape(353, 200, 'forest', 'day', radius=20), k.text('비 온 뒤가\n가장 좋은 길', 'h1'), trail('전나무 숲길', '4.2km · 쉬움', None),
         header=k.appbar('숲길', big=True, right='search'), tab='산책', footer=None)
k.save('out/app.figcraft')
```

   `save` writes `app.figcraft`, `app.fig` for Figma, `app.jsonl` (the raw script), one PNG per frame in `app/`, and one overview per page (`app-1-….png`), with pages for foundations and components added by itself.
6. **Look at the PNGs once at reading size** and fix what is clearly off: a line that ends on one word, a tired crop, an empty lower half, two things shouting. The printed notes are advice; nothing stops the file from being delivered.
7. **For developers**, call `k.handoff({screen: notes})` before `save`: annotations, ready-for-dev, a notes page and `app-tokens.css`.
8. **Deliver** the `.fig` (for Figma), the `.figcraft`, the PNGs or PDF. Say which pictures are stand-ins, what each photo's licence is, and what you left out.

## The .fig

Figma opens it with real variables, styles, components and links. The kit writes Korean line breaks into the copy, because Figma has no word-by-word wrapping for Korean, and names the fonts as Figma does (Noto Sans KR, Noto Serif KR and the Google Fonts of the themes). Prototype device settings and Dev Mode notes stay in the `.figcraft`. For a file made without the kit: `python3 examples/check_fig_export.py design.figcraft design.fig`.

## The installed app is the reference

FigCraft updates often. When a command or parameter does not match, the error names the parameter and the values it takes; `figcraft-cli commands --filter <word>` lists commands with their parameters, and `bash examples/verify.sh` runs every example and sample on the installed version.

To let the user watch or take over: `figcraft app.figcraft`.

_Modified by Wondermove. Third-party material: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)._
