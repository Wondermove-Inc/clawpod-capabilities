# Working with an existing PDF

Setup once per session: `python3 -c "import pypdf, pdfplumber" 2>/dev/null || pip install -q pypdf pdfplumber openpyxl` (pdfplumber brings pypdfium2 and Pillow). Always write a new file; keep the user's original.

## Remove personal data for real

A black box drawn over text hides it from the eye only: the text can still be copied and searched. This turns each affected page into an image with the area painted out, so the text is no longer in the file. Other pages stay as they are.

```python
import logging, re, pdfplumber, pypdfium2 as pdfium
from io import BytesIO
from PIL import ImageDraw
from pypdf import PdfReader, PdfWriter
logging.getLogger("pdfminer").setLevel(logging.ERROR)

SRC, OUT, DPI = "in.pdf", "redacted.pdf", 200
FIND = [r"\d{6}\s*-\s*[1-4]\d{6}",              # 주민등록번호
        r"01[016789]\s*-?\s*\d{3,4}\s*-?\s*\d{4}",   # 휴대전화
        r"[\w.+-]+@[\w-]+\.[\w.]+", r"김\s*민\s*지"]    # e-mail, names (allow spaces between letters)
EXTRA = {}                                       # {page index: [(x0, top, x1, bottom) in pt]} for signatures, photos, seals

writer, doc, k = PdfWriter(), pdfium.PdfDocument(SRC), DPI / 72
with pdfplumber.open(SRC) as pdf:
    for i, page in enumerate(pdf.pages):
        boxes = [(m["x0"], m["top"], m["x1"], m["bottom"]) for p in FIND for m in page.search(p, x_tolerance=2)] + EXTRA.get(i, [])
        if not boxes:
            writer.append(PdfReader(SRC), pages=(i, i + 1), import_outline=False); continue
        img = doc[i].render(scale=k).to_pil().convert("RGB")
        for x0, t, x1, b in boxes:
            pad = (b - t) * .3                    # letters such as g, j, p, y reach below the box pdfplumber reports
            ImageDraw.Draw(img).rectangle([x0*k - 3, (t - pad)*k, x1*k + 3, (b + pad)*k], fill="black")
        buf = BytesIO(); img.save(buf, "PDF", resolution=DPI, quality=88); writer.append(buf)
        print(f"page {i+1}: {len(boxes)} removed")
writer.metadata = None                            # author, title and dates often carry names too
writer.write(OUT)

left = [p for p in FIND if re.search(p, "\n".join(pg.extract_text() or "" for pg in PdfReader(OUT).pages))]
print("still readable:", left or "none")
```

- Look at the result once: a value split over two lines, or inside a scan or a picture, is not found by the search. Add its box to `EXTRA`. For a scan, get the boxes from clawpod-ocr or read them off the page image.
- Page notes, form values and attachments can hold the same data. `writer.remove_annotations(None)` before `write` drops notes and links on the untouched pages.
- Redacted pages can no longer be searched. If the user needs that, run clawpod-ocr on the redacted file. If the original Word or HWP file exists, deleting the text there and exporting again gives the best file.

## Change text in an existing PDF

A PDF stores drawn letters, not paragraphs: nothing reflows, and the embedded Korean font holds only the letters already used.

| Request | What works |
|---|---|
| The source file exists (Word, HWP, PowerPoint, HTML) | Edit the source and export again. Ask for it first. |
| One date, name or amount; same length or shorter | Cover the old text with a white box and write the new text on it (below). The page stays sharp and searchable. |
| A sentence that changes length, a table row, several places on a page | Rebuild the page or the document with the kit and tell the user it is a rebuild. |
| Signed or sealed document (contract, certificate) | Do the edit if asked, and say that a digital signature becomes invalid. |

Find the position, then draw on an overlay page made in Chromium:

