#!/usr/bin/env python3
"""Turn a .docx into the PDF to deliver and one picture of all pages; the .docx itself is not changed. report.js runs it.

    python3 pdf.py report.docx            -> report.pdf, report-pages.png
    python3 pdf.py report.docx out.pdf    -> out.pdf, out-pages.png

Pages that end with much empty space are named, because that is the most common flaw.

The renderer has no Malgun Gothic (Korean bold gets lost) and breaks lines inside Korean words; Word does neither.
So a temporary copy gets Noto Sans CJK KR and invisible word joiners, which are then removed from the PDF's text layer.
"""
import html, re, subprocess, sys, tempfile, zipfile
from pathlib import Path

WJ = "\u2060"
WORD = r"[0-9A-Za-z가-힣%.,)\[\]’”·]"


def keep_words(xml: str) -> str:
    def paragraph(m):
        texts = list(re.finditer(r"(<w:t(?: [^>]*)?>)([^<]*)(</w:t>)", m.group()))
        out, pos = [], 0
        for i, t in enumerate(texts):
            s = re.sub(rf"(?<=[0-9A-Za-z가-힣(\[%.,·])(?=(?!&){WORD})", WJ, re.sub(r"&\w+;", lambda e: "\0" + e.group()[1:], t.group(2)))
            s = s.replace("\0", "&")
            s = re.sub(r"&([^;]*);", lambda e: "&" + e.group(1).replace(WJ, "") + ";", s)
            following = texts[i + 1].group(2) if i + 1 < len(texts) and "<w:t" not in m.group()[t.end():texts[i + 1].start()] and "<w:tab/>" not in m.group()[t.end():texts[i + 1].start()] else ""
            if s and following and re.match(r"[0-9A-Za-z가-힣(\[%.,)·]", s[-1]) and re.match(WORD, following):
                s += WJ
            out += [m.group()[pos:t.start()], t.group(1), s, t.group(3)]
            pos = t.end()
        return "".join(out) + m.group()[pos:]
    return re.sub(r"<w:p[ >](?:(?!<w:p[ >]).)*?</w:p>", paragraph, xml, flags=re.S)


def bare(t):
    return re.sub(r"[\s\u2060\u00a0]+", "", t)


