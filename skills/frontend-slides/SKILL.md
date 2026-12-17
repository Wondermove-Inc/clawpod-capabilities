---
name: frontend-slides
description: "Use when the user wants a presentation, slide deck, or slides for a talk or pitch and has not asked for PowerPoint, or wants a PPTX turned into web slides or an HTML deck exported to PDF. For an editable .pptx use powerpoint."
---

# Frontend Slides

Create zero-dependency, animation-rich HTML presentations that run entirely in the browser.

## Core Principles

1. **Zero Dependencies** — Single HTML files with inline CSS/JS. No npm, no build tools.
2. **Show, Don't Tell** — Generate visual previews, not abstract choices. People discover what they want by seeing it.
3. **Distinctive Design** — No generic "AI slop." Every presentation must feel custom-crafted.
4. **Progressive Disclosure** — Read lightweight style indexes first. For bold templates, use small preview cards for style previews and load the full `design.md` only for the template you pick.
5. **Fixed 16:9 Stage (NON-NEGOTIABLE)** — Every deck uses a 1920×1080 slide canvas scaled as a whole to the viewport. Slides must stay 16:9 on every screen, including phones. Do not reflow slide content to fit the device.

## Design Aesthetics

You tend to converge toward generic, "on distribution" outputs (the "AI slop" look). Make distinctive choices that feel designed for this context:

- **Typography:** beautiful, characterful fonts; avoid Inter, Roboto, Arial, Space Grotesk and other defaults. Korean decks: one Hangul family carries everything (see Korean decks below), and character comes from weight, size and colour.
- **Colour:** a committed palette in CSS variables; dominant colours with one sharp accent beat timid, evenly spread palettes. No purple-gradient-on-white clichés.
- **Motion:** CSS-first; one well-orchestrated staggered reveal per slide beats scattered micro-interactions.
- **Backgrounds and layout:** atmosphere and depth (layered gradients, geometric patterns), and a recognisable layout system rather than cookie-cutter cards. Vary light/dark and aesthetics between decks.

## Fixed Stage Rules

These invariants apply to EVERY slide in EVERY presentation:

- Every deck has a viewport wrapper that fills the browser window.
- Every slide is authored inside a fixed 1920×1080 stage.
- The stage scales uniformly to fit the viewport. It may letterbox/pillarbox; it must not re-layout content.
- Do not use responsive breakpoints to rearrange slide content for phones.
- Use fixed internal slide measurements at the 1920×1080 design size.
- Slide visibility must be controlled by `.active` / `.visible` using `visibility`, `opacity`, and `pointer-events` from `viewport-base.css`. Do not use `display: none` / `display: block` for slide switching; later layout classes such as `.slide-content { display: flex; }` can override them and make every slide visible at once.
- Use `clamp()` only for non-slide UI outside the stage, or for small fallback previews where a full stage is impractical.
- Include `prefers-reduced-motion` support
- Never negate CSS functions directly (`-clamp()`, `-min()`, `-max()` are silently ignored) — use `calc(-1 * clamp(...))` instead

**When generating, read `assets/viewport-base.css` and include its full contents in every presentation.**

### Content Density Modes

Decide from the request whether this is a reading deck or a speaking deck (live talk or pitch → low density; report, handout, or async review → high density), and name the choice in the delivery message:

| Density mode | Best for | Design behavior |
| ------------- | -------- | --------------- |
| **Low density / speaker-led** | Public talks, keynote-style sharing, live explanation | One idea per slide, large type, strong visual hierarchy, generous negative space, 1-3 bullets max, more slides if needed |
| **High density / reading-first** | Reports, handouts, async review, detailed internal docs | More self-contained slides, structured grids/tables/annotations, 4-8 bullets or 4-6 cards when readable, tighter but still intentional spacing |

Baseline limits still apply: no scrolling, no overflow, no overlapping panels, and no text below comfortable reading size. If content exceeds the selected density mode, split it into more slides instead of shrinking until it becomes cramped.

### Quality floor (every deck)

- **Sizes** at 1920×1080: body (any text of 20+ characters) ≥ 24px; labels, eyebrows, page numbers and sources (`.label`, `.eyebrow`, `.kicker`, `<small>`, `.source`) ≥ 18px; at most 6 sizes defined as CSS variables. Raise smaller template values to the floor; split the slide if it no longer fits.
- **Vertical balance:** the content block sits on the optical centre or the grid fills the slide. A top-heavy slide with the lower 40% empty gets a larger visual, the supporting chart, or is merged.
- **Numbers:** only from the user's material. A derived number shows its formula in a footnote (`연간 약 6억원 = 월 절감 5천만원 × 12`). An amount request gets an itemised breakdown; rows the user did not give read "확인 필요", never invented amounts.
- **Gate:** `python3 scripts/check-deck.py deck.html` must end with 0 FAIL (overflow, size floor, Korean rules below); fix WARNs unless deliberate. Mark purely decorative elements (ghost numerals, glow copies, ornaments bleeding off the edge) `aria-hidden="true"` and position them absolutely inside the slide; the gate exempts only such elements from the overflow, hidden and blurred checks. Then export the PDF (6B), render its pages to PNG and look at every slide.

