---
name: excel
description: "Use when a spreadsheet file is the input or output: create, read, edit, clean, or convert .xlsx, .xlsm, .csv, or .tsv files, including formulas, formatting, and charts. For Google Sheets use google-workspace."
---

# XLSX creation, editing, and analysis

| Task | Approach |
|---|---|
| **Create** or **edit** with formulas/formatting | `openpyxl` — see gotchas below |
| **Bulk data** in or out | `pandas` (`read_excel`, `to_excel`) |
| **Quick look** at a sheet | `gridcraft-cli cat file.xlsx --sheet S` — values as formatted for the reader (`markitdown file.xlsx` prints raw unformatted numbers) |
| **Read** a model (formulas *and* values) | two `load_workbook` passes — see gotchas |

> `openpyxl` and `pandas` are in the agent image; `markitdown` is not. Install per session only what is missing: `python3 -c "import markitdown" 2>/dev/null || pip install -q 'markitdown[xlsx]'`.

## On ClawPod: use GridCraft

ClawPod agents have ArtCraft Office: the **GridCraft** desktop app (Applications → Office) and `gridcraft-cli`. LibreOffice is not installed — `soffice` only prints the ArtCraft app list — so recalculation and conversion use GridCraft:

- **Read:** `gridcraft-cli cat file.xlsx [--sheet S] [--range A1:D20] [--formulas]`; `info --json` lists sheets, used ranges, tables, charts and names; `eval '=SUM(A1:A9)' --in file.xlsx` tests one formula.
- **Convert:** `gridcraft-cli convert in out` between xlsx, csv, tsv, json, html and pdf.
- **Edit without a window:** `gridcraft-cli run --in in.xlsx --cmd 'id={json}' … --out out.xlsx`; `gridcraft-cli commands --search X` finds commands.
- **Visual work** the user should see: open the workbook in GridCraft on the desktop.

> Script paths below are relative to this skill's directory. **Korean content:** read `references/korean.md` and start from `scripts/example_kpi_ko.py` (verified Korean KPI workbook with a combo chart).

## Requirements for every output

- **One font throughout** unless the user says otherwise: Malgun Gothic when the workbook has Korean, else Arial.
- **Zero formula errors.** Never ship while the error check after recalculating names any cell. If you think an error predates you, prove it: load the *original* with `data_only=True` and look at that cell. An error you introduced looks exactly like one you inherited.
- **Use formulas, never hardcoded results.** Write `sheet['B10'] = '=SUM(B2:B9)'`, not the Python-computed total. The sheet must recalculate when its inputs change.
- **Follow the user's spec literally.** Exact tab names, exact column headers, and the formula they spelled out. A redesign that computes something else fails, however elegant.
- **Document every assumption and hardcoded number** where the reader will see it — a cell comment, or an adjacent cell at a table's end. Cite a real source when one exists (`Source: Company 10-K, FY2024, Page 45, Revenue Note, [SEC EDGAR URL]`); when the number came from the user, say so plainly.
- **A workbook *you create* for someone to fill in** needs a short legend naming which cells to edit, and one example row of realistic values showing the expected format. Never add such a row to a file you were asked to edit.
- **Editing an existing file: match its conventions exactly.** They override every guideline here. Find its designated input cells first — a distinct font color, fill, or shading marks them — write only there, and leave every existing formula untouched.

## Recalculate (mandatory whenever the file contains formulas)

openpyxl writes formulas as strings with **no cached values**. Until you recalculate, every formula cell reads back as `None` to anything reading cached values — `pandas`, `load_workbook(data_only=True)`, and most previewers.

```bash
gridcraft-cli convert output.xlsx output.xlsx     # recalculates and rewrites in place, formulas kept
python3 -c "import sys,openpyxl; E={'#DIV/0!','#N/A','#NAME?','#REF!','#VALUE!','#NUM!','#NULL!'}; wb=openpyxl.load_workbook(sys.argv[1],data_only=True); e=[f'{ws.title}!{c.coordinate}={c.value}' for ws in wb for r in ws.iter_rows() for c in r if c.value in E]; print(len(e), e[:100])" output.xlsx
gridcraft-cli check output.xlsx                   # exits 1 if a cached value or the XLSX round trip differs
```

GridCraft computes every formula in milliseconds and writes each result as the cell's cached value. The one-liner prints how many cells hold an error value and names up to 100 of them. Fix what it names, recalculate, and run it again until it prints `0 []`.

**A green recalc proves your formulas *evaluate*, not that they are *right*.** An off-by-one range or a reference to the wrong row yields a clean, error-free file with wrong numbers. Write 2–3 formulas first and check they pull the values you expect, before building out a grid.

**A workbook that links to another file loses those links** if you re-save it with openpyxl and then recalculate. Such a formula reads `='[1]Returns Analysis'!$B$2` — the `[1]` is an index into the workbook's external-reference list, naming a *separate file on disk*, not a sheet. That file is rarely present here, so the cell's cached value is the only thing holding its data. openpyxl strips that value on save, and recalculating cannot bring it back — copy those cells' values out of the original before you save over them.

