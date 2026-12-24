#!/usr/bin/env python3
"""Second look at a research: do the links still hold the quotes, and does every number in the report come from the notes?

    python3 check.py notes.md                       링크를 다시 열어 인용문이 그대로 있는지 본다
    python3 check.py notes.md out/보고서.docx report.js
                                                    보고서에 쓴 출처만 보고, 노트에 없는 숫자도 찾는다
    --numbers                                       숫자만 본다(인터넷 없이; report.js가 저장할 때 부른다)

With the script given, only numbers typed in it are listed; what it worked out itself is left out.
notes may be files or folders of .md files. A law.go.kr/법령/… link is followed to the page that holds the text. It only reports; what it cannot open or find is for you to look at by hand.
"""
import html, re, subprocess, sys, tempfile, unicodedata, zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

SHORT = 8  # characters; a shorter quote is found in almost any page
AGENTS = ["Mozilla/5.0", "curl/8.5"]  # some Korean and foreign sites refuse one of the two


def squeeze(t):
    t = unicodedata.normalize("NFKC", html.unescape(html.unescape(t)))
    return re.sub(r"[\s\u200b\u2060\u00ad\ufeff|│“”‘’\"']+", "", t)


def readable(data):
    """All the ways the text of a page can be read, joined: a quote found in any of them counts."""
    if data[:5] == b"%PDF-":
        with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
            f.write(data)
            f.flush()
            return "\n".join(subprocess.run(["pdftotext", *mode, f.name, "-"], capture_output=True, timeout=120).stdout.decode("utf-8", "replace") for mode in (["-layout"], []))
    if data[:2] == b"PK":
        import io
        z = zipfile.ZipFile(io.BytesIO(data))
        return "\n".join(re.sub(r"<[^>]+>", "", z.read(n).decode("utf-8", "replace")) for n in z.namelist() if n.endswith((".xml", ".txt", ".csv")))
    m = re.search(rb"charset=[\"']?([\w-]+)", data[:3000])
    for enc in dict.fromkeys([(m[1].decode() if m else "utf-8"), "utf-8", "cp949"]):
        try:
            text = data.decode(enc)
            break
        except (UnicodeDecodeError, LookupError):
            text = data.decode("utf-8", "replace")
    bare = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", text)
    return "\n".join([re.sub(r"<[^>]+>", "", bare), text])


def fetch(url, agent="Mozilla/5.0"):
    with tempfile.NamedTemporaryFile() as f:
        r = subprocess.run(["curl", "-sL", "--compressed", "-m", "90", "-A", agent, "-o", f.name, "-w", "%{http_code}", "--", url], capture_output=True, text=True)
        return ("" if r.returncode else r.stdout), Path(f.name).read_bytes()


def law(shell):
    """The address with the text behind a law.go.kr page: the page itself is a frame that a script fills."""
    t = shell.decode("utf-8", "replace")
    got = lambda key: (re.search(rf'id="{key}"[^>]*value="(\d+)"', t) or [0, ""])[1]
    day = re.search(r"\[?시행\s*(\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})", t)
    if (seq := got("lsiSeq")) and day:
        return f"https://www.law.go.kr/LSW/lsInfoR.do?lsiSeq={seq}&efYd={day[1]}{int(day[2]):02d}{int(day[3]):02d}"
    if seq := got("admRulSeq"):
        return f"https://www.law.go.kr/LSW/admRulInfoR.do?admRulSeq={seq}"
    if seq := got("ordinSeq"):
        return f"https://www.law.go.kr/LSW/ordinInfoR.do?ordinSeq={seq}&chrClsCd=010202"


def kosis(org, tbl, quotes):
    """Quotes whose label and numbers do not stand, in this order, in one row of the table (yearly, monthly or quarterly)."""
    now, left = date.today(), quotes
    months = [f"{now.year - (now.month - 1 < i)}{(now.month - 1 - i) % 12 + 1:02d}" for i in range(1, 25)]
    for ask in ("Y," + ",".join(str(y) for y in range(now.year - 1, 2009, -1)), "M," + ",".join(months), "Q," + ",".join(f"{y}{q:02d}" for y in range(now.year, now.year - 4, -1) for q in (4, 3, 2, 1))):
        if not left:
            break
        rows, above = [], []
        for line in subprocess.run([sys.executable, Path(__file__).with_name("kosis.py"), org, tbl, ask], capture_output=True, text=True).stdout.splitlines()[1:]:
            cells = [x.strip() for x in line.split("|")]
            above = [x or (above[i] if i < len(above) and not re.search(r"\d", above[i]) else "") for i, x in enumerate(cells)]
            rows.append((squeeze("".join(x for x in above if not re.fullmatch(r"-?[\d,.]+", x))), [x for x in cells if re.fullmatch(r"-?[\d,.]+", x)]))

        def held(q):
            words, want = squeeze(re.sub(r"(?<!\S)-?\d[\d,.]*(?!\S)", "", q)), re.findall(r"(?<!\S)-?\d[\d,.]*(?!\S)", q)
            for label, values in rows:
                it = iter(values)
                if words in label and want and all(any(v == w for v in it) for w in want):
                    return True
        left = [q for q in left if not held(q)]
    return left