def leaders(docx: Path):
    """Every paragraph of the body that has to stay with what follows (captions, headings, the line under a heading): place in the XML, its text, what follows it."""
    xml = zipfile.ZipFile(docx).read("word/document.xml").decode("utf-8")
    said = lambda x: bare(html.unescape("".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", x))))
    out, depth = [], 0
    for m in re.finditer(r"<w:tbl>|</w:tbl>|<w:p[ >].*?</w:p>", xml, re.S):
        if m[0] == "<w:tbl>":
            depth += 1
        elif m[0] == "</w:tbl>":
            depth -= 1
        elif not depth and re.search(r'<w:pStyle w:val="(?:Caption|Heading\d|Lead)"/>|<w:keepNext/>', m[0].partition("</w:pPr>")[0]) and said(m[0]):
            out.append((m.start(), said(m[0]), said(xml[m.end():m.end() + 6000])[:14]))
    return out


def stranded(pdf: Path, docx: Path):
    """(page, place in the XML) of a caption or heading that ends a page while its table or text is on the next one."""
    pages = [[bare(x) for x in p.splitlines() if bare(x)] for p in subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout.split("\f")]
    found = leaders(docx)
    for n, lines in enumerate(pages[:-2]):
        for x in reversed(lines[-2:]):  # the very last line is the page number, unless the page has none
            same = [f for f in found if len(x) > 1 and (f[1] == x or len(x) > 5 and f[1].endswith(x))]
            sure = [f for f in same if f[2] and f[2] in "".join(pages[n + 1][:8])]
            if same:
                return n + 1, (sure or same)[0][0]


def move(docx: Path, at: int):
    """Start the page at that paragraph, or at the heading right above it."""
    with zipfile.ZipFile(docx) as z:
        parts = {i.filename: z.read(i) for i in z.infolist()}
    xml = parts["word/document.xml"].decode("utf-8")
    while head := re.search(r'<w:p>(?:(?!<w:p[ >]).)*?<w:pStyle w:val="(?:Heading\d|Lead)"/>(?:(?!<w:p[ >]).)*?</w:p>\Z', xml[:at], re.S):
        at = head.start()
    if "<w:pageBreakBefore/>" in xml[at:xml.find("</w:pPr>", at)]:
        return False
    # schema order: pStyle, keepNext, keepLines, pageBreakBefore
    new = re.sub(r'(<w:pStyle w:val="\w+"/>(?:<w:keepNext/>)?(?:<w:keepLines/>)?)', r"\1<w:pageBreakBefore/>", xml[at:], count=1)
    parts["word/document.xml"] = (xml[:at] + new).encode("utf-8")
    with zipfile.ZipFile(docx, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            z.writestr(name, data)
    return True


def readable(raw: Path, qdf: Path, pdf: Path):
    """Take the word joiners out of the text layer, so that search, copying and the look at page ends work."""
    subprocess.run(["qpdf", "--qdf", "--object-streams=disable", raw, qdf], check=True)
    data = re.sub(rb"(<[0-9A-Fa-f]{4}>) <2060>\n", rb"\1 <>\n", qdf.read_bytes())          # character map
    data = re.sub(rb"<feff(?:[0-9A-Fa-f]{4})*>", lambda m: b"<feff" + b"".join(             # bookmarks, replacement text
        x for x in re.findall(rb"[0-9A-Fa-f]{4}", m.group()[5:]) if x != b"2060") + b">", data)
    data = re.sub(rb"\n *\/Suspects false(?=\n)", b"", data)                                    # the default value; Poppler reports it as an error
    qdf.write_bytes(data)
    qdf.write_bytes(subprocess.run(["fix-qdf", qdf], check=True, stdout=subprocess.PIPE).stdout)  # new lengths and offsets
    subprocess.run(["qpdf", "--object-streams=generate", qdf, pdf], check=True)


def main(src: Path, pdf: Path, tail=None):
    with tempfile.TemporaryDirectory() as tmp:
        copy, raw, qdf = Path(tmp, "copy.docx"), Path(tmp, "raw.pdf"), Path(tmp, "q.pdf")
        with zipfile.ZipFile(src) as zin, zipfile.ZipFile(copy, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item)
                if item.filename.endswith(".xml"):
                    text = data.decode("utf-8")
                    text = re.sub("Malgun Gothic|맑은 고딕", "Noto Sans CJK KR", text)
                    if re.match(r"word/(document|header|footer|footnotes)", item.filename):
                        text = keep_words(text)
                    data = text.encode("utf-8")
                zout.writestr(item.filename, data)
        for _ in range(12):  # Word keeps a caption or heading with what follows; the renderer may leave it behind, so the break is set by hand in the copy
            subprocess.run(["wordcraft-cli", "convert", copy, raw], check=True, stdout=subprocess.DEVNULL)
            readable(raw, qdf, pdf)
            if not (left := stranded(pdf, copy)) or not move(copy, left[1]):
                break
        if left:
            print(f"참고: {left[0]}쪽 끝에 제목만 남음. 그 앞의 글이나 그림을 줄이거나 늘릴 것")
        subprocess.run(["pdftoppm", "-png", "-r", "75", pdf, Path(tmp, "p")], check=True)
        pages = sorted(Path(tmp).glob("p-*.png"))
        for n, page in enumerate(pages[:-1], 1):
            # body area only: the running header (top 7 %) and the page number (bottom 8 %) are cut off first
            box = subprocess.run(["convert", page, "-gravity", "north", "-crop", "100%x92%+0+0", "+repage", "-fuzz", "4%", "-format", "%@ %h", "info:"], capture_output=True, text=True).stdout
            m = re.match(r"\d+x(\d+)\+\d+\+(\d+) (\d+)", box)
            if m and n > 1 and (empty := 1 - (int(m[1]) + int(m[2])) / int(m[3])) > 0.27:
                print(f"참고: {n}쪽 아래 {empty:.0%}가 비어 있음")
        sheet = pdf.with_name(pdf.stem + "-pages.png")
        text = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout.split("\f")[:-1]
        if (at := [n for n, t in enumerate(text) if re.search(r"^\s*출처\s*$", t, re.M)]) and at[-1] < len(text) - 1:
            print("출처가 다음 쪽으로 넘어감")  # report.js reads this and tries two columns
        if tail:  # video.js asks where the closing list stands: its page, all pages, and whether it has its page to itself
            text = [[bare(x) for x in p.splitlines() if bare(x)] for p in subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout.split("\f")[:-1]]
            at = [(n, p.index(bare(tail))) for n, p in enumerate(text) if bare(tail) in p]
            if at:
                print(f"#끝목록 {at[-1][0] + 1} {len(text)} {int(at[-1][1] <= 1)}")
        subprocess.run(["montage", *pages, "-tile", "4x", "-geometry", "+8+8", "-background", "#8a8a8a", sheet], check=True)
    print(pdf, sheet, sep="\n")


if __name__ == "__main__":
    source = Path(sys.argv[1])
    main(source, Path(sys.argv[2]) if len(sys.argv) > 2 else source.with_suffix(".pdf"), *sys.argv[3:4])