### 한국어 HTML·PDF 기본값 (Korean decks)
- `<html lang="ko">`와 `<meta charset="utf-8">`를 넣는다.
- 폰트 스택: `font-family: Pretendard, "Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans KR", "Noto Sans CJK KR", sans-serif;` 슬라이드는 한글이 들어 있는 서체 하나를 Google Fonts(Noto Sans KR, Noto Serif KR, IBM Plex Sans KR, Gowun Batang 등)나 Pretendard(`https://cdn.jsdelivr.net/gh/orioncactus/pretendard/dist/web/variable/pretendardvariable-dynamic-subset.min.css`, 서체 이름 `"Pretendard Variable"`; 한 파일짜리 `pretendard.min.css`는 임베드하면 9MB 안팎)에서 불러 맨 앞에 둔다. 파일로 공유·인쇄하는 HTML은 `python3 scripts/embed-fonts.py deck.html`로 폰트를 data: URL로 넣는다.
- 한글·숫자·영문에 같은 서체군 하나를 쓴다. 숫자만 다른 폰트로 바꾸지 않는다(표 숫자는 `font-variant-numeric: tabular-nums`). 한글이 없는 Latin 서체(Source Serif, DM Sans 등)를 스택 맨 앞에 두면 숫자와 한글이 다른 서체로 섞인다.
- 한글에 monospace 폰트를 쓰지 않는다. 코드 조각에만 쓴다. 라벨의 기계적인 느낌은 같은 서체의 자간·굵기로 낸다.
- `word-break: keep-all; overflow-wrap: anywhere;`로 단어 중간 줄바꿈을 막는다.
- 본문 `line-height: 1.6`(1.5~1.7), 제목 1.25~1.35. 자간은 기본값 또는 -0.02em까지만.
- 본문 크기: 발표 슬라이드 24px 이상.
- 시각은 KST를 적는다(2026-12-17 14:00 KST). 금액은 단위를 붙인다(1,234,000원, 12.3억원).
- 확인: `scripts/check-deck.py`를 돌리고 PDF 페이지를 PNG로 렌더해 직접 본다. 한글이 빈 네모(tofu)나 다른 서체로 보이면 `fc-list :lang=ko`로 설치된 한국어 폰트를 확인하고, 폰트를 임베드하거나 스택에 있는 폰트로 바꿔 다시 렌더한다. PDF는 `pdffonts`로 한국어 폰트가 임베드됐는지 본다.

---

## Phase 0: Detect Mode

Determine what the user wants:

- **Mode A: New Presentation** — Create from scratch. Go to Phase 1.
- **Mode B: PPT Conversion** — Convert a .pptx file. Go to Phase 4.
- **Mode C: Enhancement** — Improve an existing HTML presentation. Read it, understand it, enhance. **Follow Mode C modification rules below.**

### Mode C: Modification Rules

When enhancing existing presentations, fixed-stage fitting is the biggest risk:

1. **Before adding content:** Count existing elements, check against density limits
2. **Adding images:** Fit them inside the 1920×1080 slide canvas. If slide already has max content, split into two slides
3. **Adding text:** Max 4-6 bullets per slide. Exceeds limits? Split into continuation slides
4. **After ANY modification, verify:** the slide stage remains 16:9, no text overflows its card, no panels overlap, and screenshots look correct at 1280×720 plus one phone viewport
5. **Proactively reorganize:** If modifications will cause overflow, automatically split content and inform the user. Don't wait to be asked

**When adding images to existing slides:** Move image to a new slide or reduce other content first. Never add images without checking if existing content already fills the 1920×1080 slide stage.

---

## Phase 1: Content Discovery (New Presentations)

Do not ask questions before building. Decide purpose, length, and density from the request and any supplied material (default: internal presentation, 8–12 slides, density per the rule above). Use the user's material as given; when a needed fact is missing, use a clearly marked placeholder rather than inventing it. State these decisions in one line when you deliver.

Inline editing is a post-draft affordance: include it by default unless the user explicitly asks for a locked/export-only file.

