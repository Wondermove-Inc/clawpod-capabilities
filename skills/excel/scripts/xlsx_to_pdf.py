#!/usr/bin/env python3
"""xlsx → PDF with each sheet's own print setup and correct embedded Korean.

    python3 scripts/xlsx_to_pdf.py book.xlsx book.pdf [--all | --sheet 요약 --sheet 매장별] [--png] [--serif]

Prints the visible sheets. In workbooks made with xlkit the data and calculation sheets are left out (--all prints them too).
GridCraft lays the pages out (print area, fit to width, titles, footers, conditional formats, charts, sparklines) but writes
Hangul in a Chinese font that is not embedded, so it prints as boxes. This redraws all text with an embedded Noto Sans CJK KR
subset (selectable, searchable) and keeps alignment and bold. --png also writes book-1.png … for a look.
"""
import argparse, glob, os, re, subprocess, sys, tempfile, warnings, zipfile
from collections import Counter
from io import BytesIO
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter as L, quote_sheetname
from xlkit import _plain, _sheet_parts, kw

try:
    from fontTools import subset
    from fontTools.ttLib import TTFont
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject, NumberObject, StreamObject, TextStringObject
    READY = True
except ImportError:
    READY = False
    if not os.environ.get("XLPDF_RETRY"):  # install once, then start over; without a network the HTML route below takes over
        got = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--retries", "1", "--timeout", "10", "fonttools", "pypdf"], capture_output=True)
        if got.returncode == 0:
            os.execve(sys.executable, [sys.executable, *sys.argv], {**os.environ, "XLPDF_RETRY": "1"})

DIR = "/usr/share/fonts/opentype/noto/"
W_LATIN = {}  # Helvetica widths GridCraft measured with, filled from the standard AFM numbers below
for w, chars in ((278, " !,./:;I[]\\ft·"), (333, "()-`r"), (222, "'ijl|‘’"), (350, "•"), (400, "°"), (355, '"'), (556, "#$0123456789?L_abdeghnopqu–"), (889, "%"), (667, "&ABEKPSVXY"),
                 (389, "*"), (584, "+<=>~×÷±"), (722, "CDHNRUw"), (611, "FTZ"), (778, "GOQ"), (833, "Mm"), (944, "W"), (500, "Jckvxyz"), (1015, "@"), (260, "¦"), (334, "{}"), (469, "^")):
    W_LATIN.update(dict.fromkeys(chars, w))