def notes(*paths):
    out, part, cur = {}, "", None
    files = [f for p in map(Path, paths) for f in (sorted(p.glob("*.md")) if p.is_dir() else [p])]
    full = "\n".join(f.read_text(encoding="utf-8") for f in files)
    for line in full.splitlines():
        if m := re.match(r"##\s+(.+)", line):
            part, cur = m[1], None
        elif part.startswith("출처") and (m := re.match(r"###\s+(\S+)", line)):
            cur = out.setdefault(m[1], {"quotes": []})
        elif cur is not None and (m := re.match(r"-\s*(링크|확인|제목)\s*[:：]\s*(.+)", line)):
            cur[m[1]] = m[2].strip()
        elif cur is not None and line.startswith(">"):
            cur["quotes"].append(line[1:].strip())
    return full, out


def look(item):
    sid, s = item
    if not s.get("링크", "").startswith("http"):
        return sid, "링크 없음", []
    if not s["quotes"]:
        return sid, "인용문 없음", []
    quotes = [q for q in s["quotes"] if len(squeeze(q)) >= SHORT]
    if not quotes:
        return sid, f"인용문이 {SHORT}자보다 짧아 확인이 안 됨(한 문장이나 표의 한 행을 적을 것)", []
    if m := re.search(r"kosis\.kr/statHtml/statHtml\.do\?orgId=(\d+)&tblId=(\w+)", s["링크"]):  # the page has no numbers
        missing = kosis(m[1], m[2], quotes)
        return sid, "KOSIS 값과 비교" if missing else "확인", missing
    missing, status = quotes, "열리지 않음"
    for agent in AGENTS:
        code, data = fetch(s["링크"], agent)
        if "law.go.kr" in s["링크"] and code and (inner := law(data)) and inner != s["링크"]:
            data += b"\n" + fetch(inner, agent)[1]
        if not code or not data:
            continue
        if data[:4] == b"\xd0\xcf\x11\xe0":
            return sid, "HWP 등 옛 형식 파일이라 여기서는 읽지 못함(열어서 확인)", []
        try:
            text = readable(data)
        except Exception as e:  # an odd file is a note for the reader, not a reason to stop
            status = f"읽지 못함({type(e).__name__})"
            continue
        if data[:5] == b"%PDF-" and len(squeeze(text)) < 40:
            return sid, "글자가 없는 그림 PDF(pdftoppm으로 띄워 확인)", []
        body = squeeze(text)
        left = [q for q in quotes if squeeze(q) not in body]
        if len(left) < len(missing) or status == "열리지 않음":
            missing, status = left, f"HTTP {code}"
        if not left:
            return sid, "확인", []
    return sid, status, missing


NUM = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")


def numbers(text):
    return {m.replace(",", "").rstrip(".") for m in NUM.findall(text)}


def typed(doc, script, full):
    """Numbers of the report that are in no note, with the sentence they stand in."""
    xml = zipfile.ZipFile(doc).read("word/document.xml").decode("utf-8")
    cut = xml.find('w:name="src_')  # the source list itself is not checked
    paras = [html.unescape("".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", re.sub(r'<w:hyperlink [^>]*w:anchor="src_.*?</w:hyperlink>', "", p)))) for p in re.findall(r"<w:p[ >].*?</w:p>", xml[:cut if cut > 0 else None], re.S) if '<w:pStyle w:val="TOC' not in p]
    known = numbers(full)
    # rounded, or written in 천·만·억·조 instead of 원
    known |= {f"{float(n) / u:.{d}f}" for n in known for u in (1, 1e3, 1e4, 1e8) for d in (0, 1) if float(n) / u >= 1}
    mine = numbers(re.sub(r"(?<=\d)_(?=\d)", "", script)) if script else None
    lost = {}
    for p in paras:
        for n in numbers(p) - known:
            if len(n.replace(".", "")) >= 3 and not re.fullmatch(r"[1-9]00", n) and not re.fullmatch(r"(19|20)\d\d", n) and (mine is None or n in mine):
                lost.setdefault(n, p.strip()[:60])
    return lost


def main():
    args = [a for a in sys.argv[1:] if a != "--numbers"]
    doc, js = (next((a for a in args if a.endswith(e)), None) for e in (".docx", ".js"))
    paths = [a for a in args if a not in (doc, js)]
    if not paths:
        sys.exit(__doc__)
    full, src = notes(*paths)
    only = "--numbers" in sys.argv
    if doc:
        lost = typed(doc, Path(js).read_text(encoding="utf-8") if js else "", full)
        if lost or not only:
            print(f"{'참고: ' if only else ''}{'스크립트에 직접 적은' if js else '보고서의'} 숫자 가운데 노트에 없는 것 {len(lost)}개" + (": 잘못 옮겼는지 보고, 맞으면 노트에 출처나 식을 적는다" if lost else ""))
        for n, p in list(lost.items())[:40]:
            print(f"  {n}  ←  {p}")
        xml = zipfile.ZipFile(doc).read("word/document.xml").decode("utf-8")
        src = {k: v for k, v in src.items() if f'w:anchor="src_{k}"' in xml}
    if only:
        return
    with ThreadPoolExecutor(6) as pool:
        found = list(pool.map(look, src.items()))
    good = [s for s, st, _ in found if st == "확인"]
    print(f"출처 {len(found)}건 가운데 인용문까지 다시 확인 {len(good)}건")
    for sid, status, missing in found:
        if status != "확인":
            print(f"  {sid}: {status}" + (f" [{src[sid]['확인']}]" if src[sid].get("확인") else "") + (f", 못 찾은 인용 {len(missing)}/{len(src[sid]['quotes'])}: {missing[0][:60]}" if missing else ""))


if __name__ == "__main__":
    main()
