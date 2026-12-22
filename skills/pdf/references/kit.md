# Print kit reference

Read only the page you want to imitate. Page N of a sample: `awk -v n=3 '/<section/{c++} c==n' templates/report.html`

| Sample | Pages |
|---|---|
| `report.html` | 1 cover · 2 summary, KPIs, contents · 3 columns, timeline · 4 lines beside ranking, note · 5 big number, table with one column stressed · 6 ranking, table with one row stressed, quote · 7 ranking beside text, options table · 8 bridge, gantt, decision request, targets · 9 appendix in two columns |
| `brochure.html` (landscape) | 1 cover · 2 one huge number beside a ranking · 3 dark page: process with drawings and numbers · 4 wide line chart · 5 customer case, half coloured · 6 price table · 7 steps and gantt · 8 contact |
| `guide.html` | 1 title with the answer · 2 steps · 3 limits tables, worked example · 4 allowed / not allowed · 5 checklist, steps · 6 FAQ, contacts |
| `components.html` | 1-2 all charts · 3 pair, KPIs, versus, timeline, coloured surfaces, footnotes · 4 chapter opener · 5-8 covers |

## Page types

| Markup | Use |
|---|---|
| `<section class="sheet">` | One page with margins, footer (document title) and page number. Its direct children are the blocks of the page: wrap a heading and its text in one `<div>`. A `lead` paragraph right after the header stays close to it and to the next block. On a light page kit.js uses the spare height by itself: charts grow within limits, table rows open up, then the gaps widen a little. `sheet top` switches that off. |
| `<section class="full">` | Edge-to-edge page, no automatic footer: covers, coloured pages. Add `data-foot=""` for footer and number. Colour with `dark`, `brand` or `tint`. |
| `<section class="full cover …">`, `<section class="full opener dark">` | Cover; chapter opener for documents over about 20 pages. |
| `<section class="flow">` | Long text (regulations, minutes, interviews) that runs over as many pages as it needs. Headings stay with their text, rows and figures are not split, table heads repeat. |

A page that is too full, `sheet` or `full`, continues on an extra page, so the page count tells you: number of sections = number of pages (except `flow`).

**Contents:** `<ol class="toc"><li><a href="#id">제목</a></li></ol>` with `id` on the headings; page numbers fill themselves. For headings after or inside a `flow`, print once, read the numbers and write them as `<a href="#id" data-page="12">`:
`python3 -c "from pypdf import PdfReader as R; r=R('out.pdf'); f=lambda o:[f(x) if isinstance(x,list) else print(r.get_destination_page_number(x)+1, x.title) for x in o]; f(r.outline)"`

**Landscape:** after the kit.css link add `<style>@page{size:A4 landscape} :root{--pw:297mm;--ph:210mm;--body:11.5pt;--chart-zoom:1.18}</style>`. Other sizes the same way (`A5`: 148 × 210 mm). Margins: `--mt --mx --mb`.

**Printing house:** the PDF has no bleed or crop marks. For office printing nothing is needed. If a printer asks for 3 mm bleed, set the page 6 mm larger (`@page{size:216mm 303mm}`, `--pw:216mm;--ph:303mm`, margins + 3 mm).

## Themes

`<html data-theme="…">`: `institute` (reports, research: serif, brick) · `civic` (guides, public notices: larger text, green) · `studio` (proposals, brochures: heavy type, cobalt) · `board` (one-page results: dense, ochre) · `ledger` (quotes, invoices, certificates: ink blue).

Company colour: `<style>:root{--accent:#0b5c8a}</style>` after kit.css. Greys, tints, muted bars and the dark cover colour are mixed from it, so in every theme set only this one. White text must be readable on it. For a second brand colour on dark pages add `body{--spark:#…}`, for another dark `body{--dark:#…}`.

## Covers

`<section class="full cover dark">` or `brand`, with the drawing as first child: `<script type="application/json" data-cover="bars">{"x":["2024","2025","2026"],"v":[301,365,426],"unit":"억 원"}</script>`. It draws the document's own figures. Pick by what the document is about, not by the sample you started from:

| `data-cover` | Subject | Data |
|---|---|---|
| `bars` | growth or decline over years, quarters | `x`, `v`, `unit`, `hl` (last if absent) |
| `line` | a steady change, monitoring, a record | `x`, `v`, `unit`, `min`, `hl` |
| `dots` | how much falls on each hour, day, place (3-7) | `x`, `v` |
| `field` | a share of the whole: survey, coverage | `"v":[27]` |
| `number` | one result says it all | `"text":"40%"` |
| none | quotes from policy, letters, no figures | plain colour and a strong title, or the user's photo |

