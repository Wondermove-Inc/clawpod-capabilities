---
name: pdf
description: "Use when the user wants a PDF read, extracted from, merged, split, rotated, watermarked, filled in, encrypted, or created. For scanned pages that need OCR use clawpod-ocr."
---

# PDF

| Task | Go to |
|---|---|
| Make a report, proposal, brochure, one-pager, quote, invoice, certificate, guide | "Create a designed PDF" below |
| Remove personal data, change text, add page numbers or stamps, tables to Excel, smaller file, PDF to Word | [references/recipes.md](references/recipes.md) |
| Fill in a form | [forms.md](forms.md) |
| Read, merge, split, rotate, encrypt | "Everyday operations" below |
| pdf-lib, pdf.js, pypdfium2, qpdf details | [reference.md](reference.md) |
| Scanned pages (no text comes out) | clawpod-ocr skill |

poppler (`pdftotext`, `pdftoppm`, `pdffonts`, `pdfimages`), `qpdf`, `gs`, ImageMagick and `chromium` are on the ClawPod image. Python libraries, once per session: `python3 -c "import pypdf, pdfplumber" 2>/dev/null || pip install -q pypdf pdfplumber openpyxl`

## Create a designed PDF

Write HTML with the print kit in `templates/` and print it with Chromium. The kit brings five themes, page layout, footers and page numbers, contents, tables, charts drawn from JSON, embedded Korean fonts, tags and bookmarks. The samples are finished documents: start from the closest one and aim for its level.

| Sample | For | Look |
|---|---|---|
| `report.html` | 성과·연구·정책 보고서, 사업 결과 (A4, 9쪽) | [report.jpg](references/previews/report.jpg) |
| `brochure.html` | 제안서, 회사·서비스 소개서 (A4 가로, 8쪽) | [brochure.jpg](references/previews/brochure.jpg) |
| `onepager.html` | 한 장 요약, 경영실적, 팩트시트 | [onepager.jpg](references/previews/onepager.jpg) |
| `quote.html`, `certificate.html` | 견적서·청구서·거래명세서 / 수료증·상장·위촉장 | [quote-certificate.jpg](references/previews/quote-certificate.jpg) |
| `guide.html` | 안내문, 매뉴얼, 규정 해설, FAQ (A4, 6쪽) | [guide.jpg](references/previews/guide.jpg) |
| `components.html` | every chart and block with its code | [components.jpg](references/previews/components.jpg) |

**What to read:** this page and [references/kit.md](references/kit.md) are enough for a normal job; kit.md shows how to print a single sample page, so do not open whole samples, `kit.css` or `kit.js`. Add [references/design-guide.md](references/design-guide.md) when you have to build the story yourself.

1. **Look at the preview** of the closest sample.
2. **Plan.** Reader and decision → the one sentence to remember → page headings that tell the story on their own ("대기시간 29% 감소", not "현황") → one chart, table or number per heading. Use only the user's facts and what you can compute from them; mark estimates; leave out or flag what is missing.
3. **Write.** Copy the folder, keep `kit.css`, `kit.js` and `fonts/` next to your file. Take single pages from any sample and put them in the order your story needs. Choose the cover pattern by subject (kit.md, "Covers"), not from the sample.
4. **Print and look** at the pages, fix what looks off, deliver the PDF.

```bash
cp -r THIS_SKILL_FOLDER/templates mydoc && cd mydoc        # in your workspace; then write mydoc.html
chromium --headless --no-sandbox --disable-gpu --no-pdf-header-footer --generate-pdf-document-outline \
  --print-to-pdf=mydoc.pdf mydoc.html
rm -f p-*.png; pdfinfo mydoc.pdf | grep Pages; pdftoppm -png -r 70 mydoc.pdf p && montage p-*.png -geometry +8+8 -background gray -tile 4x look.png
```