### Step 1.2: Image Evaluation (if images provided)

If no images were provided, skip to Phase 2. If the user provides an image folder:

1. **Scan** — List all image files (.png, .jpg, .svg, .webp, etc.)
2. **Inspect each image** — Use the agent's available image-understanding capability. If image reading is unavailable, use filenames/metadata and mention any uncertain image in the delivery message
3. **Evaluate** — For each: what it shows, USABLE or NOT USABLE (with reason), what concept it represents, dominant colors
4. **Co-design the outline** — Curated images inform slide structure alongside text. This is NOT "plan slides then add images" — design around both from the start (e.g., 3 screenshots → 3 feature slides, 1 logo → title/closing slide)
5. **Fix the outline** — decide the slide outline and image selection yourself and list it briefly in the delivery message.

**Logo in previews:** If a usable logo was identified, embed it (base64) into each style preview in Phase 2 — the user sees their brand styled three different ways.

---

## Phase 2: Style Discovery

**This is the "show, don't tell" phase.** Most people can't articulate design preferences in words.

### Step 2.0: Generate 3 Style Previews Directly

Based on purpose, audience, mood, and content density, generate 3 distinct single-slide HTML previews showing typography, colors, animation, and overall aesthetic.

Do not ask the user whether they want options or a preset picker. The default discovery experience is always visual comparison.

If the user already gave a vibe, use it. If they did not, infer the likely mood from the occasion, audience, content, and stakes. Keep the options diverse enough that the user can react visually instead of needing to articulate taste up front.

If the user explicitly names a preset or bold template, honor that as one option and generate the remaining preview slots around it.

Read [STYLE_PRESETS.md](references/STYLE_PRESETS.md) for safe preset candidates. Read the compact bold template index [selection-index.json](references/bold-template-pack/selection-index.json) too, but do not read any `design.md` files yet.

| Mood                | Suggested Presets                                  |
| ------------------- | -------------------------------------------------- |
| Impressed/Confident | Bold Signal, Electric Studio, Dark Botanical       |
| Excited/Energized   | Creative Voltage, Neon Cyber, Split Pastel         |
| Calm/Focused        | Notebook Tabs, Paper & Ink, Swiss Modern           |
| Inspired/Moved      | Dark Botanical, Vintage Editorial, Pastel Geometry |

**Preview mix rules:**

- Generate 3 previews by default: 1 safe preset from `STYLE_PRESETS.md`, at least 1 bold template from `references/bold-template-pack/selection-index.json`, and 1 wildcard.
- The wildcard may be either a second bold template or a self-generated custom design. Choose whichever creates the strongest, most useful contrast for the user's occasion, audience, mood, and content.
- Do not force every expressive option to come from the template library. If the brief has a sharper, more specific design opportunity than the available templates, use the wildcard slot to design freely.
- For conservative or high-stakes decks, make the safe preset especially restrained; choose a calm, higher-formality bold template; make the wildcard either another restrained template or a custom design that feels authoritative rather than decorative.
- For expressive decks, keep the safe preset as a readable fallback; choose one strong bold template; make the wildcard adventurous, context-specific, and clearly different from both other previews.
- If bold template matches feel weak, use the wildcard as a custom design or fall back to another safe preset instead of forcing a template.

**Custom wildcard design rules:** follow Design Aesthetics; make a deliberate visual thesis (typography, committed palette, layout system, one strong graphic device) authored for this occasion and audience, that can expand into section, content, comparison and closing slides. Never render "custom", "wildcard" or design-process labels on the slide.

**Bold template selection rules:**

- Match user purpose and mood against `mood`, `tone`, `best_for`, `avoid_for`, `formality`, `density`, and `scheme`.
- Treat `best_for` examples as soft signals, not strict industry filters.
- Keep the three previews genuinely different from each other.
- After choosing bold template candidate(s), read only those candidate(s)' `preview.md` files at the `preview_md` paths in the selection index (relative to `references/`).
- Use `preview.md` only for title-slide previews. Do not read full `design.md` files until you pick the final template.
- Do not read or copy `template.html` unless the selected final `design.md` is missing a critical implementation detail.

**Preview authenticity rules (NON-NEGOTIABLE):**

- Every style preview must look like a real first slide from the user's deck, not a diagnostic card.
- Never render internal workflow text on a slide: no `preview`, `generated from`, `preview.md`, `template`, `preset`, `style option`, `Option A/B/C`, file names, paths, or source-doc labels.
- Never render template names or slug names on the slide itself. Template/style names belong only in the message to the user.
- Never render user requirement notes as slide content, such as "sharp and provocative", "safe option", "bold option", "for internal sharing", or "audience: ...", unless the user explicitly wants that exact phrase to appear in the deck.
- If the slide needs chrome, use real deck chrome only: the deck title, section title, date, author, company, page number, or a genuine content phrase from the user's material.
- Before opening previews, inspect the visible text and revise if any internal metadata appears.

