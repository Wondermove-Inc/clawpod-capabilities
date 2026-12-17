---
name: pdf
description: "Use when the user wants a PDF read, extracted from, merged, split, rotated, watermarked, filled in, encrypted, or created. For scanned pages that need OCR use clawpod-ocr."
---

# PDF Processing Guide

## Overview

Python libraries and command-line tools for reading, editing, filling and creating PDFs. For pypdfium2, pdf-lib and advanced recipes see [reference.md](reference.md). To fill in a PDF form, read [forms.md](forms.md) and follow it.

**Setup (once per session).** poppler-utils (`pdftotext`, `pdftoppm`, `pdffonts`, `pdfimages`), `qpdf` and `chromium` are on the ClawPod image; the Python libraries are not:

```bash
python3 -c "import pypdf, pdfplumber" 2>/dev/null || pip install -q pypdf pdfplumber
python3 -c "import PIL" 2>/dev/null || pip install -q pillow          # only for forms.md bounding-box images
```

## Create a designed PDF (default: HTML → Chromium)

Reports, one-pagers, letters and handouts: write HTML, print it with Chromium. It shapes Korean correctly, embeds the font, and gives you CSS layout, tables and page numbers. Start from [templates/report.html](templates/report.html) (A4 Korean report: title block, KPI cards, sourced table, issues, decision box) — copy it, replace the content, keep the CSS.

```bash
cp templates/report.html work/report.html      # edit the copy
chromium --headless --no-sandbox --disable-gpu --no-pdf-header-footer \
  --print-to-pdf="$PWD/work/report.pdf" "file://$PWD/work/report.html"
pdffonts work/report.pdf                         # the CJK font you declared must be listed, embedded (emb = yes)
pdftoppm -png -r 80 work/report.pdf work/page   # then open every page image and look
```

Content: conclusion first; assertion headings ("대기시간 29% 감소", not "현황"); every number with its source and period (table caption or footnote); estimates marked as such; no filler; end with the decision or next step you need from the reader.

## 한국어 HTML·PDF 기본값
- `<html lang="ko">`와 `<meta charset="utf-8">`를 넣는다.
- 폰트 스택: `font-family: Pretendard, "Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans KR", "Noto Sans CJK KR", sans-serif;` 파일로 공유·인쇄하는 HTML은 woff2를 동봉하거나 `@font-face`에 data: URL로 넣는다. PDF는 Chromium이 폰트를 임베드한다.
- 한글·숫자·영문에 같은 서체군 하나를 쓴다. 숫자만 다른 폰트로 바꾸지 않는다(표 숫자는 `font-variant-numeric: tabular-nums`).
- 한글에 monospace 폰트를 쓰지 않는다. 코드 조각에만 쓴다.
- `word-break: keep-all; overflow-wrap: anywhere;`로 단어 중간 줄바꿈을 막는다.
- 본문 `line-height: 1.6`(1.5~1.7), 제목 1.25~1.35. 자간은 기본값 또는 -0.02em까지만.
- 본문 크기: 인쇄 10~11pt(캡션·출처 8.5pt 이상). A4, 여백 18~20mm.
- 표: 텍스트 왼쪽, 숫자 오른쪽 정렬. 단위는 표 위 "(단위: 건)"이나 머리글에 한 번만. 시각은 KST, 금액은 단위를 붙인다(1,234,000원, 12.3억원).
- 확인: 모든 쪽을 렌더해 직접 본다. 한글이 빈 네모(tofu)나 다른 서체로 보이면 `fc-list :lang=ko`로 설치된 한국어 폰트를 확인하고, 폰트를 임베드하거나 스택에 있는 폰트로 바꿔 다시 렌더한다. `pdffonts`로 한국어 폰트가 임베드됐는지 본다.

**Other sources → PDF.** Word: `wordcraft-cli convert in.docx out.pdf`; PowerPoint: `deckcraft-cli convert deck.pptx deck.pdf`; Excel: `gridcraft-cli convert book.xlsx book.pdf`. Render the result and look: if Korean comes out as boxes or the wrong face, use that app's skill (word, powerpoint, excel) for its preview workaround, or rebuild the content as HTML and print it as above.

**reportlab** draws with base-14 fonts that have no Hangul (Korean prints as black boxes or vanishes). Use it only with a TrueType font that has Hangul: `fc-list :lang=ko file | grep -i '\.ttf'` must print one (OpenType/CFF `.otf`/`.ttc` CJK fonts cannot be loaded by reportlab). If it prints nothing, use the HTML route; if it does:

```python
# python3 -c "import reportlab" 2>/dev/null || pip install -q reportlab
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
pdfmetrics.registerFont(TTFont("KR", "/path/to/NanumGothic.ttf"))   # then fontName="KR" in every style
```

Never use Unicode sub/superscript characters (₀₁₂, ⁰¹²) in reportlab; use `<sub>`/`<super>` tags in a `Paragraph`.

## Python Libraries

### pypdf - Basic Operations