```html
<!doctype html>
<html lang="ko" data-theme="institute">        <!-- institute | civic | studio | board | ledger -->
<head><meta charset="utf-8"><title>문서 제목(바닥글과 PDF 제목이 된다)</title><link rel="stylesheet" href="kit.css"></head><body>
<section class="full cover dark"> <script type="application/json" data-cover="bars">{"x":["2024","2025","2026"],"v":[820,1040,1230],"unit":"건"}</script>
  <h1>제목</h1> <p class="lead">부제</p> <div class="cover-meta push"><b>부서</b><span>2026. 11. 3.</span></div> </section>
<section class="sheet">                         <!-- one section = one page; each direct child = one block -->
  <header><p class="kicker">1. 이용</p><h2 id="s1">이용이 2년 만에<br>1.5배가 됐다</h2></header>
  <div class="row" style="--c:1fr 60mm">
    <figure><figcaption>연도별 이용 <small>단위: 건</small></figcaption>
      <script type="application/json" data-chart="column">{"h":70,"x":["2024","2025","2026"],"v":[820,1040,1230],"hl":[2]}</script>
      <p class="src">자료: 운영팀 집계(2026. 10.)</p></figure>
    <p>…</p>
  </div>
</section>
<script src="kit.js"></script></body></html>
```

If the PDF has more pages than sections, a page was too full: lower a chart's `"h"` or cut text. If a page ends early, it says too little: add the evidence behind the chart or merge it with its neighbour.

한국어 기본값(키트에 들어 있음, 키트 없이 HTML을 쓸 때도 같다): `lang="ko"`, `word-break: keep-all`, 본문 10~11pt에 줄 간격 1.6, 각주·출처 8.3pt 이상, 여백 18~20mm, 숫자는 오른쪽 정렬, 단위는 표 위나 머리글에 한 번.

**Fonts.** The kit's fonts embed as ordinary CID TrueType. The installed Noto CJK (CFF `.ttc`) goes in as Type 3: it looks fine and the text is selectable, but the file is larger and some printing houses reject it.

**Office file → PDF**
- Excel: `python3 <excel skill>/scripts/xlsx_to_pdf.py in.xlsx out.pdf` (correct Korean; report sheets only when the excel kit made the workbook, `--all` for every sheet). `gridcraft-cli convert` prints Korean as empty boxes and only the first sheet.
- Word: `python3 <word skill>/scripts/preview.py report.docx` writes `report.pdf`, which is the one to deliver.
- PowerPoint: 맑은 고딕 is not on this image and loses its bold, so convert a copy with an installed font: the preview file if the powerpoint skill's kit made the deck, otherwise `deckcraft-cli run --in deck.pptx --cmd 'font.replace={"from":"Malgun Gothic","to":"Noto Sans CJK KR"}' --save preview.pptx`; then `deckcraft-cli convert preview.pptx deck.pdf`.

reportlab has no Hangul in its built-in fonts and cannot load the installed `.ttc` files; use the HTML route.

## Everyday operations

```bash
pdftotext -layout in.pdf out.txt                                  # text; -f 1 -l 5 for pages 1-5
pdftoppm -png -r 100 in.pdf page                                  # pages as images
pdfimages -all in.pdf img                                         # pictures in the file
qpdf --empty --pages a.pdf b.pdf 2-4 c.pdf -- merged.pdf          # merge (bookmarks: see recipes)
qpdf in.pdf --pages . 1-5 -- part.pdf                             # pages 1-5
qpdf --split-pages in.pdf page_%d.pdf                             # one file per page
qpdf in.pdf out.pdf --rotate=+90:1,3                              # rotate pages 1 and 3
qpdf --encrypt USERPW OWNERPW 256 -- in.pdf locked.pdf            # password
qpdf --password=PW --decrypt locked.pdf open.pdf                  # remove a known password
```

```python
import pdfplumber
with pdfplumber.open("in.pdf") as pdf:
    for page in pdf.pages:
        print(page.extract_text()); print(page.extract_tables())
```

Forms: the fill scripts in [forms.md](forms.md) draw Korean values as page text in a Korean font, which flattens those fields (`--keep-fields` keeps them editable), and print a WARNING, still writing the file, when a value does not fit. Tell the user which fields were flattened.

_Modified by Wondermove for ClawPod: the `license` frontmatter key was removed (the registry allows only name and description; terms remain in LICENSE.txt). PDF creation is an HTML + Chromium print kit with themes, charts and finished Korean samples (`templates/`, `references/`); added tested recipes for redaction, text changes, stamps, tables, size and conversion limits; the form-fill scripts draw non-Latin values in a Korean font and verify them; replaced pdf2image with `pdftoppm`, sent OCR to clawpod-ocr, and fixed the reference/forms link case. Fonts in `templates/fonts` are under the SIL Open Font License (`templates/fonts/OFL.txt`). Original: anthropics/skills@2c5958e._