Save previews to `.frontend-slides/slide-previews/` (style-a.html, style-b.html, style-c.html). Each should be self-contained and compact, showing one animated title slide.

Screenshot each preview (`chromium --headless --hide-scrollbars --window-size=1920,1080 --virtual-time-budget=4000 --screenshot=style-a.png style-a.html`) and look at the three images yourself.

### Step 2.1: Pick and continue

Pick the preview that best fits the occasion, audience, and content, and build the full deck in it right away. Keep the other two screenshots: you offer them as alternatives after delivery.

---

## Phase 3: Generate Presentation

Generate the full presentation using content from Phase 1 (text, or text + curated images) and style from Phase 2.

If images were provided, the slide outline already incorporates them from Step 1.2. If not, CSS-generated visuals (gradients, shapes, patterns) provide visual interest — this is a fully supported first-class path.

Apply the user's density choice throughout the deck:

- **Low density / speaker-led:** Use more slides with fewer ideas per slide. Favor large headings, short phrases, visual metaphors, section beats, quote/statement slides, and presenter-friendly pacing.
- **High density / reading-first:** Make slides more self-contained. Use structured grids, comparison tables, annotated diagrams, captions, and concise explanatory copy. Keep hierarchy strong so it feels designed, not like a document pasted onto slides.

If the user's stated needs are mixed, choose the closer of the two modes instead of inventing a middle option: live audience persuasion defaults low-density; async circulation or detailed review defaults high-density.

Never let high density become visual clutter. If a high-density slide starts to overflow, split it or redesign it into a clearer structure.

If you picked a bold template from `bold-template-pack`, read that one template's full `design.md` under `references/bold-template-pack/templates/<slug>/design.md` before generating. Do not read the other bold templates. Treat `design.md` as the design recipe:

- Preserve its fonts, palette, decorative vocabulary, spacing rhythm, and component grammar. For Korean, the Korean section above replaces the template's CJK section (written for Chinese, Latin fonts first): one Hangul family in every role, sizes raised to the quality floor.
- Generate the final deck as a fixed 1920×1080 stage scaled uniformly to the viewport, regardless of whether the source template originally used `deck-stage.js` or viewport-fluid CSS.
- Treat viewport-fluid values in `design.md` as design proportions to translate into 1920×1080 stage coordinates. Do not keep them as live viewport reflow rules in the final deck.
- Keep the output as a single self-contained Frontend Slides HTML file.
- Do not copy demo slide content or mimic the source template too literally.
- Use `template.html` only as a last-resort implementation reference for the selected template.
- After generating, verify both content overflow and panel overlap in rendered browser screenshots. `scrollHeight` checks alone are not enough because grid panels can visually cover each other.

If you picked the self-generated custom wildcard, treat that preview's CSS and layout as the design recipe:

- Preserve its fonts, palette, decorative vocabulary, spacing rhythm, grid logic, and component grammar.
- Expand the same visual system across the full deck. Do not switch to a preset or bold template once the custom direction is chosen.
- Design any missing slide layouts from that system rather than importing patterns from another style.
- Keep the output fixed-stage, single-file, and visually verified like every other deck.

**Before generating, read these supporting files:**

- [html-template.md](references/html-template.md) — HTML architecture and JS features
- [viewport-base.css](assets/viewport-base.css) — Mandatory CSS (include in full)
- [animation-patterns.md](references/animation-patterns.md) — Animation reference for the chosen feeling

**Key requirements:**

- Single self-contained HTML file, all CSS/JS inline
- Include the FULL contents of viewport-base.css in the `<style>` block
- Use fonts from Fontshare or Google Fonts — never system fonts (Korean: one Hangul-capable family, below)
- Animate *from* a hidden state and leave each element's base style in its final state (or use `.reveal`), so print and PDF show every element
- Add detailed comments explaining each section
- Every section needs a clear `/* === SECTION NAME === */` comment block

---

## Phase 4: PPT Conversion

When converting PowerPoint files:

1. **Extract content** — Run `python scripts/extract-pptx.py <input.pptx> <output_dir>` (install python-pptx if needed: `pip install python-pptx`)
2. **Review the extraction** — check slide titles, content summaries, and image counts yourself; report them at delivery
3. **Style selection** — Proceed to Phase 2 for style discovery
4. **Generate HTML** — Convert to chosen style, preserving all text, images (from assets/), slide order, and speaker notes (as HTML comments)