```python
from pypdf import PdfReader, PdfWriter

reader = PdfReader("document.pdf")
print(f"Pages: {len(reader.pages)}", reader.metadata)   # .title .author .subject .creator
text = "".join(page.extract_text() for page in reader.pages)

# Merge
writer = PdfWriter()
for pdf_file in ["doc1.pdf", "doc2.pdf", "doc3.pdf"]:
    for page in PdfReader(pdf_file).pages:
        writer.add_page(page)
with open("merged.pdf", "wb") as output:
    writer.write(output)

# Split: one file per page
for i, page in enumerate(reader.pages):
    w = PdfWriter(); w.add_page(page)
    with open(f"page_{i+1}.pdf", "wb") as output:
        w.write(output)

# Rotate page 1 by 90° clockwise
writer = PdfWriter()
page = reader.pages[0]; page.rotate(90); writer.add_page(page)
with open("rotated.pdf", "wb") as output:
    writer.write(output)
```

### pdfplumber - Text and Table Extraction

```python
import pdfplumber
import pandas as pd

with pdfplumber.open("document.pdf") as pdf:
    all_tables = []
    for i, page in enumerate(pdf.pages):
        print(page.extract_text())                     # text with layout
        for table in page.extract_tables():
            if table:
                all_tables.append(pd.DataFrame(table[1:], columns=table[0]))

if all_tables:
    pd.concat(all_tables, ignore_index=True).to_excel("extracted_tables.xlsx", index=False)
```

## Command-Line Tools

### pdftotext (poppler-utils)
```bash
pdftotext input.pdf output.txt            # extract text
pdftotext -layout input.pdf output.txt    # preserve layout
pdftotext -f 1 -l 5 input.pdf output.txt  # pages 1-5
```

### qpdf
```bash
qpdf --empty --pages file1.pdf file2.pdf -- merged.pdf           # merge
qpdf input.pdf --pages . 1-5 -- pages1-5.pdf                     # split
qpdf input.pdf output.pdf --rotate=+90:1                         # rotate page 1
qpdf --password=mypassword --decrypt encrypted.pdf decrypted.pdf # remove password
```

## Common Tasks

### Render pages to images (to look at them)
```bash
pdftoppm -png -r 100 input.pdf page        # page-1.png … (zero-padded to the page count)
pdftoppm -png -r 150 -f 2 -l 2 input.pdf p # one page at higher resolution
```

### Scanned PDFs
Text that is only pixels needs OCR: use the clawpod-ocr skill. `pdftotext` returning nothing (or `pdffonts` listing no fonts) is the sign.

### Add Watermark
```python
from pypdf import PdfReader, PdfWriter

watermark = PdfReader("watermark.pdf").pages[0]   # make it with the HTML → Chromium route above
writer = PdfWriter()
for page in PdfReader("document.pdf").pages:
    page.merge_page(watermark)
    writer.add_page(page)
with open("watermarked.pdf", "wb") as output:
    writer.write(output)
```

### Extract Images
```bash
pdfimages -j input.pdf output_prefix   # output_prefix-000.jpg, -001.jpg, …
```

### Password Protection
```python
from pypdf import PdfReader, PdfWriter

writer = PdfWriter()
for page in PdfReader("input.pdf").pages:
    writer.add_page(page)
writer.encrypt("userpassword", "ownerpassword")
with open("encrypted.pdf", "wb") as output:
    writer.write(output)
```

### Fill a form
Follow [forms.md](forms.md). Form fonts have no Hangul, so when any value is Korean (any non-Latin) its fill scripts draw every filled text value as page text in a Korean font, flattening those fields (`--keep-fields` keeps them editable), and exit 1 when a value is off the page, does not fit, or cannot be read back. Tell the user which fields were flattened. Render the filled PDF and look before delivering.

## Quick Reference

| Task | Best Tool | Command/Code |
|------|-----------|--------------|
| Create a designed PDF | HTML + Chromium | `templates/report.html`, `chromium --headless --print-to-pdf` |
| Office file → PDF | ArtCraft CLIs | `wordcraft-cli` / `deckcraft-cli` / `gridcraft-cli convert` |
| Merge PDFs | pypdf / qpdf | `writer.add_page(page)` / `qpdf --empty --pages ...` |
| Split PDFs | pypdf | One page per file |
| Extract text | pdfplumber / pdftotext | `page.extract_text()` |
| Extract tables | pdfplumber | `page.extract_tables()` |
| Look at pages | pdftoppm | `pdftoppm -png -r 100 in.pdf page` |
| Check fonts | pdffonts | declared font listed and embedded |
| OCR scanned PDFs | clawpod-ocr skill | |
| Fill PDF forms | scripts in forms.md | See [forms.md](forms.md) |

_Modified by Wondermove for ClawPod: the `license` frontmatter key was removed (the registry allows only name and description; terms remain in LICENSE.txt). Rewrote PDF creation around HTML + Chromium with `templates/report.html` and a Korean block, made the form-fill scripts draw non-Latin values in a Korean font and verify them, replaced pdf2image with `pdftoppm`, sent OCR to clawpod-ocr, and fixed the reference/forms link case. Original: anthropics/skills@2c5958e._