```python
import logging, pathlib, re, subprocess, pdfplumber
from pypdf import PdfReader, PdfWriter
logging.getLogger("pdfminer").setLevel(logging.ERROR)

def overlay(src, out, html_by_page):              # {page index: html placed with position:absolute in pt}
    reader = PdfReader(src); writer = PdfWriter(clone_from=reader)
    for i, html in html_by_page.items():
        page = writer.pages[i]; page.transfer_rotation_to_content()
        w, h = float(page.mediabox.width), float(page.mediabox.height)
        pathlib.Path("ov.html").write_text(f'''<html lang="ko"><meta charset="utf-8"><style>@page{{size:{w}pt {h}pt;margin:0}}
          body{{margin:0;font-family:"Noto Sans CJK KR",sans-serif}} body>*{{position:absolute;white-space:nowrap;line-height:1}}</style>{html}''')
        subprocess.run(["chromium", "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer", "--print-to-pdf=ov.pdf", "ov.html"], check=True, capture_output=True)
        page.merge_page(PdfReader("ov.pdf").pages[0])
    writer.write(out)

def replace_text(src, out, old, new, cover="white"):   # cover: the cell colour if there is one
    html, count = {}, 0
    with pdfplumber.open(src) as pdf:
        for i, page in enumerate(pdf.pages):
            for m in page.search(re.escape(old), x_tolerance=2):
                c = m["chars"][0]; size, base, ink = c["size"], float(page.height) - c["matrix"][5], c["non_stroking_color"]    # base: the line the letters stand on
                ink = [round(255 * v) for v in (ink if len(ink or ()) == 3 else list(ink) * 3 if len(ink or ()) == 1 else (0, 0, 0))]
                html[i] = html.get(i, "") + f'''<svg style="left:0;top:0" width="{page.width}pt" height="{page.height}pt" viewBox="0 0 {page.width} {page.height}">
                  <rect x="{m["x0"]-1}" y="{base-size*.95}" width="{m["x1"]-m["x0"]+2}" height="{size*1.25}" fill="{cover}"/>
                  <text x="{m["x0"]}" y="{base}" font-size="{size}" font-weight="{700 if "Bold" in c["fontname"] else 400}" fill="rgb{tuple(ink)}">{new}</text></svg>'''; count += 1
    overlay(src, out, html); print(count, "replaced")

replace_text("in.pdf", "edited.pdf", "2026. 11. 30.", "2026. 12. 31.")
```

Compare old and new at 150 dpi; `old` must be typed exactly as `page.extract_text()` prints it. For right-aligned amounts use `x="{m["x1"]}" text-anchor="end"`. **The old text is still in the file under the box** and comes out when copied or searched: tell the user, and when that matters (personal data, a confidential price) use the redaction above, or rebuild from the source.

## Page numbers, stamps, watermarks

Same `overlay` function, one entry per page:

```python
n = len(PdfReader("in.pdf").pages)
overlay("in.pdf", "numbered.pdf", {i: f'<div style="left:0;right:0;bottom:24pt;text-align:center;font-size:9pt;color:#555">{i+1} / {n}</div>' for i in range(n)})
overlay("in.pdf", "stamped.pdf", {0: '<div style="right:42pt;top:42pt;border:1.5pt solid #b3261e;color:#b3261e;padding:5pt 10pt;font-size:12pt;font-weight:700">사본</div>'})
overlay("in.pdf", "draft.pdf", {i: '<div style="left:50%;top:50%;transform:translate(-50%,-50%) rotate(-35deg);font-size:110pt;font-weight:700;color:rgba(120,120,120,.16)">검토용</div>' for i in range(n)})
```

A transparent PNG of a seal works too: `<img src="seal.png" style="left:430pt;top:690pt;width:54pt">`.

## Tables from a Korean PDF to Excel