---

## Phase 5: Delivery

1. **Clean up** — Delete `.frontend-slides/slide-previews/` if it exists
2. **Hand over** — Send the HTML file and its PDF (Phase 6B) in the room. Room artifacts do not run JavaScript, so do not publish a deck as an `artifact-design` artifact.
3. **Summarize** — Tell the user:
   - File location, style name, slide count
   - Navigation: Arrow keys, Space, swipe/tap if enabled
   - How to customize: `:root` CSS variables for colors, font link for typography, `.reveal` class for animations
   - Inline text editing is available: Hover top-left corner or press E to enter edit mode, click any text to edit, Ctrl+S to save (saved in that viewer's browser; send the changes to you to update the file)
   - Decisions you made (purpose, density, slide count, style) and the two alternative style screenshots: offer to rebuild in either
   - Offer the natural post-draft actions: revisions, a live link (Phase 6A), or edits directly in the browser

---

## Phase 6: Share & Export

Always export the PDF (6B) and deliver it with the HTML. Offer a live link (6A) in one line of the delivery message; build it when the user asks, without holding back the files.

### 6A: Live link

- **Team link (default):** run `python3 scripts/embed-fonts.py <deck.html>` so the fonts travel with the file, then upload the HTML and its PDF with `open-design` and hand over its preview link. Anyone on the OpenDesign server's network can open it.
- **Public link on Vercel:** when the user wants public hosting on their own Vercel account, run `bash scripts/deploy.sh <path-to-presentation>` (a folder with `index.html` or a single HTML file). The first run asks the user to sign in with `vercel login`. Give the user the URL it prints; they can delete the project later at https://vercel.com/dashboard.

### 6B: Export to PDF

```bash
bash scripts/export-pdf.sh <path-to-html> [output.pdf]     # vector PDF via Chromium print: selectable text, embedded fonts
bash scripts/export-pdf.sh <path-to-html> --raster         # one screenshot per slide, for canvas/WebGL-heavy decks
```

The default prints with the `@page` and `@media print` rules from `viewport-base.css`: one 1920×1080 page per slide, every element in its final state, no controls. The script prints the page count and `pdffonts` output (`apt-get install -y poppler-utils` if missing): pages must equal the slide count and the declared font must be embedded (a variable web font is listed as Type 3 under its default instance name, e.g. `NotoSansKR-Thin`; that is the declared font). Render the pages (`pdftoppm -r 72 -png deck.pdf pg`) and look at every one. Mention that animations do not carry into the PDF.

---

## Supporting Files

Paths are relative to this skill's folder; run the scripts from there or with their full path.

| File                                               | Purpose                                                              | When to Read              |
| -------------------------------------------------- | -------------------------------------------------------------------- | ------------------------- |
| [STYLE_PRESETS.md](references/STYLE_PRESETS.md)               | 12 curated visual presets with colors, fonts, and signature elements | Phase 2 (style selection) |
| `references/bold-template-pack/selection-index.json` | Compact bold template metadata for candidate selection | Phase 2 (style selection) |
| `references/bold-template-pack/templates/*/preview.md` | Lightweight style cards for shortlisted bold title previews | Phase 2 after shortlisting |
| `references/bold-template-pack/templates/*/design.md` | Detailed design-system docs for the selected bold template only | Phase 3 after you pick |
| [viewport-base.css](assets/viewport-base.css)             | Mandatory fixed-stage CSS — copy into every presentation             | Phase 3 (generation)      |
| [html-template.md](references/html-template.md)               | HTML structure, JS features, code quality standards                  | Phase 3 (generation)      |
| [animation-patterns.md](references/animation-patterns.md)     | CSS/JS animation snippets and effect-to-feeling guide                | Phase 3 (generation)      |
| [scripts/extract-pptx.py](scripts/extract-pptx.py) | Python script for PPT content extraction                             | Phase 4 (conversion)      |
| [scripts/deploy.sh](scripts/deploy.sh)             | Deploy slides to Vercel for instant sharing                          | Phase 6 (sharing)         |
| [scripts/export-pdf.sh](scripts/export-pdf.sh)     | Export slides to PDF (vector default, `--raster` option)             | Phase 6 (sharing)         |
| [scripts/check-deck.py](scripts/check-deck.py)     | Layout, size-floor and Korean typography gate                        | Phase 3 (after generating)|
| [scripts/embed-fonts.py](scripts/embed-fonts.py)   | Put web fonts inside the HTML before sharing                         | Phase 6 (sharing)         |