A reader should be able to tell what the drawing shows: say it in the title, the subtitle or one small line. The same organisation's next report gets another pattern or `brand` instead of `dark`.

## Blocks

| Class | What |
|---|---|
| `row` with `style="--c:5fr 7fr;--gap:10mm"` | Columns of any width; `fill` equal height, `end` bottom aligned. `stack` spaces children vertically, `cols` flows text in 2 columns (`cols three`) |
| `kicker`, `lead`, `small`, `sub`, `src`, `mark` | Label above a heading, opening paragraph, small text, grey text, source line, highlighter |
| `kpis` > `div` > `span` label, `b` number with `small` unit, `em` comparison | 3-4 numbers; `hl` on the one that matters. Long numbers shrink to fit; "12.3억 원" reads better than 11 digits |
| `big`, `big md` | One huge number |
| `table` | First column left, the rest right aligned. `text` all left, `tight` / `airy` rows, `tr.hl`, `td.hl` (column), `tr.total`, `td.l`, `td.c`, `<small>` second line. Set widths with `<colgroup>`. A table whose numbers do not fit gets narrower padding and smaller type by itself; from about 8 columns of long numbers use a larger unit (백만 원) or landscape |
| `thead` (div above a table) with `h3` and `span.unit` | Title left, unit right |
| `timeline` (`li.next` = still to come), `steps`, `gantt` (`--n` columns, `--from`, `--to`) | Time and process |
| `versus` | Two sides, the second one emphasised |
| `note`, `ask`, `pull` with `cite`, `facts` (`dl`), `check`, `notes` (footnotes) | Callout, decision requested, quotation, label/value list, checklist, notes |
| `cover-meta`, `sumline`, `parties`, `seal` | Cover footer, total line, two parties, seal position |
| `push`, `grow` | In `full` pages: push to the bottom, take the spare height |

## Charts

`<figure><figcaption>제목 <small>범위, 단위</small></figcaption><script type="application/json" data-chart="TYPE">{…}</script><p class="src">자료: …</p></figure>`

They are drawn as vector SVG with real text. A mistake in the JSON prints a red message at that place.

| Type | Data |
|---|---|
| `column` | `x`, `v`; or `series:[{name,v}]` with `hlSeries`. `est:[3]` hatched forecast bars |
| `line` | `x`, `v` or `series`, `hl` (bold series), `mark:[0,3]` labelled points, `band:{from,to,label}`, `min`, `max` |
| `stack` | `x`, `series`, `hl` series to emphasise; negative parts go below the line |
| `share` | `x`, `series`, `hl`. Give counts or percentages: shown as % of the row; with a `unit` ("명") the counts are shown |
| `rank` | `x`, `v`, `hl`, `prev`, `prevLabel`, `"sort":false` |
| `bridge` | `x`, `v`: first and last are totals, the others changes; may go below zero. `null` as the last value: the total is computed |
| `pair` | One before/after comparison: `x` (two), `v` (two), `unit`; the change is computed (`change` overrides it; from zero or a loss it shows the difference instead of a %). 24 mm high; use it instead of a two-bar `column` |
| `slope` | `x` (two), `series` with two values, `hl`, `min` |
| `donut` | `x`, `v`, `hl`; % or `unit` as in `share`; `waffle`: `"v":[27]` |

Common: `h` height in mm (on a light `sheet` a chart may grow, less the fewer bars it has; `max_h` sets the limit), `unit`, `hl` index or list, `digits`, `null` = no figure (never drawn as 0), `ref:{v,label}` (column, line, rank), `note:{i,text}` (column, line, stack, bridge; `\n` breaks the line), `alt` text for screen readers (written automatically if absent). `\n` in `x` breaks labels.

## Fonts

Chromium embeds a static TrueType-outline font (the kit's files) as one ordinary CID TrueType font. The installed Noto CJK `.ttc` faces have CFF outlines, which Chromium can only embed as many Type 3 fonts: still sharp vector, selectable and searchable, but larger files, and some printing houses reject them. Variable fonts give Type 3 as well. A company font works if you load a static `.ttf` with `@font-face`. The serif has Hangul, Latin and symbols; Hanja falls back to installed Noto.
