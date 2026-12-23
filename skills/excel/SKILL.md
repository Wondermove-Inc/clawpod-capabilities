---
name: excel
description: "Use when a spreadsheet file is the input or output: create, read, edit, clean, or convert .xlsx, .xlsm, .csv, or .tsv files, including formulas, formatting, and charts. For Google Sheets use google-workspace."
---

# Excel workbooks

| Task | Do this |
|---|---|
| **New report, dashboard, model, schedule, form** | Closest sample below + `scripts/xlkit.py` |
| **Messy CSV/Excel → clean data** | One file, once: `scripts/sample_cleaning.py`. New rows keep coming: `scripts/sample_live.py` (formulas clean them). Always keep the original |
| **A form someone fills in every month** | `scripts/sample_monthly.py` (`Book.monthly()`) |
| **Change an existing file** | `references/editing.md` first: openpyxl silently drops pictures, shapes and sparklines on save |
| **Answer a question from a file** | `gridcraft-cli cat file.xlsx --sheet S --range A1:H20 [--formulas]` (values as shown), `info file.xlsx --json`, `eval '=SUM(B2:B9)' --in file.xlsx`, or `pandas.read_excel` |
| **xlsx → PDF** | `python3 scripts/xlsx_to_pdf.py in.xlsx out.pdf` (correct Korean; leaves the kit's data and calculation sheets out, `--all` prints them, `--sheet S` picks) |

Paths are relative to this skill's directory. `openpyxl` and `pandas` are installed; LibreOffice is not. GridCraft (desktop app and `gridcraft-cli`) calculates and converts.

## Making a workbook people want to read

1. **Decide the reader and the decision**, then explore the data in pandas until you can write the conclusion in one sentence. `references/design.md` covers storyline, wording, chart choice, units and what survives new data: read it once before a report.
2. **Look at the previews and pick the closest sample for structure.** Read that image, then its script.

| Sample (`scripts/`) | Preview (`references/previews/`) | Theme here | Take from it |
|---|---|---|---|
| `sample_dashboard.py` | `sample_dashboard.jpg` | board | 임원 대시보드: month and segment selectors, live sentences, KPI vs target and last year, ranking that admits new names, raw data |
| `sample_model.py` | `sample_model.jpg` | ledger | 손익·투자 모델: assumptions with sources, three scenarios at once, selector, NPV/IRR |
| `sample_wbs.py` | `sample_wbs.jpg` | works | 일정표: date-driven Gantt, delay flags, weekly status page |
| `sample_quote.py` | `sample_quote.jpg` | civic | 견적서·거래명세서: one input sheet, two A4 forms, amount in Hangul |
| `sample_cleaning.py` | `sample_cleaning.jpg` | plum | 데이터 정제, one time: rules in Python, change log, reconciliation, items to confirm, analysis |
| `sample_monthly.py` | `sample_monthly.jpg` | ledger | 월별 입력 장부: month × branch form the user fills in, summary and charts follow the last complete month, the branch in trouble gets the accent |
| `sample_live.py` | `sample_live.jpg` | works | 붙여 넣는 장부: raw rows appended every week, cleaned and summed by formulas |

3. **Choose the theme separately, by reader and brand** (table in `references/kit.md`): the sample's theme is not part of the sample. A finance report built like the dashboard is `ledger`; a city hall's is `civic`; with a company colour, derive a theme from it in one line.
4. **Write your own script with the kit** (`references/kit.md`): `Book(theme)`, `sheet()`, `title/message/kpis/table/chart/notes`, `data()`, `ranking()`, `monthly()`, `derive()`, `save()`. Spacing, alignment, number formats, freeze panes, navigation links and A4 print setup come with it. Point the accent colour (`focus=`) at the item the reader must act on, not at the first one. Keep only the columns, KPIs and blocks you have data for: drop an empty column or field instead of filling it with "-" or a placeholder.
5. **Look once and polish:** `python3 scripts/xlsx_to_pdf.py out.xlsx look.pdf --png`, then Read `look-1.png`, `look-2.png` …. Fix what you would not want to hand to a director: `####`, cut text, half-empty pages, labels on top of each other, headings that only name a topic.
6. **Hand over** with the conclusion, what you assumed, what is missing, and what the user must do when data changes (see the table in `design.md`).

## Rules for the content

- **Formulas, not pasted results.** Totals, rates, rankings and sentences recalculate when inputs change. Try one or two formulas and compare with pandas before filling a grid: a clean recalculation proves they evaluate, not that they are right.
- **Follow the user's spec literally:** their tab names, headers and formulas win over any sample.
- **One font:** 맑은 고딕 for Korean (the kit's default), Arial for English-only files.
- **Every assumption in its own labelled cell**, with its source beside it. Never invent a figure; leave it visibly missing.
- **Files to be filled in** need a colour key for input cells (`legend()`) and one realistic example row. Don't add such a row to a file you were asked to edit.
- **CSV for Korean Excel users:** write `encoding="utf-8-sig"`; read `utf-8-sig`, then `cp949`.

## Recalculate

openpyxl stores formulas without results, so previews, phones and pandas show blanks. `Book.save()` and `edit()` recalculate by themselves. For any other file: `python3 scripts/xlkit.py recalc file.xlsx` writes the results into the file, leaves the rest untouched and names every cell holding an error, circular references included. Cells using a macro function or another workbook keep their earlier value, and it says which. Fix the ones you introduced; compare with the original's cached values to tell inherited ones.

## Functions that work in older Excel

- Use `SUMIFS`, `COUNTIFS`, `INDEX`/`MATCH`, `IFERROR`, `SUMPRODUCT`, `EDATE`, `NETWORKDAYS`. Array steps work without Ctrl+Shift+Enter inside `INDEX(…,0)`: `MATCH(TRUE,INDEX(rng>0,0),0)`.
- `TEXTJOIN`, `CONCAT`, `IFS`, `SWITCH`, `MAXIFS`, `MINIFS` need the `_xlfn.` prefix when written by openpyxl, and Excel 2019 or later.
- Not `XLOOKUP`, `XMATCH`, `FILTER`, `SORT`, `UNIQUE`, `SEQUENCE`: they fail before Excel 2021, and openpyxl files keep only their first cell. `ranking()` does sort + unique with old functions.

## openpyxl gotchas

- Reading a model takes two loads: the default gives formulas, `data_only=True` gives cached values. Never save the `data_only` one: every formula becomes a constant.
- In a merged range only the top-left cell is writable.
- `.xlsm` needs `keep_vba=True`.
- Sheet names with spaces or symbols are quoted in formulas: `='월별 손익'!B5`.
- A formula into another file (`[1]Sheet!A1`) loses its cached value on save; copy the value first.
- Raw openpyxl charts need `axis.delete = False`, `roundedCorners = False` and no automatic title; the kit sets these.

## Financial models only

These conventions are for models and input sheets, not for reports, where they would turn every linked number green. The user's or the file's own convention wins.

- **Text colour:** blue `0000FF` typed inputs · black formulas · green links to other sheets (optional) · red links to other files. Light yellow fill on cells to change.
- **Numbers:** unit once in the header; zero as `-`; negatives in parentheses `#,##0,,_);(#,##0,,);-_)`; rates stored as fractions; multiples `0.0"배"`; years without a thousands separator.
- **Structure:** assumptions referenced, never typed into formulas (`=B5*(1+$B$6)`); the same formula across every period; guard zero denominators.

_Modified by Wondermove for ClawPod: LibreOffice recalculation (`scripts/recalc.py`, `scripts/office/`) replaced with GridCraft; added `scripts/xlkit.py` (themes, components, edit and recalc without loss), `scripts/xlsx_to_pdf.py`, seven finished Korean samples with previews and the guides in `references/`; body rewritten around them; renamed from `xlsx` to `excel`; the frontmatter description was shortened and the `license` key removed (the registry allows only name and description; terms remain in LICENSE.txt). Original: anthropics/skills@2c5958e._
