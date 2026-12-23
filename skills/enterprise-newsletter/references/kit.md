# Kit reference

Everything is a method of `Mail`. Text fields take `**굵게**`, `[글자](https://…)`, a line break, a blank line for a new paragraph, and lines starting with `- ` for a list. `www.` and mail addresses work as links too. HTML in a text is shown as typed.

`Mail(theme, subject, preheader="", brand=None, name=None, image_base=None, lang="ko", **options)`. For an English newsletter `lang="en"`: the kit's own words (수신 거부, 출처, 단위, 자료 없음), the calendar and the fonts change with it.

## Themes

A theme sets type, spacing, section titles and surfaces. It is independent of the template: any template runs with any theme (`Mail("journal", …)` in `staff.py`).

| Theme | Character | Used by |
|---|---|---|
| `staff` | 다정한 굵은 고딕, 노란 면, 둥근 모서리 | staff |
| `letter` | 본문까지 명조, 좁은 폭, 색 거의 없음 | letter |
| `board` | 작은 글자, 굵은 검정 줄, 왼쪽 곁제목 | briefing |
| `market` | 색면, 아주 큰 제목 | shop |
| `stage` | 어두운 무대, 가는 글자, 가운데 정렬 | launch |
| `poster` | 바탕 전체가 브랜드 색, 가장 큰 제목 | invite |
| `journal` | 명조 제목, 왼쪽 곁제목, 가는 줄 | digest |
| `product` | 회백 바탕, 꼬리표, 둥근 화면 | release |
| `public` | 18px 본문, 검정 이름표 제목 | public |
| `field` | 명조, 넓은 여백, 짙은 자연색 | donor |

`brand="#…"` (hex) re-mixes buttons, tints and dark fields; text stays readable with any colour, and a very light one (노랑) is used for surfaces while text and buttons turn dark. Fine tuning as options: `spot`, `tint`, `deep`, `page`, `h0` (hero size), `size` (body), `gap`, `radius`, `width`, `align` (`left`, `center`), `section` (`big`, `rule`, `hair`, `tab`, `center`, `side`), `btn` (`solid`, `square`, `outline`, `text`), `kicker` (`plain`, `pill`).

## Colour fields

`with m.on("brand"):` puts the blocks inside on a full-width field: `brand`, `deep` (dark), `spot` (second colour), `tint` (pale), `card` (normal). One or two per mail, for the part that differs in kind: the poll, the numbers, the request.

## Blocks

**Opening**

| Call | Notes |
|---|---|
| `masthead(name, issue, date, tagline, style, logo, url)` | `style`: `line` small name and rule · `plate` large newspaper name · `band` colour band · `mark` centred. `logo="logo.png"` replaces the name |
| `hero(title, text, image, alt, kicker, button, layout, ratio, focus, size, url)` | `layout`: `top` picture first · `bottom` words first · `inset` picture inside the margins · `split` side by side. Without a picture, words only. Break the title with `\n` where the meaning breaks |

**Reading**

| Call | Notes |
|---|---|
| `section(title, note)` | Title for what follows; written only if something follows. `section("")` ends a side title |
| `text(body, lead=False)` | Paragraphs |
| `article(title, body, image, alt, kicker, link=("더 보기", url), byline, caption, size="l/m/s")` | A full story |
| `side(title, body, image, alt, flip, ratio, share)` | Words beside a picture |
| `stories([dict(title=, text=, image=, alt=, kicker=, link=)])` | Several small stories, any number |
| `quote(text, who, image)` · `note(text, title)` · `picture(image, alt, caption, bleed)` · `gallery([(image, alt, caption)])` | Real quotes only. Gallery takes 1 to 9 |

**Lists**

| Call | Notes |
|---|---|
| `dates([(when, title, text, url)], style, hl=[1])` | Deadlines, programme, steps, notices, fixes. `list` · `big` for hours and days · `tag` for labels. `hl`: rows to stress. An empty `when` is fine |
| `facts([(label, value)])` | 언제, 어디서, 얼마 |
| `calendar(2027, 1, {6: "행사"}, closed=[1])` | Month with marked days; explain them with `dates` below |
| `people([(name, role, text, image)])` · `products([(name, price, text, image, url)])` | Pictures optional, also for some rows only. Products without pictures become a price list |
| `table(head, rows, hl, hl_col, title, note, total)` | Up to 4 columns fit a phone |

**Numbers and charts**

| Call | Notes |
|---|---|
| `numbers([(value, label, note)], style, hl)` | `row` 2 to 4 · `list` · `one` a single huge number. `note` holds the base: "지난해 같은 달 24건" |
| `bars(title, [(label, value)], unit, hl, sub, note, source, digits)` | Compare items. Values are numbers or number texts (`"1,234"`). Negative ones go left, `None` prints "자료 없음", never 0. Decimals follow the data; `digits` sets them |
| `columns(…same…)` | Change over 3 to 12 periods |
| `share(title, [(label, value)], unit, hl)` | Parts of a whole, up to 5. Percentages add up to 100. With a negative or missing part it is drawn as bars |
| `strip(cols, [(label, [0,1,2])], note)` | When something happens: months, weekdays, hours; 1 pale, 2 strong |

Charts are HTML table cells, not pictures: they show with images off, stay sharp, follow dark mode and need no hosting. For a line chart or a map, draw an SVG and use `picture` with the finding in `alt` and `caption`. The chart title says what the reader should see; `hl` marks the bar the title is about.

**Asking and closing**

| Call | Notes |
|---|---|
| `ask(title, text, due, button=("신청하기", url))` · `button(label, url)` | The one request |
| `poll(question, options, to="hr@…")` | Each option opens a reply mail, no survey tool needed; or give `(text, url)` pairs |
| `sign(name, role, image)` | Letters |
| `sources([(text, url)])` | Research mail only. `[1]` anywhere in the text links to source 1 |
| `footer(org, [lines], links, unsubscribe, why)` | `unsubscribe`: address or link, for mail that leaves the company |
| `raw(html, text)` | Your own table for an idea of your own; see the hour strip in `launch.py`. Inline styles, tables; colours in `m.p["acc"]`, `m.p["ink"]`, `m.p["bg"]` |

## Output

`m.save()` writes `out/<file name>/`, or the folder in `python3 mynews.py --out FOLDER`. Keep `images/` next to `newsletter.html`; renaming or moving the HTML alone loses the pictures.
- `newsletter.html`, `newsletter.txt` (same content, plain sentences), `newsletter.eml` (both plus the pictures inside), `images/`
- `preview/`: `desktop.png`, `phone.png` (390 px), `dark.png`, `noimage.png` (pictures and `<style>` gone, the plainest mail program), `all.png` (side by side)

The report lists links still missing ("to fill") and whatever could not be shown as given ("note"). Nothing stops the build. `save(preview=False)` skips the pictures.

## What it survives, and limits

Tables with inline styles; columns that stack without media queries; padding buttons that Outlook for Windows also paints; Outlook gets 맑은 고딕 and square corners. Gmail cuts mail over 102 KB of HTML (samples are 16 to 36 KB). Naver, Daum and others may drop `<style>`: then titles are larger on a phone and dark mode is the program's own. Gmail and some others recolour mail in dark mode by themselves. Fonts are the reader's own: Pretendard or Apple SD Gothic Neo, 맑은 고딕, or a serif where the theme has one.