def prepare(src, dst, only, everything):
    """Printing copy. Picks the sheets (the rest are hidden), and repairs what GridCraft would print badly: Letter paper when the
    file names none, a large merged title in a row without a height, text running past the last used column. PDF text carries no
    weight for Hangul, so the copy's font colours do: lowest blue bit 1 = bold, 0 = regular. Returns (printed, left out, hidden)."""
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        book, names = _plain(zi.read("xl/workbook.xml")), _sheet_parts(zi)
        order, tags = list(names.values()), re.findall(r"<sheet [^>]*>", book)
        helper = {order[int(re.search(r'localSheetId="(\d+)"', m)[1])] for m in re.findall(r'<definedName [^>]*name="_xlkit_helper"[^>]*>', book)}
        seen = [n for n, t in zip(order, tags) if not re.search(r'state="(?:hidden|veryHidden)"', t)]
        if only and set(only) - set(order):
            sys.exit(f"no such sheet: {', '.join(set(only) - set(order))}; sheets are {', '.join(order)}")
        show = [n for n in order if n in only] if only else seen if everything else [n for n in seen if n not in helper] or seen
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            wb = load_workbook(src, data_only=True)
        areas = []
        for i, (n, t) in enumerate(zip(order, tags)):
            clean = re.sub(r'\sstate="\w+"', "", t)
            book = book.replace(t, clean if n in show else clean.replace("<sheet ", '<sheet state="hidden" ', 1), 1)
        book = re.sub(r'\sactiveTab="\d+"|\sfirstSheet="\d+"', "", book)
        if re.search(r"<workbookView\b", book):
            book = book.replace("<workbookView", f'<workbookView activeTab="{order.index(show[0])}"', 1)

        def page(x, n):
            ws = wb[n]
            if not hasattr(ws, "merged_cells"):
                return x
            setup = re.search(r"<pageSetup\b[^>]*>", x)
            if setup and "paperSize=" not in setup[0]:
                x = x.replace(setup[0], setup[0].replace("<pageSetup", '<pageSetup paperSize="9"', 1))
            elif not setup:
                at = re.search(r"<pageMargins\b[^>]*/>", x)
                at = at.end() if at else re.search(r"<(?:headerFooter|rowBreaks|colBreaks|customProperties|cellWatches|ignoredErrors|smartTags|drawing|legacyDrawing|legacyDrawingHF|picture|oleObjects|controls|webPublishItems|tableParts|extLst)\b|</worksheet>", x).start()
                x = x[:at] + '<pageSetup paperSize="9"/>' + x[at:]
            for m in ws.merged_cells.ranges:  # rows grow by themselves, except under a merged title
                c = ws.cell(m.min_row, m.min_col)
                if c.value is not None and m.min_row == m.max_row and (c.font.sz or 11) > 12:
                    x = re.sub(rf'<row\b(?=[^>]*\br="{m.min_row}")(?![^>]*\bht=)', f'<row ht="{c.font.sz * 1.6:.1f}" customHeight="1"', x, count=1)
            if not ws.print_area and ws.max_column < 200:
                width = lambda c: ws.column_dimensions[L(c)].width if L(c) in ws.column_dimensions else ws.sheet_format.defaultColWidth or 8.43
                end = ws.max_column
                for row in ws.iter_rows():
                    last = next((c for c in reversed(row) if c.value is not None), None)
                    if last is not None and isinstance(last.value, str) and not last.alignment.wrap_text and last.alignment.horizontal in (None, "general", "left") and not any(last.coordinate in m for m in ws.merged_cells.ranges):
                        need, c = kw(last.value) * 1.08 * (last.font.sz or 11) / 11 + 1, last.column
                        while need > width(c) and c < 60:
                            need, c = need - width(c), c + 1
                        end = max(end, c)
                if end > ws.max_column:
                    areas.append(f'<definedName name="_xlnm.Print_Area" localSheetId="{order.index(n)}">{escape(quote_sheetname(n))}!$A$1:${L(end)}${ws.max_row}</definedName>')
                    if "fitToPage" not in x and not re.search(r"<pageSetup[^>]*\bscale=", x) and sum(width(c) for c in range(1, end + 1)) * 5.6 > (760 if 'orientation="landscape"' in x else 510):
                        x = re.sub(r"<sheetPr\b[^>]*/>|<sheetPr\b.*?</sheetPr>", "", x, flags=re.S)
                        x = re.sub(r"(<worksheet\b[^>]*>)", r'\1<sheetPr><pageSetUpPr fitToPage="1"/></sheetPr>', x, count=1).replace("<pageSetup", '<pageSetup fitToHeight="0"', 1)
            return x
        sheets = {part: page(_plain(zi.read(part)), n) for part, n in names.items() if n in show}
        if areas:
            joined = "".join(areas)
            book = book.replace("</definedNames>", joined + "</definedNames>") if "</definedNames>" in book else re.sub(r"(</externalReferences>|</sheets>(?!.*</externalReferences>))", lambda m: m[0] + f"<definedNames>{joined}</definedNames>", book, count=1, flags=re.S)
        theme = "".join(zi.read(n).decode() for n in zi.namelist() if n.startswith("xl/theme/theme"))
        pal = [(m[1] or m[2]) for m in re.finditer(r'<a:(?:dk1|lt1|dk2|lt2|accent\d|hlink|folHlink)>\s*<a:(?:sysClr[^>]*lastClr="(\w{6})"|srgbClr val="(\w{6})")', theme)]
        pal[:4] = [pal[i] for i in (1, 0, 3, 2)] if len(pal) > 3 else ["FFFFFF", "000000", "FFFFFF", "000000"]

        def font(m):
            f = m[0]
            bold = re.search(r'<b\s*(val="(1|true)")?\s*/>', f)
            c = re.search(r"<color ([^/]*)/>", f)
            rgb = re.search(r'rgb="\w\w(\w{6})"', c[1]) if c else None
            th = re.search(r'theme="(\d+)"', c[1]) if c else None
            if c and not rgb and "tint" in c[1] or (not c and not bold):
                return f
            v = int(rgb[1] if rgb else pal[int(th[1])] if th and int(th[1]) < len(pal) else "000000", 16)
            v = v | 1 if bold else v & ~1
            new = f'<color rgb="FF{v:06X}"/>'
            return f.replace(c[0], new) if c else re.sub(r"(<name |</font>)", new + r"\1", f, count=1)
        for it in zi.infolist():
            data = zi.read(it.filename)
            if it.filename == "xl/styles.xml":
                data = re.sub(r"<font>.*?</font>", font, _plain(data), flags=re.S).encode("utf-8")
            elif it.filename == "xl/workbook.xml":
                data = book.encode("utf-8")
            elif it.filename in sheets:
                data = sheets[it.filename].encode("utf-8")
            zo.writestr(it, data)
    return show, [n for n in seen if n not in show], [n for n in order if n not in seen and n not in show]


