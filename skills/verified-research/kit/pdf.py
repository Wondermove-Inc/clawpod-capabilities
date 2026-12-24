#!/usr/bin/env python3
"""Turn a .docx into the PDF to deliver and one picture of all pages; the .docx itself is not changed. report.js runs it.

    python3 pdf.py report.docx            -> report.pdf, report-pages.png
    python3 pdf.py report.docx out.pdf    -> out.pdf, out-pages.png

Pages that end with much empty space are named, because that is the most common flaw.

The renderer has no Malgun Gothic (Korean bold gets lost) and breaks lines inside Korean words; Word does neither.
So a temporary copy gets Noto Sans CJK KR and invisible word joiners, which are then removed from the PDF's text layer.
"""
import re, subprocess, sys, tempfile, zipfile
from pathlib import Path

WJ = "\u2060"
WORD = r"[0-9A-Za-z가-힣%.,)\]’”·]"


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


def stranded(pdf: Path):
    """The caption ('표 3') that ends a page while its table or chart is on the next one."""
    pages = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout.replace(WJ, "").split("\f")
    for page in pages:
        lines = [x.strip() for x in page.splitlines() if x.strip()]
        for x in lines[-2:]:  # the very last line is the page number, unless the page has none
            if m := re.match(r"(표|그림) (\d+)  ?\S", x):
                return m[1], m[2]


def move(docx: Path, caption):
    """Start the page at that caption, or at the heading that belongs to it."""
    with zipfile.ZipFile(docx) as z:
        parts = {i.filename: z.read(i) for i in z.infolist()}
    xml = parts["word/document.xml"].decode("utf-8")
    for m in re.finditer(r'<w:p>(?:(?!</w:p>).)*?<w:pStyle w:val="Caption"/>.*?</w:p>', xml, re.S):
        if re.match(rf"{caption[0]}\s*{caption[1]}(?!\d)", "".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", m[0])).replace(WJ, "")):
            at = m.start()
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
    return False


def readable(raw: Path, qdf: Path, pdf: Path):
    """Take the word joiners out of the text layer; only then can the ends of the pages be read."""
    subprocess.run(["qpdf", "--qdf", "--object-streams=disable", raw, qdf], check=True)
    data = re.sub(rb"(<[0-9A-Fa-f]{4}>) <2060>\n", rb"\1 <>\n", qdf.read_bytes())          # character map
    data = re.sub(rb"<feff(?:[0-9A-Fa-f]{4})*>", lambda m: b"<feff" + b"".join(             # bookmarks, replacement text
        x for x in re.findall(rb"[0-9A-Fa-f]{4}", m.group()[5:]) if x != b"2060") + b">", data)
    data = re.sub(rb"\n *\/Suspects false(?=\n)", b"", data)                                    # the default value; Poppler reports it as an error
    qdf.write_bytes(data)
    qdf.write_bytes(subprocess.run(["fix-qdf", qdf], check=True, stdout=subprocess.PIPE).stdout)  # new lengths and offsets
    subprocess.run(["qpdf", "--object-streams=generate", qdf, pdf], check=True)


def main(src: Path, pdf: Path):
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
        for _ in range(12):  # Word keeps a caption with its table; the renderer may leave it behind, so the break is set by hand in the copy
            subprocess.run(["wordcraft-cli", "convert", copy, raw], check=True, stdout=subprocess.DEVNULL)
            readable(raw, qdf, pdf)
            if not (left := stranded(pdf)) or not move(copy, left):
                break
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
        subprocess.run(["montage", *pages, "-tile", "4x", "-geometry", "+8+8", "-background", "#8a8a8a", sheet], check=True)
    print(pdf, sheet, sep="\n")


if __name__ == "__main__":
    source = Path(sys.argv[1])
    main(source, Path(sys.argv[2]) if len(sys.argv) > 2 else source.with_suffix(".pdf"))
