# Kit components

`const k = require('…/scripts/kit/kit.js')({ theme, title, org, numbered, margin })`, then `k.save(file, body, { header, footer, footnotes })`. `body` is an array of the calls below, nested as you like. Text takes `**bold**`, `[^1]` footnotes and `\n`.

## Themes

| Theme | For | Look |
|---|---|---|
| `pine` | board and analysis reports | deep green, ruled numbered headings, light ruled tables |
| `ember` | proposals, business plans | brown-black and vermilion, large coloured headings, solid table heads |
| `wine` | finance, audit, HR | burgundy, underlined headings, tinted table heads |
| `ochre` | training, culture, social contribution | warm ochre, large coloured headings, tinted table heads |
| `navy` | public bodies, 기안, 공문 | navy, underlined headings, 11pt body, gridded tables |
| `cobalt` | minutes, memos, working papers | compact headings without numbers, tighter margins and tables |
| `mono` | contracts, regulations | black and grey only, gridded tables |

Company colours: `theme: { ...kit.themes.pine, accent: 'C8102E', mid: 'E08A98', pale: 'FBF0F2' }` (from `const kit = require('…/kit.js')`). Keep `accent` dark enough for white text. `numbered: false` turns heading numbers off, as does `{ number: false }` on one heading.

## First page

- `cover.editorial({ kind, title, message, numbers: [kpi…], meta: [[label, value]…] })` — `cover.block({ kind, title, subtitle, meta })` — `cover.side` and `cover.tiles` take the same as `block` — `cover.official({ kind, title, subtitle, date })`. The title is sized to its longest line; break it with `\n`. Up to three `numbers`/`meta`.
- `masthead({ kind, title, meta, sign: ['담당', '팀장'], size })`: top of a one- or two-page document; `sign` adds the 결재란.
- `letter({ slogan, agency, to, via, subject, body, attachments, sender, recipients, sign, cooperation, docNo, date, address, contact, disclosure })`: a complete 공문. `body` is an `official` list (a single item gets no number); 끝. is added after the attachments or the last sentence. `recipients: [...]` writes 수신자 참조 and the 수신자 list. The sender's block sits at the foot of the last page.
- `toc({ levels: '1-2', title })`: does not start a new page; follow it with `summary` to fill the page.

Fields and columns without data are left out by themselves: owners in `schedule`, levels and owners in `risks`, empty `meta`, unused `letter` lines. Leave them undefined; don't type a placeholder.

## Text

- `h1(text, { newPage, number })` (flows on after the previous section unless `newPage`; use that only for a section that fills its page), `h2`, `h3`, `lead` (one or two sentences under an h1), `p`, `small`, `p(text, { keepNext: true })` for a sentence that introduces the table or figure right after it (so a heading and one sentence are not left behind at a page end), `appendix(title)` (new page, 부록 A, B…).
- `list(items, 'bullet' | 'number' | 'gaejo' | 'official', { continue: true })`: a nested array is one level down; `continue` carries on the previous numbering.
- `chapter(title)`, `article(title, text | [항, [호, [목]], 항])`, `attachments(['계획서 1부'])` (붙임 … 끝.). `chapter('부칙')` has no number and starts again at 제1조.

## Blocks

- `summary({ label, message, points: [[name, text]…], ask, askLabel })`, `kpis([{ label, value, unit, note, tone: 'bad' }])` (3–4), `callout(label, text)`, `note(text | [texts])`.
- `change({ title, labels: ['도입 전', '도입 후'], items: [{ label, note, before, after, unit, delta: '+68%', tone: 'bad' }], source })`: before → after pairs in a compact table, instead of a two-bar chart.
- `split([2, 1], () => left, () => right)`, `columns(() => [...])` (two-column section), `landscape(() => [...])`. Pass functions so charts and tables inside take the new width.
- `approval(['담당', '팀장', '대표이사'], { names, date })`, `signatures([{ role, lines: [[label, value]…] }, …], { date })` (the last line gets (인)).
- `gap(pt)`, `pageBreak()`.

## Tables

`table({ head, rows, title, unit, source, total, emphasis: row, pick: column, groups: [rows], zebra, widths, align: 'llrc', height, valign })`

- A cell is a string, a number (thousands separators added) or `{ text, bold, color, fill, align, span }`. A one-cell row becomes a group heading. Row and column indexes start at 0, not counting the head.
- Numbers keep the decimals you give. Years stay `2026` in a column (or `kpis` item) named 연도, 년도 or 년; elsewhere pass years as strings.
- Numbers with units or signs (`+23명`, `7.9%`, `△4`) align right by themselves; give `align` only to override. Widths are ratios, worked out from the content when left out.
- The head repeats on every page. Tables up to 5 rows stay whole with their title and source; longer ones may break after the third row.
- `compare` = `table` with `pick` for the recommended option. `risks([{ risk, likelihood: '높음', impact: '중간', response, owner }], { title })`.
- `schedule({ title, periods: ['1월', …], tasks: [{ name, owner, bars: [[from, to, label, strong]] }], source, nameWidth, ownerWidth })`: periods count from 1; overlapping bars go on separate lines, parts outside the periods are cut with a warning; the 담당 column appears only when a task has an `owner`.

## Figures and charts

`figure({ title, unit, chart: () => k.bar({…}), source, aside: { big: '31분', text } })`, or `image: { file, width: mm, alt }` instead of `chart` for a photo or screenshot.

| Chart | Options (all: `cats`, `fmt` Excel format, `height` in mm, `alt`) |
|---|---|
| `column` | `values`, `highlight: index or [..]`, `min`, `max`; or `series: [{ name, values }]`, first one strong (put 실적 before 목표) |
| `bar` | `values` in the order to show (largest first), `highlight`; keep names under about 8 characters in half-width figures |
| `line` | `series: [{ name, values, strong: true }, …]`, `target: { name, value }`, `min`, `max`, `interval`. Each line is labelled at its last value; labels that would touch are set side by side. `label: false` drops one |
| `stack` | `series` (best up to three), `horizontal`, `percent`; the message goes in the first series |
| `waterfall` | `values`: start, changes, `null` for each total. May start below or cross zero. Give it full width when names are long |

Negative values work in every chart. In `column`, `bar` and `waterfall` with negatives the value stands under the bar's name (several series with negatives have no value labels), and a light grid with its numbers shows where zero is.

Edits stay right: the cells the kit adds to a chart's data sheet (end labels of `line`, everything but the last two columns of `waterfall`, names with values) are formulas. In a `waterfall` the user edits 이름 and 변화; in a chart with negatives, the values and 이름.