class Face:
    def __init__(self, path):
        self.path, self.name, self.used = path, "/K" + os.path.basename(path).split("-")[1][:1], set()
        self.font = TTFont(path, fontNumber=next(i for i in range(9) if "KR" in TTFont(path, fontNumber=i, lazy=True)["name"].getDebugName(1)), lazy=True)
        self.cmap, self.hmtx = self.font.getBestCmap(), self.font["hmtx"]

    def width(self, ch):
        g = self.cmap.get(ord(ch))
        return self.hmtx[g][0] if g else 1000

    def pdf(self, w):
        o = subset.Options(layout_features=[], notdef_outline=True, name_IDs=[], hinting=False, desubroutinize=True)
        s = subset.Subsetter(o)
        s.populate(unicodes=self.used)
        f = TTFont(self.path, fontNumber=self.font.reader.fontNumber if hasattr(self.font.reader, "fontNumber") else 1)
        s.subset(f)
        cmap = f.getBestCmap()
        cid = {u: int(re.sub(r"\D", "", g)) for u, g in cmap.items()}
        wid = {cid[u]: f["hmtx"][g][0] for u, g in cmap.items()}
        buf = BytesIO()
        f.save(buf)
        cff = TTFont(BytesIO(buf.getvalue())).getTableData("CFF ")
        st = lambda data, **k: w._add_object(_stream(data, **k))
        ps = "/" + os.path.basename(self.path).split(".")[0] + "-KR"
        info = DictionaryObject({NameObject("/Registry"): TextStringObject("Adobe"), NameObject("/Ordering"): TextStringObject("Identity"), NameObject("/Supplement"): NumberObject(0)})
        desc = w._add_object(DictionaryObject({NameObject("/Type"): NameObject("/FontDescriptor"), NameObject("/FontName"): NameObject(ps), NameObject("/Flags"): NumberObject(4),
            NameObject("/FontBBox"): ArrayObject(NumberObject(x) for x in (-1000, -1050, 2930, 1810)), NameObject("/ItalicAngle"): NumberObject(0), NameObject("/Ascent"): NumberObject(1160),
            NameObject("/Descent"): NumberObject(-288), NameObject("/CapHeight"): NumberObject(733), NameObject("/StemV"): NumberObject(90),
            NameObject("/FontFile3"): st(cff, Subtype="/CIDFontType0C")}))
        warr = ArrayObject()
        for c in sorted(wid):
            warr += [NumberObject(c), ArrayObject([NumberObject(wid[c])])]
        desc_font = w._add_object(DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/CIDFontType0"), NameObject("/BaseFont"): NameObject(ps),
            NameObject("/CIDSystemInfo"): info, NameObject("/FontDescriptor"): desc, NameObject("/DW"): NumberObject(1000), NameObject("/W"): warr}))
        return w._add_object(DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type0"), NameObject("/BaseFont"): NameObject(ps),
            NameObject("/Encoding"): st(_cmap("KR-UCS2", cid, "cid"), Type="/CMap", CMapName="/KR-UCS2", CIDSystemInfo=info), NameObject("/DescendantFonts"): ArrayObject([desc_font]),
            NameObject("/ToUnicode"): st(_cmap("KR-UNI", {u: u for u in cid}, "bf"))}))


def _stream(data, **k):
    s = StreamObject()
    s._data = data
    for a, b in k.items():
        s[NameObject("/" + a)] = NameObject(b) if isinstance(b, str) else b
    return s.flate_encode()


def _cmap(name, table, kind):
    rows, out = [f"<{u:04X}> " + (f"{c}" if kind == "cid" else f"<{c:04X}>") for u, c in sorted(table.items()) if u < 0x10000], []
    for i in range(0, len(rows), 100):
        part = rows[i:i + 100]
        out.append(f"{len(part)} begin{kind}char\n" + "\n".join(part) + f"\nend{kind}char")
    return ("/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n/CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> def\n"
            f"/CMapName /{name} def\n/CMapType {1 if kind == 'cid' else 2} def\n1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange\n" + "\n".join(out) + "\nendcmap\nend\nend").encode()


OP = re.compile(rb"/(F\d+) ([\d.]+) Tf|\((?:\\.|[^\\()])*\) Tj|<([0-9A-Fa-f]*)> Tj|1 0 0 1 ([-\d.]+) ([-\d.]+) Tm", re.S)


