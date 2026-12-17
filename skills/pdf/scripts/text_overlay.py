"""Draw text onto PDF pages as real page content in a Korean-capable font, then prove it is there.

pypdf's form appearances and FreeText annotations use base-14 fonts (Helvetica/Arial), which have no
Hangul: Korean values vanish or turn into boxes while the script still reports success. This module lays
the text out in HTML, prints it with headless Chromium (which embeds the system CJK font), merges that
page over the original, and checks the result: every box on the page, every value fits its box
(shrinking to 7pt at most), and every value reads back with pdftotext. Any failure exits 1.
"""
import html
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

FONT_STACK = 'Pretendard, "Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans KR", "Noto Sans CJK KR", sans-serif'
MIN_SIZE = 7.0
# Runs before load (so before printing): shrink a value until it fits its box, then record the outcome.
FIT_SCRIPT = f"""<script>
for (const el of document.querySelectorAll('.v')) {{
  let size = parseFloat(el.dataset.size);
  const over = () => el.scrollHeight > el.clientHeight + 1 || el.scrollWidth > el.clientWidth + 1;
  while (over() && size > {MIN_SIZE}) {{ size = Math.max({MIN_SIZE}, size - 0.5); el.style.fontSize = size + 'pt'; }}
  el.dataset.fit = over() ? 'overflow' : (size < parseFloat(el.dataset.size) ? 'shrunk:' + size : 'ok');
}}
</script>"""


def needs_cjk_font(text):
    """True when the text has characters the base-14 PDF fonts (WinAnsi) cannot draw."""
    try:
        str(text).encode("cp1252")
        return False
    except UnicodeEncodeError:
        return True


def _chromium():
    for name in ("chromium", "chromium-browser", "google-chrome", "chrome"):
        path = shutil.which(name)
        if path:
            return path
    raise SystemExit("ERROR: Chromium is needed to draw non-Latin text; none found on PATH")


def off_page(page, rect):
    box = page.mediabox
    left, bottom, right, top = rect
    return left < float(box.left) - 0.5 or bottom < float(box.bottom) - 0.5 or right > float(box.right) + 0.5 or top > float(box.top) + 0.5


def stamp(writer, items):
    """items: [(page_index, (left, bottom, right, top) in PDF points, text, font_size, hex_color, multiline)]."""
    from pypdf import PdfReader

    outside = [(i[0] + 1, i[2]) for i in items if off_page(writer.pages[i[0]], i[1])]
    if outside:
        raise SystemExit(f"ERROR: entry box outside the page (page, text): {outside}; fix the coordinates")
    by_page = {}
    for item in items:
        by_page.setdefault(item[0], []).append(item[1:])
    chromium = _chromium()
    problems, shrunk = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for page_index, entries in by_page.items():
            page = writer.pages[page_index]
            box = page.mediabox
            width, height = float(box.width), float(box.height)
            divs = []
            for n, ((left, bottom, right, top), text, size, color, multiline) in enumerate(entries):
                align = "padding-top:1.5pt" if multiline else "display:flex;align-items:center"
                divs.append(
                    f'<div class="v" id="v{n}" data-size="{size}" style="position:absolute;box-sizing:border-box;'
                    f'left:{left - float(box.left):.2f}pt;top:{float(box.top) - top:.2f}pt;width:{right - left:.2f}pt;'
                    f'height:{top - bottom:.2f}pt;padding-left:2pt;padding-right:2pt;{align};font-size:{size}pt;color:#{color};'
                    f'overflow:hidden;line-height:1.25;word-break:keep-all;overflow-wrap:anywhere">{html.escape(str(text))}</div>'
                )
            doc = (
                '<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>'
                f'@page{{size:{width}pt {height}pt;margin:0}}html,body{{margin:0;overflow:hidden}}'
                f'body{{position:relative;width:{width}pt;height:{height}pt;font-family:{FONT_STACK}}}'
                f'</style></head><body>{"".join(divs)}{FIT_SCRIPT}</body></html>'
            )
            src, out = Path(tmp, f"p{page_index}.html"), Path(tmp, f"p{page_index}.pdf")
            src.write_text(doc, encoding="utf-8")
            base = [chromium, "--headless", "--no-sandbox", "--disable-gpu"]
            dom = subprocess.run([*base, "--dump-dom", src.as_uri()], check=True, capture_output=True, text=True).stdout
            fits = dict(re.findall(r'id="v(\d+)"[^>]*?data-fit="([^"]+)"', dom))
            if len(fits) != len(entries):
                raise SystemExit("ERROR: could not measure the drawn values in Chromium; nothing was written")
            for n, entry in enumerate(entries):
                if fits[str(n)] == "overflow":
                    problems.append((page_index + 1, entry[1]))
                elif fits[str(n)].startswith("shrunk:"):
                    shrunk.append((entry[1], fits[str(n)][7:] + "pt"))
            subprocess.run([*base, "--no-pdf-header-footer", f"--print-to-pdf={out}", src.as_uri()], check=True, capture_output=True)
            page.merge_page(PdfReader(out).pages[0])
    if problems:
        raise SystemExit(f"ERROR: does not fit its box even at {MIN_SIZE}pt (page, text): {problems}; shorten it or use a bigger box")
    if shrunk:
        print(f"Shrank to fit: {shrunk}")


def check_visible(pdf_path, texts):
    """Exit 1 unless every text can be read back from the written PDF (invisible text is a failure)."""
    if not shutil.which("pdftotext"):
        raise SystemExit("ERROR: pdftotext (poppler-utils) is needed to verify the written text; install it and rerun")
    found = re.sub(r"\s", "", subprocess.run(["pdftotext", str(pdf_path), "-"], check=True, capture_output=True, text=True).stdout)
    missing = [t for t in texts if re.sub(r"\s", "", str(t)) not in found]
    if missing:
        raise SystemExit(f"ERROR: written but not readable in {pdf_path}: {missing}")
    print(f"Verified {len(texts)} drawn values are readable in {pdf_path}")