```python
import logging, re, pdfplumber
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter
logging.getLogger("pdfminer").setLevel(logging.ERROR)

GRID = {}                                                               # full grid lines (most 한글/Word tables)
TEXT = {"vertical_strategy": "text", "horizontal_strategy": "text"}     # only horizontal rules, or no lines at all

def value(s):
    s = re.sub(r"\s*\n\s*", " ", s or "").strip()
    t = s.replace(",", "").replace(" ", "")
    neg = bool(re.match(r"^[△▲−-]", t)) or bool(re.fullmatch(r"\([\d.]+%?\)", t))
    t = t.strip("△▲−-()")
    if re.fullmatch(r"0\d+", t) or not re.fullmatch(r"\d+(\.\d+)?%?", t): return s      # codes such as 0123 stay text
    v = float(t.rstrip("%")) / (100 if t.endswith("%") else 1)
    v = int(v) if v == int(v) and not t.endswith("%") else v
    return -v if neg else v

def clean(t):                                                           # drop empty rows and columns; a frame round a chart is not a table
    t = [[(c or "").strip() for c in r] for r in t]; t = [r for r in t if any(r)]
    keep = [k for k in range(len(t[0])) if any(r[k] for r in t)] if t else []
    return [[r[k] for k in keep] for r in t] if len(t) > 1 and len(keep) > 1 else None

def tables(page, area=None):                                            # area = (x0, top, x1, bottom) when the page holds more than the table
    if area: return [clean(page.crop(area).extract_table(TEXT) or [])]
    grid = [c for c in map(clean, page.extract_tables(GRID)) if c]
    return grid or [c for c in map(clean, page.extract_tables(TEXT)) if c]

found = []                                                              # [header, rows]; the same header again = the table goes on
with pdfplumber.open("in.pdf") as pdf:
    for page in pdf.pages:                                              # or pdf.pages[2:5]
        for t in tables(page):
            if found and t[0] == found[-1][0]: found[-1][1] += t[1:]
            else: found.append([t[0], t[1:]])

wb = Workbook(); wb.remove(wb.active)
for n, (head, rows) in enumerate(found, 1):
    print(n, head, "…", rows[-1])
    ws = wb.create_sheet(f"표{n}"); ws.append(head)
    for r in rows: ws.append([value(c) for c in r])
    for c in ws[1]: c.font = Font(bold=True); c.alignment = Alignment(wrap_text=True, vertical="center")
    for col in range(1, ws.max_column + 1):
        ws.column_dimensions[get_column_letter(col)].width = min(40, 4 + max(len(str(ws.cell(r, col).value or "")) * 1.6 for r in range(1, ws.max_row + 1)))
        for r in range(2, ws.max_row + 1):
            c = ws.cell(r, col)
            if isinstance(c.value, (int, float)): c.number_format = "0.0%" if "%" in rows[r-2][col-1] else "#,##0.###" if isinstance(c.value, float) else "#,##0"
    ws.freeze_panes = "A2"
wb.save("tables.xlsx")
```

- An empty cell usually means a merged cell: copy the value from the left (header) or from above (first column). Two header rows: join them, e.g. "2026년 매출".
- Add up a column and compare it with the total printed in the PDF; report rows that do not match.
- Every table gets its own sheet. If a table goes on over the page without repeating its header, join the two sheets by hand.
- A table without vertical lines on a page with other text: pass its `area`, from just above the header to just below the last row (`page.extract_words()` gives the positions; find the header word and the line after the table). Without it, sentences and chart labels are read as rows.
- Compare the printed header and last row of each table with the page: extraction can lose or split an edge row.
- Nothing extracted at all: it is a scan. Use clawpod-ocr.

## Make a file smaller

```bash
qpdf in.pdf --object-streams=generate --recompress-flate --compression-level=9 small.pdf     # lossless, keeps tags and links
gs -q -dNOPAUSE -dBATCH -sDEVICE=pdfwrite -dPDFSETTINGS=/ebook -sOutputFile=small.pdf in.pdf   # pictures to 150 dpi
pdfimages -list in.pdf | head     # what is big: x-ppi above 200 means the gs line will help
```

Scans and photo-heavy files usually shrink a lot with gs; `/screen` (72 dpi) is for screens only, `/printer` keeps 300 dpi. Text-only files gain little and can grow, so keep whichever file is smaller. gs drops accessibility tags and form fields: use qpdf for forms.

## PDF to Word or Excel

No tool on this image turns a PDF back into a clean, editable Word file. Say so, and offer what the user really needs:
- **Edit the content:** read it with `pdftotext -layout` and pdfplumber, then build a new file with the word skill (real headings, tables and styles). It will not be a pixel copy.
- **Use the numbers:** the table recipe above.
- **A scan:** clawpod-ocr first, then the same.

## Merge and keep bookmarks

```python
from pypdf import PdfWriter
w = PdfWriter()
for f, title in [("a.pdf", "1. 제안서"), ("b.pdf", "2. 견적서")]: w.append(f, outline_item=title)   # keeps each file's own bookmarks underneath
w.write("merged.pdf")
```
