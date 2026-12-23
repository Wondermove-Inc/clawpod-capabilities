"""Render an HWP/HWPX file to PNG pages, a PDF and text, without a GUI (rhwp-python + python-hwpx).

Usage: python3 render.py in.hwpx outdir/
Writes outdir/<name>-N.png (rhwp's own raster: the most faithful look, it substitutes missing fonts),
<name>.pdf and <name>.txt (`pdftotext -layout` of that PDF, tables included). rhwp's PDF leaves out text whose font this machine lacks (e.g. 맑은 고딕):
for HWPX the PDF is made from a copy with those fonts swapped for Noto CJK KR; an HWP is also
converted to <name>.hwpx. The input file is never modified. Prints a WARNING (never fails) if the PDF has no Korean text.
"""
import os
import re
import subprocess
import sys

try:
    import rhwp
except ImportError as error:
    # The rhwp wheel needs a newer FreeType symbol than gets loaded by default: preload the system one.
    if "FT_" not in str(error) or os.environ.get("RHWP_PRELOADED"):  # sentinel: re-exec at most once
        raise
    lib = subprocess.run("ldconfig -p | awk '/libfreetype.so.6 /{print $NF; exit}'", shell=True,
                         capture_output=True, text=True).stdout.strip()
    os.execve(sys.executable, [sys.executable, *sys.argv], {**os.environ, "LD_PRELOAD": lib, "RHWP_PRELOADED": "1"})

from hwpx import HwpxDocument

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
name = os.path.join(out, os.path.splitext(os.path.basename(src))[0])
doc = rhwp.parse(src)
for page in range(doc.page_count):
    with open(f"{name}-{page + 1}.png", "wb") as f:
        f.write(doc.render_png(page, scale=1.5))
text = doc.extract_text()  # only to know whether the document has Korean; it misses table text

hwpx = src
if src.lower().endswith(".hwp"):
    hwpx = name + ".hwpx"
    doc.export_hwpx(hwpx)  # HWP -> HWPX conversion; edit this copy with python-hwpx
d = HwpxDocument.open(hwpx)
faces = {f.face for lang in ("HANGUL", "LATIN") for f in d.styles.fonts(lang).values()}
missing = sorted(f for f in faces if not subprocess.run(["fc-list", f":family={f}"], capture_output=True, text=True).stdout.strip())
if hwpx == src and missing:
    for face in missing:  # serif (명조·바탕) faces keep a serif look
        d.styles.replace_font(face, "Noto Serif CJK KR" if any(k in face for k in ("명조", "바탕", "Batang", "Myeongjo")) else "Noto Sans CJK KR")
    d.save(name + ".fonts.hwpx")
    rhwp.parse(name + ".fonts.hwpx").export_pdf(name + ".pdf")
    os.remove(name + ".fonts.hwpx")
    note = f"fonts {missing} swapped for Noto CJK KR in the PDF only"
else:
    doc.export_pdf(name + ".pdf")
    note = f"not installed here: {missing}; if the PDF lacks text the PNGs show, re-run on {hwpx}" if missing else "all fonts installed"
drawn = subprocess.run(["pdftotext", "-layout", name + ".pdf", "-"], check=True, capture_output=True, text=True).stdout
with open(name + ".txt", "w", encoding="utf-8") as f:
    f.write(drawn)  # text as drawn in the PDF, table cells included
print(f"{doc.page_count} page(s) -> {name}-N.png, {name}.pdf ({note}), {name}.txt")
if re.search("[가-힣]", text) and not re.search("[가-힣]", drawn):
    print(f"WARNING: {name}.pdf has no Korean text; run `pdffonts {name}.pdf` and install or swap the missing font.")