def _lit(b):
    b = re.sub(rb"\\([0-7]{1,3}|.)", lambda m: bytes([int(m[1], 8)]) if m[1][:1].isdigit() else {b"n": b"\n", b"r": b"\r", b"t": b"\t"}.get(m[1], m[1]), b, flags=re.S)
    return b.decode("cp1252", "replace")


def rewrite(data, fonts, reg, bold):
    """fonts: resource name → base font. Each BT…ET becomes runs of the embedded face, re-aligned to its cell."""
    blocks, clip, blue, cell = [], None, 0, 0
    for m in re.finditer(rb"BT\n(.*?\n)ET\b|([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+) re W n|[\d.]+ [\d.]+ ([\d.]+) rg", data, re.S):
        if m[2]:
            clip, cell = [float(x) for x in m.group(2, 3, 4, 5)], m.end()
        elif m[6]:
            blue = round(float(m[6]) * 255)
        if not m[1]:
            continue
        in_cell = not re.search(rb"\b[fSBQ]\n", data[cell:m.start()])  # cell text follows its clip directly; charts draw shapes first
        lines, cur, size, x, y, strong = [], "", 0, 0, 0, False
        for o in OP.finditer(m[1]):
            if o[1]:
                fn, size = fonts.get(o[1].decode(), ""), float(o[2])
                strong = strong or "Bold" in fn
            elif o[4]:
                if cur:
                    lines.append((x, y, size, cur))
                x, y, cur = float(o[4]), float(o[5]), ""
            else:
                cur += bytes.fromhex(o[3].decode()).decode("utf-16-be") if o[3] is not None else _lit(o[0][1:-4])
        lines.append((x, y, size, "".join(c if ord(c) < 0x10000 else "□" for c in cur)))
        text = "".join(l[3] for l in lines)
        face = bold if strong or (in_cell and blue & 1 and text and all(ord(c) > 0xFF for c in text)) else reg
        new = []
        for x, y, size, t in lines:
            was = sum(W_LATIN.get(c, 1000 if ord(c) > 0xFF else 556) for c in t) * size / 1000
            now = sum(face.width(c) for c in t) * size / 1000
            inside = clip and clip[0] <= x + 1 and x < clip[0] + clip[2]
            new.append([x, y, size, t, was - now, (x - clip[0], clip[0] + clip[2] - x - was) if inside and in_cell else None])
        blocks.append((m.start(), m.end(), face, new, in_cell))

    # Cell padding is 1.5pt + 6.75pt per indent, times the print scale. The scale that puts most texts on a left or right edge is the page's.
    gaps = [l[5] for bl in blocks for l in bl[3] if l[5] and abs(l[5][0] - l[5][1]) > 0.3]  # centred text says nothing about it
    edge = lambda gap, sc: any(abs(gap - sc * (1.5 + 6.75 * k)) < 0.06 for k in range(5))
    tries = Counter(round(g / (1.5 + 6.75 * k), 2) for pair in gaps for g in pair for k in range(2))
    scale = max([1.0] + [x for x, _ in tries.most_common(40) if 0.3 < x < 2], key=lambda sc: sum(edge(a, sc) or edge(b, sc) for a, b in gaps))
    out, pos = [], 0
    for start, end, face, lines, in_cell in blocks:
        new = b"BT\n"
        for x, y, size, t, slack, gap in lines:
            if gap and not edge(gap[0], scale):
                x += slack if edge(gap[1], scale) else slack / 2
            if not in_cell and abs(size - 6.75 * scale) < 0.1:  # chart text: GridCraft always draws it at 9 px, too small on paper
                x, y, size = x - 0.1 * (size * sum(map(face.width, t)) / 1000), y - 0.07 * size, size * 1.2
            face.used.update(map(ord, t))
            # Noto's Latin is wider than Helvetica: a text that would touch the cell's clip is set as narrow as GridCraft measured it
            narrow = 100 * (1 + slack / (size * sum(map(face.width, t)) / 1000)) if gap and slack < 0 and gap[1] < -slack and edge(gap[0], scale) else 100
            new += f"{face.name} {size:g} Tf {narrow:.1f} Tz\n1 0 0 1 {x:.3f} {y:.3f} Tm\n<{t.encode('utf-16-be').hex()}> Tj 100 Tz\n".encode()
        out += [data[pos:start], new + b"ET"]
        pos = end
    return b"".join(out) + data[pos:]


