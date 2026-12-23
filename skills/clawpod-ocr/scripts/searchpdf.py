"""Searchable PDF: the original page (or the straightened photo) with invisible, selectable words over it. Used by ocr.py.
The words come from the result, corrections included. A PDF page keeps its own pictures; an older OCR layer is removed first."""
import collections, difflib, glob, re, subprocess, sys, tempfile, zlib
from pathlib import Path

from reading import HOME, bend, cv2, load, np, pdf_info


def corrected(p, text, strict=False):
    """Put the words of a text on the places the engine found: [(line quad, [(word, u0, u1)])]. A line the text leaves out keeps
    the engine's words, or none when strict."""
    src, at = [], []
    for i, l in enumerate(p["lines"]):
        for w, u, v in l["words"]:
            for k, c in enumerate(w):
                src.append(c)
                at.append((i, u + (v - u) * k / len(w), u + (v - u) * (k + 1) / len(w)))
    text = re.sub(r"\[\^(\d+)\]:?", r"\1", text)
    words = re.sub(r"^#+ |^[|\-\s]+$|\||\*\*", " ", text, flags=re.M).split()
    dst = [(c, n) for n, w in enumerate(words) for c in w]
    sm = difflib.SequenceMatcher(None, src, [c for c, _ in dst], False)
    place = [None] * len(dst)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal" or op == "replace" and i2 - i1 <= 12 and j2 - j1 <= 12:
            for j in range(j1, j2):
                place[j] = at[min(i2 - 1, i1 + int((j - j1) * (i2 - i1) / (j2 - j1)))]
    got = collections.defaultdict(list)
    used = collections.Counter()
    pos, last = 0, None
    for w in words:
        parts = _runs(place[pos:pos + len(w)], w)
        if not parts and last is not None:  # no engine saw this word: it stands behind the one before it
            last[0] += " " + w
        for n, (line, grp) in enumerate(parts):
            used[line] += len(grp[0])
            if strict or not n:  # a word broken at a line end stands whole on the first line, so that a search finds it
                last = [grp[0] if strict else w, min(g[1] for g in grp[1]), max(g[2] for g in grp[1])]
                got[line].append(last)
        pos += len(w)
    out = []
    for i, l in enumerate(p["lines"]):
        own = sum(len(w[0]) for w in l["words"])
        ws = sorted(got[i], key=lambda w: w[1]) if used[i] >= .5 * own else [] if strict else l["words"]
        out.append((l["box"], [w for w in ws if w[0].strip()]))
    return out


def _runs(places, word):
    out, first = [], ""
    for c, q in zip(word, places):
        if q is None:
            if out:
                out[-1][1][0] += c
            else:
                first += c
            continue
        if not out or out[-1][0] != q[0]:
            out.append([q[0], ["", []]])
        out[-1][1][0] += first + c
        first = ""
        out[-1][1][1].append(q)
    return [(l, g) for l, g in out]