## Look at it (every sheet, after recalculating)

```bash
gridcraft-cli cat output.xlsx --sheet "S"        # values exactly as formatted: units, %, labels
gridcraft-cli convert output.xlsx look.pdf --sheet "S" && pdftoppm -png -r 80 look.pdf look   # quick look, then Read look-*.png
# If Korean shows as boxes or another font there, look at each sheet as HTML instead (table + charts as SVG):
gridcraft-cli convert output.xlsx s.html --sheet "S"
sed -i 's/<html>/<html lang="ko">/; s#</head>#<style>table,svg{font-family:"Noto Sans CJK KR",sans-serif}</style></head>#' s.html
chromium --headless --no-sandbox --screenshot=s.png --window-size=1400,1000 "file://$PWD/s.html"   # Read s.png
```

Check: every chart and table fully inside the screenshot (enlarge the window if not), no clipped labels, numbers in the declared format, the font used in the file (`openpyxl` `cell.font.name`) is the one you meant to ship.

## Choosing formulas that survive verification

The user's Excel may be older than yours, and a function it cannot evaluate shows as `#NAME?` when they open the file.

- **Prefer Excel-2007-era functions** — `SUMIFS`, `INDEX`, `MATCH`, `IFERROR`, `SUMPRODUCT` — which need no prefix.
- **Six post-2007 functions work, but only with an `_xlfn.` prefix**, because openpyxl writes your formula into the XML verbatim and Excel stores post-2007 names prefixed (its UI hides the prefix): `_xlfn.TEXTJOIN`, `_xlfn.CONCAT`, `_xlfn.IFS`, `_xlfn.SWITCH`, `_xlfn.MAXIFS`, `_xlfn.MINIFS`. Written bare, each yields `#NAME?`.
- **Never use `XLOOKUP`, `XMATCH`, `SORT`, `FILTER`, `UNIQUE`, or `SEQUENCE`.** Excel before 2021 cannot evaluate them, and they are spilling array functions: an openpyxl-written file has no spill metadata, so only the top-left cell of the range gets a value — with no error to flag the truncated result. Use `INDEX`/`MATCH` for lookups, and sort, filter, and de-duplicate in Python before writing the cells.

## openpyxl gotchas

- **Reading a model takes two loads.** `data_only=True` yields cached values with the formulas gone; the default yields formula strings with no values. One pass cannot give you both.
- **`data_only=True` is destructive if you save.** That workbook has no formulas left, so saving replaces every one with a literal — permanently.
- **`data_only=True` on a file openpyxl just wrote returns `None` everywhere** — recalculate with GridCraft first. (A formula whose result is `""` also reads back as `None`.)
- **Merged cells: write the top-left anchor only.** Every other cell in the range is a `MergedCell` whose `.value` is read-only.
- **`.xlsm` loses its macros unless you pass `keep_vba=True`** to `load_workbook`.
- **A sheet name containing a space must be quoted** in a cross-sheet reference: `='Assumptions Inputs'!$B$5`. Unquoted, it evaluates to `#VALUE!`.

## Financial models

Unless the user says otherwise, or the existing file already does something else.

**Color:** blue text (`0,0,255`) for hardcoded inputs and scenario levers · black for formulas · green (`0,128,0`) for links to another sheet · red (`255,0,0`) for links to another file · yellow fill (`255,255,0`) for key assumptions and cells the user should fill in.

**Numbers:** currency `$#,##0`, with the unit named in the header (`Revenue ($mm)`) — Korean: 원 `#,##0`, 백만원 `#,##0,,` with "(단위: 백만원)" once above the table · zeros render as `-`, including in percentages (`$#,##0;($#,##0);-`) · negatives in parentheses · percentages `0.0%`, **stored as fractions** (`0.15` renders `15.0%`; storing `15` renders `1500.0%`) · valuation multiples `0.0x` · years as text (`"2024"`, never `2,024`).

**Structure:** every assumption in its own labeled cell, referenced by the formulas that use it (`=B5*(1+$B$6)`, never `=B5*1.05`) · formulas consistent across every projection period, since a lone edited cell mid-row is the commonest silent error · guard denominators that can be zero.

_Modified by Wondermove for ClawPod: removed `scripts/recalc.py` and `scripts/office/soffice.py` and replaced LibreOffice recalculation with `gridcraft-cli` plus an error-cell check (LibreOffice is not installed on ClawPod); added the "On ClawPod: use GridCraft" and "Look at it" sections, `references/korean.md` and `scripts/example_kpi_ko.py`; renamed from `xlsx` to `excel` so the catalog shows a familiar name; the frontmatter description was shortened to the registry's 500-character limit and the `license` frontmatter key was removed (the registry allows only name and description; terms remain in LICENSE.txt). Original: anthropics/skills@2c5958e._