def convert(src, dst, only=None, serif=False, everything=False):
    kind = "Serif" if serif else "Sans"
    with tempfile.TemporaryDirectory() as d:
        show, left, hidden = prepare(src, f"{d}/a.xlsx", only, everything)
        if READY:
            out = subprocess.run(["gridcraft-cli", "run", "--in", f"{d}/a.xlsx", "--quiet", "--cmd", f'file.print={{"path":"{d}/a.pdf","sheets":"all"}}'], capture_output=True, text=True)
            if out.returncode:
                sys.exit(out.stderr or out.stdout)
            reg, bold = Face(f"{DIR}Noto{kind}CJK-Regular.ttc"), Face(f"{DIR}Noto{kind}CJK-Bold.ttc")
            w = PdfWriter(clone_from=PdfReader(f"{d}/a.pdf"))
            for p in w.pages:
                res = p["/Resources"].get_object()
                names = {k[1:]: v.get_object()["/BaseFont"] for k, v in res["/Font"].get_object().items()} if "/Font" in res else {}
                p[NameObject("/Contents")] = w._add_object(_stream(rewrite(p.get_contents().get_data(), names, reg, bold)))
            faces = DictionaryObject({NameObject(f.name): f.pdf(w) for f in (reg, bold) if f.used})
            for p in w.pages:
                p["/Resources"].get_object()[NameObject("/Font")] = faces
            w.compress_identical_objects()
            w.write(dst)
            pages = len(w.pages)
        else:
            pages = by_browser(src, dst, show, kind, d)
    print(f"{dst}: {pages} pages: {', '.join(show)}")
    if left and not only:
        print(f"  left out as data or calculation sheets: {', '.join(left)} (--all prints them)")
    if hidden and not only:
        print(f"  hidden in the workbook, so not printed: {', '.join(hidden)} (--sheet prints one)")


def by_browser(src, dst, show, kind, d):
    """Without fonttools and pypdf: each sheet as HTML through Chromium. Right Korean, simpler look."""
    print("note: the Python packages fonttools and pypdf are missing and could not be installed (no network?), so the simpler HTML route was used:\n"
          "  no conditional colours, data bars, sparklines or footers. Install both and run again for the full layout.")
    files = []
    for i, n in enumerate(show):
        subprocess.run(["gridcraft-cli", "convert", src, f"{d}/{i}.html", "--sheet", n], check=True, capture_output=True)
        with open(f"{d}/{i}.html", encoding="utf-8") as f:
            x = f.read()
        wide = max([float(v) for v in re.findall(r'<table style="width:([\d.]+)px', x)] + [float(m[1]) + float(m[2]) for m in re.finditer(r'left:([\d.]+)px[^"]*?width:([\d.]+)px', x)] + [1])
        land = "landscape" if wide > 760 else "portrait"
        css = (f'@page{{size:A4 {land};margin:12mm}}*{{font-family:"Noto {kind} CJK KR",sans-serif!important;-webkit-print-color-adjust:exact}}'
               f"body{{margin:0;zoom:{min(1, (1000 if land == 'landscape' else 670) / wide):.3f}}}")
        with open(f"{d}/{i}.html", "w", encoding="utf-8") as f:
            f.write(x.replace("<html>", '<html lang="ko">', 1).replace("</head>", f"<style>{css}</style></head>", 1))
        subprocess.run(["chromium", "--headless", "--no-sandbox", "--no-pdf-header-footer", f"--print-to-pdf={d}/{i}.pdf", f"file://{d}/{i}.html"], check=True, capture_output=True)
        files.append(f"{d}/{i}.pdf")
    subprocess.run(["qpdf", "--empty", "--pages", *files, "--", dst], check=True)
    return int(subprocess.run(["qpdf", "--show-npages", dst], capture_output=True, text=True, check=True).stdout)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("src"), a.add_argument("dst")
    a.add_argument("--sheet", action="append", help="repeat for several sheets; printed in workbook order")
    a.add_argument("--all", action="store_true", help="also print data and calculation sheets")
    a.add_argument("--png", action="store_true"), a.add_argument("--serif", action="store_true")
    a = a.parse_args()
    convert(a.src, a.dst, a.sheet, a.serif, a.all)
    if a.png:
        base = os.path.splitext(a.dst)[0]
        with tempfile.TemporaryDirectory(dir=os.path.dirname(os.path.abspath(a.dst))) as d:
            subprocess.run(["pdftoppm", "-r", "90", "-png", a.dst, f"{d}/p"], check=True)
            made = sorted(glob.glob(f"{d}/p-*.png"))
            for i, f in enumerate(made, 1):
                os.replace(f, f"{base}-{i}.png")
        print(f"  look at {base}-1.png … {base}-{len(made)}.png")