class Pdf:
    """Just enough PDF: pictures plus invisible, selectable text in a glyphless font."""

    def __init__(self):
        self.o = [None, None]  # catalog, page tree
        cmap = ("/CIDInit /ProcSet findresource begin 12 dict begin begincmap /CMapName /Adobe-Identity-UCS def /CMapType 2 def "
                "1 begincodespacerange <0000> <FFFF> endcodespacerange 1 beginbfrange <0000> <FFFF> <0000> endbfrange endcmap end end").encode()
        uni = self.stream({}, cmap)
        desc = self.add("<</Type/FontDescriptor/FontName/GlyphLessFont/Flags 5/FontBBox[0 0 500 1000]/ItalicAngle 0/Ascent 1000/Descent -1/CapHeight 1000/StemV 80%s>>" % self.glyphless())
        cid = self.add(f"<</Type/Font/Subtype/CIDFontType2/BaseFont/GlyphLessFont/CIDSystemInfo<</Registry(Adobe)/Ordering(Identity)/Supplement 0>>/FontDescriptor {desc} 0 R/DW 500/CIDToGIDMap {self.stream({}, bytes([0, 1]) * 65536)} 0 R>>")
        self.font = self.add(f"<</Type/Font/Subtype/Type0/BaseFont/GlyphLessFont/Encoding/Identity-H/DescendantFonts[{cid} 0 R]/ToUnicode {uni} 0 R>>")
        self.pages = []

    def glyphless(self):
        f = next(iter(glob.glob(str(HOME / "tess/usr/share/tesseract-ocr/*/tessdata/pdf.ttf")) + glob.glob("/usr/share/tesseract-ocr/*/tessdata/pdf.ttf")), None)
        if not f:
            return ""  # readers substitute a font; the text is invisible, so only its codes and widths matter
        data = Path(f).read_bytes()
        return f"/FontFile2 {self.stream({'Length1': len(data)}, data)} 0 R"

    def add(self, body):
        self.o.append(body.encode() if isinstance(body, str) else body)
        return len(self.o)

    def stream(self, d, data, raw=False):
        z = data if raw else zlib.compress(data)
        head = "".join(f"/{k} {v}" for k, v in d.items()) + ("" if raw else "/Filter/FlateDecode")
        return self.add(f"<<{head}/Length {len(z)}>>stream\n".encode() + z + b"\nendstream")

    def page(self, w, h, lines, jpeg=None):
        """lines: [(quad in points, y down, [(word, u0, u1)])]"""
        c, res = [], f"/Font<</F {self.font} 0 R>>"
        if jpeg:
            im = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
            i = self.stream({"Type": "/XObject", "Subtype": "/Image", "Width": im.shape[1], "Height": im.shape[0], "ColorSpace": "/DeviceRGB", "BitsPerComponent": 8, "Filter": "/DCTDecode"}, jpeg, raw=True)
            res += f"/XObject<</I {i} 0 R>>"
            c.append(f"q {w:.2f} 0 0 {h:.2f} 0 0 cm /I Do Q")
        c.append("BT 3 Tr")
        for q, words in lines:
            if not words:
                continue
            q = np.float64(q)
            base, up = q[2] - q[3], (q[0] + q[1] - q[2] - q[3]) / 2
            W, size = np.linalg.norm(base), max(1.0, np.linalg.norm(up) * .8)
            if W < 1:
                continue
            ux, uy = base / W
            sx, sy = (float(np.sign(ux)), 0.0) if abs(ux) > abs(uy) else (0.0, float(np.sign(uy)))
            if abs(ux * sy - uy * sx) * W < 1.3 * np.linalg.norm(up):  # nearly straight: each word straight at its own height,
                ux, uy = sx, sy                                      # because readers cut a word whose baseline slopes
            for i, (t, u, v) in enumerate(words):
                code = t.encode("utf-16-be")
                end = max(u + 1e-3, min(v, words[i + 1][1] - .25 * size / W) if i + 1 < len(words) else v)
                o = q[3] + up * .14 + base * (u + end) / 2 - np.float64([ux, uy]) * (end - u) * W / 2
                c.append(f"{ux:.5f} {-uy:.5f} {uy:.5f} {ux:.5f} {o[0]:.2f} {h - o[1]:.2f} Tm /F {size:.2f} Tf {max(1, (end - u) * W / (size * .5 * len(code) / 2) * 100):.2f} Tz <{code.hex().upper()}> Tj")
                gap = (words[i + 1][1] - end) * W if i + 1 < len(words) else .25 * size
                c.append(f"{max(1, gap / (size * .5) * 100):.2f} Tz <0020> Tj")
        c.append("ET")
        s = self.stream({}, "\n".join(c).encode())
        self.pages.append(self.add(f"<</Type/Page/Parent 2 0 R/MediaBox[0 0 {w:.2f} {h:.2f}]/Resources<<{res}>>/Contents {s} 0 R>>"))

    def save(self, path):
        self.o[0] = b"<</Type/Catalog/Pages 2 0 R/Lang(ko-KR)>>"
        self.o[1] = f"<</Type/Pages/Count {len(self.pages)}/Kids[{' '.join(f'{p} 0 R' for p in self.pages)}]>>".encode()
        b, pos = bytearray(b"%PDF-1.6\n%\xe2\xe3\xcf\xd3\n"), []
        for i, o in enumerate(self.o, 1):
            pos.append(len(b))
            b += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
        x = len(b)
        b += f"xref\n0 {len(self.o) + 1}\n0000000000 65535 f \n".encode() + b"".join(f"{p:010d} 00000 n \n".encode() for p in pos)
        b += f"trailer\n<</Size {len(self.o) + 1}/Root 1 0 R>>\nstartxref\n{x}\n%%EOF\n".encode()
        Path(path).write_bytes(b)


def unflatten(p, q):
    """Points of the straight page back on the original."""
    q = np.float64(q).reshape(-1, 2)
    if p.get("bend"):
        q = np.stack([q[:, 0], q[:, 1] + bend(p["bend"], q[:, 0], q[:, 1], p["w"], p["h"])], 1)
    return cv2.perspectiveTransform(q[None], np.linalg.inv(np.float64(p["M"])))[0]


def jpeg_size(path):
    im = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
    return im.shape[1::-1]


def make(pages, text, picture, path, original=False):
    """text(page) -> its text; picture(page) -> file of the straightened page; original=True keeps photos as they were taken."""
    qpdf = lambda *x: subprocess.run(["qpdf", *map(str, x)], capture_output=True, text=True)
    with tempfile.TemporaryDirectory() as t:
        done = []
        for src in dict.fromkeys(p["source"] for p in pages):
            mine = [p for p in pages if p["source"] == src]
            size = pdf_info(src) if mine[0]["page"] else None
            doc = Pdf()
            for p in mine:
                L = corrected(p, text(p)) if p["lines"] else []
                if p["page"]:  # a PDF page stays as it is; the words go over it at the scan's own angle
                    w, h = size[p["page"]]
                    s = w / p["raw"][0] if L else 1
                    doc.page(w, h, [(unflatten(p, q) * s, ws) for q, ws in L])
                    continue
                keep = original or p.get("error") or not p["lines"]
                if keep:
                    im = load(src)
                    H, W = im.shape[:2]
                    jpeg = Path(src).read_bytes() if Path(src).suffix.lower() in (".jpg", ".jpeg") and (W, H) == jpeg_size(src) else cv2.imencode(".jpg", im, [1, 90])[1].tobytes()
                    L = [(unflatten(p, q), ws) for q, ws in L]
                else:
                    W, H, jpeg = p["w"], p["h"], Path(picture(p)).read_bytes()
                s = 841.89 / max(W, H) if 1.3 < max(W, H) / min(W, H) < 1.5 else 72 / 200
                doc.page(W * s, H * s, [(np.float64(q) * s, ws) for q, ws in L], jpeg)
            f = f"{t}/{len(done)}.pdf"
            doc.save(f)
            if size:
                base = src
                if any(p.get("old_layer") for p in mine):  # drop the earlier OCR text, or every word would be found twice
                    old = [p["page"] for p in mine if p.get("old_layer")]
                    subprocess.run(["gs", "-q", "-dBATCH", "-dNOPAUSE", "-sDEVICE=pdfwrite", "-dFILTERTEXT", "-sPageList=" + ",".join(map(str, old)), f"-sOutputFile={t}/clean.pdf", src], check=True, capture_output=True)
                    pick = [x for p in mine for x in ((f"{t}/clean.pdf", old.index(p["page"]) + 1) if p["page"] in old else (src, p["page"]))]
                    qpdf("--empty", "--pages", *pick, "--", f"{t}/base.pdf")
                    base = f"{t}/base.pdf"
                elif len(mine) != len(size):
                    qpdf(src, "--pages", ".", ",".join(str(p["page"]) for p in mine), "--", f"{t}/base.pdf")
                    base = f"{t}/base.pdf"
                r = qpdf(base, "--overlay", f, "--", f"{t}/over.pdf")
                if r.returncode not in (0, 3):
                    sys.exit(f"PDF에 글자를 넣지 못했습니다: {r.stderr.strip()[-300:]}")
                turn = collections.defaultdict(list)
                for i, p in enumerate(mine, 1):
                    if p.get("M") and (k := round(np.degrees(np.arctan2(p["M"][1][0], p["M"][0][0])) / 90) % 4):
                        turn[k * 90].append(str(i))
                f = f"{t}/turn{len(done)}.pdf"
                qpdf(f"{t}/over.pdf", f, *[f"--rotate=+{d}:{','.join(n)}" for d, n in turn.items()])
            done.append(f)
        if len(done) > 1:
            r = qpdf("--empty", "--pages", *done, "--", path)
            if r.returncode not in (0, 3):
                sys.exit(r.stderr)
        else:
            Path(path).write_bytes(Path(done[0]).read_bytes())
