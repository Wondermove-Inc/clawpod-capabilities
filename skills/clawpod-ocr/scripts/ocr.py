#!/usr/bin/env python3
"""Korean and English scans and photos -> checked text, Excel, Word, searchable PDF, kept in one result folder.

  python3 ocr.py read FILE...|FOLDER [-o DIR] [--pages 1-30,45] [--password PW]
        reads everything and prints DIR (default /workspace/out/ocr/<날짜>_<원본 이름>). Same command again: goes on where it
        stopped. More files with the same -o DIR: added behind the pages already there.
  python3 ocr.py fix  DIR '3번=8,300' '1-22=전체 줄' '1-22:옛 값>새 값' '1-30==새 값' '1-31=ok' '1-32=?' '나머지=ok' '영수증 2.합계=5,500'
        writes what was seen in the picture into the result and makes every file made so far again (--file fixes.json works too).
        == changes every place read the same way, ok = the reading is right, ? = cannot be read, stays on the review sheet,
        나머지 = every other open place.
  python3 ocr.py undo DIR                takes the last fix, text or receipts back
  python3 ocr.py lines DIR [2|2-14|찾을 말]     numbers and readings of the lines of a page, or of every line with these words
  python3 ocr.py text DIR mine.md        my own reading of the page(s) replaces the engine's text ([2쪽] lines separate pages)
  python3 ocr.py compare DIR mine.md|mine.json [--pages 1]     numbers and names of mine that no engine saw, and the reverse
  python3 ocr.py receipts DIR [receipts.json]     no file: writes a draft DIR/영수증.json to check; with file: takes it over
  python3 ocr.py make DIR pdf|word|side|excel|expense|report [name] ...     finished files (below)
  python3 ocr.py zoom DIR 2-14 [2:x0,y0,x1,y1]     enlarged crop

make: pdf = searchable PDF · word = editable Word of the text · side = original and text side by side · excel = the tables ·
expense = 경비정산 from the receipts · report = result report. `pdf --original` keeps photos as they were taken.
`excel|expense 이름.xlsx --columns "일자, 거래처=적요, 금액"` = only these columns, in this order, under these names, no other lines.
"""
import argparse, base64, collections, datetime, difflib, glob, hashlib, html, json, os, re, shutil, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reading
from reading import HERE, IMAGES, agreed, box, cut, cv2, np

NAMES = dict(pdf="{}_검색용.pdf", word="{}.docx", side="{}_대조.docx", excel="{}_표.xlsx", expense="경비정산.xlsx", report="{}_결과 보고서.docx")


# ── the result: one folder, one file that everything else is made from ──────────────────────────────────
class Result:
    def __init__(self, d):
        self.dir = Path(d).resolve()
        self.work = self.dir / ".work"
        self.file = self.dir / "읽기결과.json"
        self.load()

    def load(self):
        self.s = json.loads(self.file.read_text(encoding="utf-8")) if self.file.exists() else dict(title="", made="", pages=[], fixes=[], receipts=[], asked={}, outputs={}, notes=[])
        self.groups = []

    @property
    def pages(self):
        return self.s["pages"]

    def need(self):
        if not self.pages:
            sys.exit(f"{self.dir}: 읽은 쪽이 없습니다. 먼저 read를 실행하세요.")
        return self

    def picture(self, p):
        return str(self.dir / "쪽그림" / f"{p['no']:03d}.jpg")

    def image(self, p):
        return cv2.imread(self.picture(p))

    def index(self):
        return {l["id"]: (p, l) for p in self.pages for l in p["lines"]}

    def open(self):
        """Doubtful lines, worst first; words and names in alphabetical order, so that 한다온 and 한다은 stand side by side."""
        def rank(l):
            w = l["why"]
            r = 0 if l.get("rank") == 0 else 1 if "?" in l["text"] or l.get("unread") else 2 if re.search("숫자|번호|날짜|쉼표|0으로", w) else 3 if re.search("코드|모양", w) else 4
            return (r, l["text"] if r == 4 else "", l["score"])
        return sorted(((p, l) for p in self.pages for l in p["lines"] if l.get("why")), key=lambda x: (rank(x[1])))

    def keep_history(self):
        d = self.work / "이전"
        d.mkdir(exist_ok=True)
        old = sorted(d.glob("*.json"))
        for f in old[:-19]:
            f.unlink()
        if self.file.exists():
            shutil.copy2(self.file, d / f"{int(old[-1].stem) + 1 if old else 1:04d}.json")

    def text(self, p):
        if p.get("body") is not None:
            return p["body"]
        if p.get("layer"):
            return p["text"]
        vocab = self.vocab if hasattr(self, "vocab") else set()
        if p.get("parts"):  # several receipts on one picture: one after the other
            by = {l["id"]: l for l in p["lines"]}
            return "\n\n".join(reading.compose([by[i] for i in part if i in by], vocab) for part in p["parts"])
        return reading.compose(p["lines"], vocab, p.get("tables")) or (f"(읽지 못한 쪽: {p['error']})" if p.get("error") else "(글자를 찾지 못한 쪽)")

    def refresh(self):
        """Tables, sums and doubts, worked out again from the lines."""
        import sheets
        ix = self.index()
        for _, l in ix.values():
            if l.get("rank") == 0:
                l["why"] = None
                del l["rank"]
        self.settle(ix)
        found = sheets.tables_by_page(self.pages, self.image)
        for p, T in found:
            p["tables"] = [sheets.as_text(t) for t in T]
        import expense
        slips = {r.get("쪽") for r in self.s["receipts"]} | {p["no"] for p in self.pages if p["lines"] and expense.is_slip(p)}  # receipts have their own sums, see expense.check
        for p in self.pages:
            if p["no"] in slips and p["lines"]:
                parts = expense.slips(p)
                p["parts"] = [[l["id"] for r in rows for l in r] for rows in parts] if len(parts) > 1 else None
                expense.mark(p, lambda i: ix[i][1], lambda l: l.get("by") == "눈")
        self.groups = [g for g in sheets.lists([(p, T) for p, T in found if p["no"] not in slips]) if sum(not r["total"] for r in g["rows"]) >= 2]
        self.s["notes"] = [n for g in self.groups for n in sheets.reckon(g, lambda i: ix[i][1])]
        self.s["tables"] = [dict(head=g["head"], formulas=g["formulas"], rows=[dict(page=r["page"], line=r["line"], total=r["total"], cells=[c["text"] for c in r["cells"]]) for r in g["rows"]]) for g in self.groups]
        self.vocab = {re.sub(r"[^가-힣]", "", w) for p in self.pages for l in p["lines"] for w in l["text"].split()[:-1]} - {""}

    def settle(self, ix):
        """What the whole document says about its single words: spacing, repeated values, rare spellings of frequent names."""
        bare = lambda t: re.sub(r"\s", "", t or "")
        pairs, single = collections.Counter(), collections.Counter()
        for _, l in ix.values():
            w = l["text"].split()
            single.update(w)
            pairs.update((a, b) for a, b in zip(w, w[1:]) if re.fullmatch(r"[가-힣]{2,}", a) and re.fullmatch(r"[가-힣]{2,}", b))
        joined = {a + b: f"{a} {b}" for (a, b), n in pairs.items()}
        count = {a + b: n for (a, b), n in pairs.items()}
        for _, l in ix.values():  # 출하장조명 here, 출하장 조명 elsewhere: the engine drops blanks, it does not invent them
            if l.get("by") is None and any(w in joined and 2 * count[w] >= single[w] for w in l["text"].split()):
                put(l, " ".join(joined[w] if w in joined and 2 * count[w] >= single[w] else w for w in l["text"].split()))
        same = collections.defaultdict(list)
        for _, l in ix.values():
            if len(bare(l["text"])) >= 4 and re.search(r"[가-힣]", l["text"]) and l.get("by") is None:
                same[bare(l["text"])].append(l)
        for t, L in same.items():
            if len(L) > 2:  # 실리콘패킹 and 실리콘 패킹 in one list: the spacing seen more often, or the wider one when both are common
                forms = collections.Counter(l["text"] for l in L)
                best = max((f for f, n in forms.items() if n >= .3 * len(L)), key=lambda f: (f.count(" "), forms[f]), default=None)
                for l in L:
                    if best and l["text"] != best:
                        put(l, best)
            # read the same way again and again while the second engine stumbles differently each time: settled by that.
            # When the second engine keeps saying the same other thing, all of them are open
            votes = collections.Counter(bare(l.get("second")) for l in L)
            rival = max((n for u, n in votes.items() if u != t), default=0)
            if len(L) >= 4 and rival < .25 * len(L):
                for l in L:
                    if re.match("글자를|빠진", l.get("why") or ""):
                        l["why"] = None
            elif len(L) >= 4 and rival >= .3 * len(L):
                say = next(u for u, n in votes.items() if u != t and n == rival)
                for l in L:
                    l["why"] = l.get("why") or f"글자를 다르게 읽음 (다른 자리에서는 {say})"
        # a faint letter in a word that stands clearly elsewhere in the document
        clear = collections.Counter(w for _, l in ix.values() for w in set(re.findall(r"[가-힣]{2,}", l["text"])) if not any(c in w for c, _ in l.get("faint", ())))
        for _, l in ix.values():
            if re.match("덜 또렷한", l.get("why") or ""):
                low = [c for c, _ in l["faint"]]
                if all(clear[w] >= 2 for w in re.findall(r"[가-힣]+", l["text"]) if any(c in w for c in low)):
                    l["why"] = None
        # one 한다은 among eleven 한다온
        units = collections.defaultdict(list)
        for _, l in ix.values():
            t = l["text"]
            if len(t) <= 14 and re.search(r"[가-힣]{2}", t):
                units[bare(t)].append((l, True))
            for w in set(re.findall(r"[가-힣]{3,}", t)) - {bare(t)}:
                units[w].append((l, False))
        often = [(u, len(x)) for u, x in units.items() if len(x) >= 3]
        for u, x in units.items():
            if len(x) > 2 or x[0][0].get("by") == "눈":
                continue
            for v, n in often:
                if len(v) == len(u) and n >= 4 * len(x) and near(u, v, x[0][1]):
                    for l, _ in x:
                        if l.get("rank") != 0 and "?" not in l["text"]:
                            l["why"] = f"비슷한 말이 {n}번 나옴: {v}"
                    break

    def save(self):
        self.s["made"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        tmp = self.work / "result.tmp"
        tmp.write_text(json.dumps(self.s, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, self.file)
        many = len(self.pages) > 1
        names = {p["name"] for p in self.pages}
        text = "\n\n".join((f"[{p['no']}쪽]" + (f" {p['name']}" if len(names) > 1 else "") + "\n" if many else "") + self.text(p) for p in self.pages) + "\n"
        self.keep(self.dir / "원문.md", text.encode())

    def keep(self, path, data):
        """Write a file made from the result. A copy the user changed by hand is not overwritten."""
        path, mine = Path(path), self.s.setdefault("written", {})
        if path.exists() and mine.get(path.name) not in (None, path.stat().st_mtime_ns) and path.read_bytes() != data:
            aside = next(q for i in range(1, 99) if not (q := path.with_name(f"{path.stem} (고친 것 {i}){path.suffix}")).exists())
            path.rename(aside)
            print(f"  직접 고친 {path.name}은 '{aside.name}'으로 남겨 두었습니다.")
        path.write_bytes(data)
        mine[path.name] = path.stat().st_mtime_ns
        self.file.write_text(json.dumps(self.s, ensure_ascii=False, indent=1), encoding="utf-8")


def near(u, v, whole):
    """Two words that differ in one syllable that looks alike (온/은, 솔/솥). whole: the word stands alone in its box."""
    d = [i for i, (a, b) in enumerate(zip(u, v)) if a != b]
    if len(d) != 1 or not all("가" <= c <= "힣" for c in u[d[0]] + v[d[0]]):
        return False
    a, b = u[d[0]], v[d[0]]
    if not whole and d[0] == len(u) - 1 and (a in JOSA or b in JOSA):
        return False  # 금액은, 금액을
    parts = lambda c: ((ord(c) - 0xAC00) // 588, (ord(c) - 0xAC00) // 28 % 21, (ord(c) - 0xAC00) % 28)
    return sum(x == y for x, y in zip(parts(a), parts(b))) >= 2


JOSA = set("은는이가을를의에로와과도만며고서나면니다요지게한할된될인일들적및등간후전중때것수")


# ── read ─────────────────────────────────────────────────────────────────────────────────────────────────
def natural(x):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", x.name)]


def content(f):
    """What the file holds, not what it is called: another 영수증.jpg is another file."""
    h = hashlib.sha1()
    with open(f, "rb") as x:
        while b := x.read(1 << 20):
            h.update(b)
    return h.hexdigest()[:16]


def folder(files, ids):
    """The folder of this request: one that already holds the same files (an interrupted or repeated run), else a new one."""
    base = Path("/workspace/out/ocr" if os.access("/workspace", os.W_OK) else "out/ocr")
    for j in sorted(base.glob("*/.work/files.json"), key=os.path.getmtime, reverse=True):
        try:
            if [x["id"] for x in json.loads(j.read_text(encoding="utf-8"))][:len(ids)] == ids:
                return j.parents[1]
        except (ValueError, TypeError, KeyError):
            continue
    name = re.sub(r'[\\/:*?"<>|]', "_", files[0].stem) + (f" 외 {len(files) - 1}개" if len(files) > 1 else "")
    d = base / f"{datetime.date.today()}_{name}"
    return next(q for i in range(1, 999) if not (q := d if i == 1 else Path(f"{d}_{i}")).exists())


def opened(f, R, password):
    """A PDF that poppler can read: as it is, unlocked, or repaired. -> (path, page sizes, remark)"""
    try:
        return f, reading.pdf_info(f), ""
    except ValueError as e:
        why = str(e)
    out = R.work / "원본" / f"{Path(f).stem}-열림.pdf"
    if "password" in why.lower():
        if password is None:
            raise ValueError(f"{R.names[f]}: 암호가 걸린 PDF입니다. 사용자에게 암호를 물어 --password 암호 를 붙여 다시 읽습니다.")
        r = subprocess.run(["qpdf", f"--password={password}", "--decrypt", f, str(out)], capture_output=True, text=True)
        if r.returncode not in (0, 3):
            raise ValueError(f"{R.names[f]}: 암호가 맞지 않습니다.")
        return str(out), reading.pdf_info(out), ""
    for cmd in (["qpdf", f, str(out)], ["gs", "-q", "-dBATCH", "-dNOPAUSE", "-sDEVICE=pdfwrite", f"-sOutputFile={out}", f]):
        subprocess.run(cmd, capture_output=True)
        try:
            return str(out), reading.pdf_info(out), "끝이 잘렸거나 손상된 PDF라 복구해 읽었습니다. 빠진 쪽이 있을 수 있으니 원본의 쪽수를 확인합니다."
        except ValueError:
            pass
    raise ValueError(f"{R.names[f]}: PDF가 손상되어 열 수 없습니다. 파일을 다시 받아야 합니다.")


def read(a):
    given = [Path(f) for f in a.files]
    files = [x for f in given for x in (sorted((x for x in f.iterdir() if x.suffix.lower() in IMAGES | {".pdf"}), key=natural) if f.is_dir() else [f])]
    for f in [f for f in files if not f.is_file()]:
        print(f"없는 파일: {f}")
    files = [f for f in files if f.is_file()]
    if not files:
        sys.exit("읽을 파일이 없습니다.")
    ids = [content(f) for f in files]
    out = Path(a.out) if a.out else folder(files, ids)
    R = Result(out)
    out = R.dir
    for d in ("쪽그림", ".work/pages", ".work/원본"):
        (out / d).mkdir(parents=True, exist_ok=True)
    seen = R.work / "files.json"
    known = json.loads(seen.read_text(encoding="utf-8")) if seen.exists() else []
    took, R.names, order = {x["id"]: x for x in known}, {}, []
    for f, i in zip(files, ids):
        if i in order:
            print(f"같은 파일이 두 번 있어 한 번만 읽습니다: {f.name}")
            continue
        order.append(i)
        if i not in took:
            copy = R.work / "원본" / i / f.name  # the result stays whole when the original is moved or replaced
            copy.parent.mkdir(exist_ok=True)
            shutil.copyfile(f, copy)
            known.append(dict(id=i, name=f.name, file=f"{i}/{f.name}"))
            took[i] = known[-1]
        elif took[i]["name"] != f.name:
            print(f"{f.name}: 이미 읽은 {took[i]['name']}과 내용이 같은 파일입니다.")
    seen.write_text(json.dumps(known, ensure_ascii=False, indent=1), encoding="utf-8")
    R.s["title"] = R.s["title"] or (given[0].name if given[0].is_dir() else files[0].stem + (f" 외 {len(files) - 1}개" if len(files) > 1 else ""))
    only, numbers = reading.numbers(a.pages), R.work / "numbers.json"  # (file, page) -> page number, fixed at first sight
    no = {tuple(k): v for k, v in json.loads(numbers.read_text(encoding="utf-8"))} if numbers.exists() else {}
    jobs, remarks = [], []
    for i in order:
        f = str((R.work / "원본" / took[i]["file"]).resolve())
        R.names[f] = took[i]["name"]
        g, sizes = f, {0: None}
        if b"%PDF" in open(f, "rb").read(1024):
            try:
                g, sizes, note = opened(f, R, a.password)
                remarks += [f"{took[i]['name']}: {note}"] if note else []
            except ValueError as e:
                remarks.append(str(e))
                continue
        parts = [(g, n, s) for n, s in sizes.items() if not (only and n and n not in only)]
        if Path(f).suffix.lower() in (".tif", ".tiff") and (m := cv2.imreadmulti(f)[1]) and len(m) > 1:  # fax and scanner files
            parts = []
            for n, im in enumerate(m, 1):
                g = str((R.work / "원본" / f"{i}-{n:03d}.png").resolve())
                if not os.path.exists(g):
                    cv2.imwrite(g, im)
                parts += [] if only and n not in only else [(g, -n, None)]
        for g, n, s in parts:
            k = no.setdefault((i, n), n if len(order) == 1 and n > 0 and not {x for x, _ in no} - {i} else max(no.values(), default=0) + 1)
            jobs.append((g, max(n, 0), k, s, str(R.work)))
    numbers.write_text(json.dumps([[list(k), v] for k, v in no.items()]), encoding="utf-8")
    have = {p["no"]: p for p in R.pages}
    raw = lambda k: R.work / "pages" / f"{k:03d}.json"

    def fine(k):
        try:
            return "error" not in json.loads(raw(k).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
    todo = [j for j in jobs if not (j[2] in have and "error" not in have[j[2]]) and not fine(j[2])]
    print(f"결과 폴더: {out}", flush=True)
    for r in remarks:
        print(r, flush=True)
    if len(jobs) > len(todo):
        print(f"이미 읽은 {len(jobs) - len(todo)}쪽은 다시 읽지 않습니다.", flush=True)
    if todo:
        par, t = min(reading.capacity(), len(todo)), time.time()
        if reading.tesseract() is None:
            print("참고: 대조 엔진(Tesseract)이 없어 글자는 하나로만 읽습니다. bash setup.sh를 다시 실행하면 설치합니다.", flush=True)
        reading.fetch()  # once, before the workers start
        with ProcessPoolExecutor(par, initializer=reading.init, initargs=(2 if par == 1 else 1,)) as ex:
            for i, f in enumerate(as_completed([ex.submit(reading.page, j) for j in todo]), 1):
                f.result()
                if len(todo) > 5 and (i % 5 == 0 or i == len(todo)):
                    print(f"{i}/{len(todo)}쪽 ({time.time() - t:.0f}초)", flush=True)
    name = {str((R.work / "원본" / x["file"]).resolve()): x["name"] for x in known}
    for j in jobs:
        if j[2] in have and "error" not in have[j[2]] or not raw(j[2]).exists():
            continue
        d = json.loads(raw(j[2]).read_text(encoding="utf-8"))
        i = next(x for (x, n), k in no.items() if k == j[2])
        d["name"] = took[i]["name"]
        d["source"] = str(Path(j[0]).relative_to(out))
        have[j[2]] = d
    for k in [k for k, d in have.items() if d.get("error") and not d["page"]]:  # a file that is no picture; a broken page inside a PDF stays and is named
        print(f"읽지 못한 파일: {have[k]['name']} (그림이나 PDF가 아니거나 손상됨)")
        del have[k]
    R.s["pages"] = [have[k] for k in sorted(have)]
    R.need()
    R.refresh()
    R.save()
    look(R)
    if todo and R.s["outputs"]:
        remake(R)
    tell(R)


def tell(R):
    """What happened, in words that can go into the message to the user."""
    c = tally(R)
    say = [("agree", "따로 읽은 결과가 같음"), ("loose", "글자 하나쯤 다르게 읽혔으나 목록에 올리지 않음"), ("single", "한 번만 읽음(대조 안 됨)"), ("sum", "합계·계산으로 확인"), ("eye", "눈으로 확인"), ("same", "같은 값을 다른 자리에서 눈으로 확인"), ("open", "확인할 곳")]
    print(f"{len(R.pages)}쪽, {sum(c.values())}줄(칸): " + ", ".join(f"{t} {c[k]}" for k, t in say if c[k] or k in ("agree", "eye", "open")))
    for p in R.pages:
        if p.get("error"):
            print(f"  {p['no']}쪽 실패: {p['error']}")
        elif p.get("note") and len(R.pages) <= 12:
            print(f"  {p['no']}쪽: {p['note']}")
        if not p["lines"] and not p.get("text") and not p.get("error"):
            print(f"  {p['no']}쪽: 글자를 찾지 못함(빈 쪽이거나 그림뿐)")
    for g in R.groups:
        n = sum(not r["total"] for r in g["rows"])
        if n >= 4:
            print(f"  표: {' | '.join(g['head'])[:90]} ({n}행)" + (f", 성립하는 계산: {'; '.join(g['formulas'][:3])}" if g["formulas"] else ""))
    good, bad = [n for n in R.s["notes"] if "같음" in n], [n for n in R.s["notes"] if "같음" not in n]
    if good:
        print(f"  적힌 합계 {len(good)}개가 더한 값과 같음")
    for n in bad[:60]:
        print("  " + n)
    if len(bad) > 60:
        print(f"  그 밖에 맞지 않는 계산 {len(bad) - 60}개: 읽기결과.json의 notes")


def tally(R):
    """How each line was checked."""
    by = {"눈": "eye", "같은 값": "same", "검산": "sum"}
    return collections.Counter("open" if l.get("why") else by.get(l.get("by")) or ("single" if l.get("second") is None else "agree" if agreed(l) else "loose") for p in R.pages for l in p["lines"])


# ── places to look at ────────────────────────────────────────────────────────────────────────────────────
def other(l):
    """The other reading of a line, or "" when there is none that differs."""
    if l.get("apart"):
        t = l["text"]
        for mine, said in l["apart"]:
            t = t.replace(mine, said, 1) if mine in t else said
        return t if t != l["text"] else " / ".join(s for _, s in l["apart"])
    t = re.sub(r"(?<=[가-힣]) (?=[가-힣])", "", l.get("second") or "")
    return "" if re.sub(r"\s", "", t) == re.sub(r"\s", "", l["text"]) else t


def pen(size):
    from PIL import ImageFont
    for f in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", *glob.glob("/usr/share/fonts/**/NotoSansCJK*.ttc", recursive=True), *glob.glob("/usr/share/fonts/**/Nanum*.ttf", recursive=True)):
        if os.path.exists(f):
            return ImageFont.truetype(f, size, index=1 if f.endswith(".ttc") else 0)
    return ImageFont.load_default(size)


def look(R, width=1500, tall=1500):
    """Contact sheets of the open places for the agent: each crop with what was read and the other reading right under it."""
    from PIL import Image, ImageDraw
    for f in glob.glob(f"{R.work}/check*"):
        os.remove(f)
    groups = collections.OrderedDict()  # the same reading in several places is one question
    for p, l in R.open():
        groups.setdefault((re.sub(r"\s", "", l["text"]) if len(l["text"]) > 3 and "?" not in l["text"] and l.get("rank") != 0 else l["id"]), []).append((p, l))
    if not groups:
        return
    note = [" | ".join(filter(None, (g[0][1]["id"], g[0][1]["text"], other(g[0][1]) and "다른 읽기: " + other(g[0][1]), g[0][1]["why"], len(g) > 1 and f"같은 값 {len(g)}곳: {' '.join(x['id'] for _, x in g[1:9])}{' …' if len(g) > 9 else ''} ('{g[0][1]['id']}==새 값'으로 한꺼번에)"))) for g in groups.values()]
    (R.work / "check.txt").write_text("\n".join(note) + "\n", encoding="utf-8")
    big, small, pics, tiles = pen(21), pen(15), {}, []
    for g in groups.values():
        p, l = g[0]
        im = pics.setdefault(p["no"], R.image(p)) if len(pics) < 40 else R.image(p)
        c = cut(im, np.float32(l["box"]), .25)[0]
        s = min(48 / c.shape[0], 5)
        c = cv2.resize(c, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
        rows = [c[:, i:i + width - 20] for i in range(0, max(1, c.shape[1] - 20), width - 20)]
        why = l["why"].split(" (")[0] if l.get("rank") != 0 else l["why"]
        top = f"{l['id']}  {plain(why)}" + (f"  ×{len(g)}" if len(g) > 1 else "")
        read, alt = "읽음  " + l["text"], "다른 읽기  " + other(l) if other(l) else ""
        one = big.getlength(read) + 24 + big.getlength(alt) < max(rows[0].shape[1], 360)
        lines = [[(read, (0, 70, 170)), (alt, (120, 120, 120))]] if one else [[(read, (0, 70, 170))], [(alt, (120, 120, 120))]] if alt else [[(read, (0, 70, 170))]]
        w = int(min(width, max(rows[0].shape[1] + 20, small.getlength(top) + 20, *(sum(big.getlength(t) + 24 for t, _ in x) for x in lines))))
        t = Image.new("RGB", (w, 22 + sum(r.shape[0] + 2 for r in rows) + 29 * len(lines) + 12), "white")
        d = ImageDraw.Draw(t)
        d.text((4, 1), top, font=small, fill=(180, 30, 30))
        y = 22
        for r in rows:
            t.paste(Image.fromarray(cv2.cvtColor(r, cv2.COLOR_BGR2RGB)), (4, y))
            y += r.shape[0] + 2
        for x in lines:
            at = 4
            for text, colour in x:
                d.text((at, y), text, font=big, fill=colour)
                at += big.getlength(text) + 24
            y += 29
        d.line([(0, t.height - 3), (w, t.height - 3)], fill=(215, 215, 215))
        tiles.append(t)
    names, sheet, x, y, row = [], Image.new("RGB", (width, tall), "white"), 0, 0, 0

    def done():
        names.append(f"{R.work}/check-{len(names) + 1}.jpg")
        sheet.crop((0, 0, width, max(y + row, 40))).save(names[-1], quality=85)
    for t in tiles:
        if x and x + t.width > width:
            x, y, row = 0, y + row, 0
        if y and y + t.height > tall:
            done()
            sheet, x, y, row = Image.new("RGB", (width, tall), "white"), 0, 0, 0
        sheet.paste(t, (x, y))
        x, row = x + t.width + 14, max(row, t.height)
    done()
    print(f"다시 볼 곳 {len(groups)}군데(그림마다 읽은 값이 적혀 있음): {', '.join(names)}")


def lines(a):
    """Numbers and readings of the lines: of a page, one line, or every line with these words."""
    R = Result(a.dir).need()
    w = " ".join(a.what)
    flat = lambda t: re.sub(r"[\s,]", "", t or "").casefold()
    for p in R.pages:
        for l in p["lines"]:
            if not w or w == str(p["no"]) or w == l["id"] or not re.fullmatch(r"\d+(-\d+)?", w) and flat(w) in flat(l["text"] + "|" + (l.get("second") or "")) or re.fullmatch(r"\d{4,}", w) and w in flat(l["text"]):
                print(f"{l['id']} | {l['text']}" + (f" | 다른 읽기: {other(l)}" if other(l) else "") + (f" | {l['why']}" if l.get("why") else f" | {l['by']}" if l.get("by") else ""))


def scene(R, p, l):
    """The place with its surroundings, the doubtful words framed: (JPEG, where across the picture they stand 0..1)."""
    im, b = R.image(p).copy(), box(l)
    h = max(12, min(np.linalg.norm(np.float32(l["box"][3]) - np.float32(l["box"][0])), 90))
    x0, x1 = max(0, b[0] - 9 * h), min(im.shape[1], b[2] + 9 * h)
    if x1 - x0 < 22 * h:
        x0, x1 = max(0, b[0] - 14 * h), min(im.shape[1], b[2] + 14 * h)
    y0, y1 = max(0, b[1] - 1.1 * h), min(im.shape[0], b[3] + 1.1 * h)
    cv2.rectangle(im, (int(b[0] - .15 * h), int(b[1] - .1 * h)), (int(b[2] + .15 * h), int(b[3] + .1 * h)), (40, 40, 210), max(2, int(h / 14)))
    c = im[int(y0):int(y1), int(x0):int(x1)]
    s = min(34 / h, 1000 / c.shape[1])
    return cv2.imencode(".jpg", cv2.resize(c, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC), [cv2.IMWRITE_JPEG_QUALITY, 82])[1].tobytes(), ((b[0] + b[2]) / 2 - x0) / (x1 - x0)


def shown(text):
    return "(못 읽음)" if text == "[?]" else text.replace("[?]", "(못 읽음)")


def plain(why):
    return re.sub("다르게 읽음", "두 번 읽은 것이 서로 다름", why)


def review(R):
    """확인할 곳.html: what the agent could not settle, for the user. Numbers stay the same until all are answered."""
    path, D = R.dir / "확인할 곳.html", R.open()
    if not D:
        path.unlink(missing_ok=True)
        R.s["asked"] = {}
        return 0
    asked = {v: int(k) for k, v in R.s["asked"].items()}
    for _, l in D:
        asked.setdefault(l["id"], max(asked.values(), default=0) + 1)
    R.s["asked"] = {str(n): i for i, n in sorted(asked.items(), key=lambda x: x[1])}
    e, rows, many = html.escape, [], len({q["name"] for q in R.pages}) > 1
    for p, l in sorted(D, key=lambda x: asked[x[1]["id"]]):
        img, at = scene(R, p, l)
        n = asked[l["id"]]
        rows.append(f"""<section><b class=n>{n}</b><div><div class=pic data-at="{at:.3f}"><img src="data:image/jpeg;base64,{base64.b64encode(img).decode()}" alt=""></div>
<dl><dt>읽은 값</dt><dd class=v>{e(shown(l['text']))}</dd>{f'<dt>다른 후보</dt><dd>{e(other(l))}</dd>' if other(l) else ''}
<dt>까닭</dt><dd>{e(plain(l['why']))}</dd><dt>자리</dt><dd>{p['no']}쪽{' · ' + e(p['name']) if many else ''}</dd></dl></div>
<label class=a>맞는 값<input data-n="{n}" placeholder="맞으면 비워 두세요"></label></section>""")
    notes = [n for n in R.s["notes"] if "다름" in n or "않음" in n]
    page = f"""<!doctype html><html lang=ko><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>확인할 곳 - {e(R.s['title'])}</title><style>
@page{{size:A4;margin:14mm}}*{{box-sizing:border-box}}body{{margin:0 auto;max-width:980px;padding:28px 24px 90px;font:15px/1.55 'Malgun Gothic','맑은 고딕','Apple SD Gothic Neo','Noto Sans CJK KR',sans-serif;color:#1b1f24;word-break:keep-all}}
h1{{font-size:25px;margin:0 0 4px}}.sub{{color:#59626e;margin:0 0 18px}}.sum{{border-top:2px solid #1b1f24;border-bottom:1px solid #1b1f24;padding:10px 2px;margin:0 0 6px}}
section{{display:grid;grid-template-columns:44px minmax(0,1fr) 190px;gap:0 16px;padding:18px 0;border-bottom:1px solid #d5d9de;break-inside:avoid}}.n{{font-size:24px;line-height:1.2;color:#b3261e}}
.pic{{overflow-x:auto;border:1px solid #d5d9de}}img{{display:block;max-width:100%}}dl{{display:grid;grid-template-columns:72px 1fr;gap:3px 10px;margin:10px 0 0}}dt{{color:#59626e}}dd{{margin:0;overflow-wrap:anywhere}}.v{{font-weight:700;font-size:17px}}
.a{{color:#59626e;font-size:13px}}input{{display:block;width:100%;margin-top:4px;padding:12px 10px;border:1px solid #8b949e;border-radius:0;font:16px/1.3 inherit;color:#1b1f24}}
.send{{position:fixed;left:0;right:0;bottom:0;background:#fff;border-top:1px solid #1b1f24;padding:10px 24px;display:flex;gap:14px;align-items:center;justify-content:center}}button{{font:600 16px/1 inherit;padding:13px 20px;border:0;background:#1b1f24;color:#fff}}
@media(max-width:640px){{body{{padding:20px 14px 90px}}section{{grid-template-columns:30px minmax(0,1fr)}}.a{{grid-column:1/-1;margin-top:12px}}img{{max-width:none;height:120px}}dl{{grid-template-columns:64px 1fr}}}}
@media print{{body{{padding:0;max-width:none;font-size:10.5pt}}section{{padding:10px 0}}.send{{display:none}}input{{height:44px}}input::placeholder{{color:transparent}}}}</style>
<h1>확인할 곳 {len(D)}군데</h1><p class=sub>{e(R.s['title'])} · {len(R.pages)}쪽 가운데 사람이 원본을 보고 정해야 하는 자리입니다. 급한 것부터 적었습니다.</p>
<p class=sum>고칠 곳에만 맞는 값을 적고 아래 단추로 복사해 대화방에 붙여 넣으시면 모든 파일에 한꺼번에 반영합니다. “{min(asked[l['id']] for _, l in D)}번은 8,300”처럼 말로 알려 주셔도 됩니다.{'<br>' + '<br>'.join(e(n) for n in notes) if notes else ''}</p>
{''.join(rows)}<div class=send><span id=c>적은 답 0개</span><button>답 복사하기</button></div>
<script>const I=[...document.querySelectorAll('input')],K='ocr-'+document.title,S=(()=>{{try{{return JSON.parse(localStorage[K]||'{{}}')}}catch(e){{return {{}}}}}})();
const T=()=>I.filter(i=>i.value.trim()).map(i=>i.dataset.n+'번='+i.value.trim()).join('\\n'),U=()=>{{document.getElementById('c').textContent='적은 답 '+I.filter(i=>i.value.trim()).length+'개';try{{localStorage[K]=JSON.stringify(Object.fromEntries(I.map(i=>[i.dataset.n,i.value])))}}catch(e){{}}}};
I.forEach(i=>{{i.value=S[i.dataset.n]||'';i.oninput=U}});U();
document.querySelector('button').onclick=async b=>{{const t=T()||'모두 맞음';try{{await navigator.clipboard.writeText(t)}}catch(e){{const x=document.createElement('textarea');x.value=t;document.body.append(x);x.select();document.execCommand('copy');x.remove()}}b.target.textContent='복사했습니다'}};
document.querySelectorAll('.pic').forEach(p=>{{const f=()=>p.scrollLeft=p.dataset.at*p.scrollWidth-p.clientWidth/2;p.firstChild.complete?f():p.firstChild.onload=f}});</script></html>"""
    R.keep(path, page.encode())
    return len(D)


# ── corrections ──────────────────────────────────────────────────────────────────────────────────────────
def put(l, new):
    """New text for a line; the words keep their places."""
    old, new = l["words"], new.split()
    if not new:
        l["words"] = []
    elif len(new) == len(old):
        l["words"] = [[t, u, v] for t, (_, u, v) in zip(new, old)]
    else:
        u, v = (old[0][1], old[-1][2]) if old else (0, 1)
        n, at = sum(map(len, new)) + .4 * (len(new) - 1), 0
        l["words"] = []
        for t in new:
            l["words"].append([t, round(u + (v - u) * at / n, 4), round(u + (v - u) * (at + len(t)) / n, 4)])
            at += len(t) + .4
    l["text"] = " ".join(new)


def in_body(p, old, new):
    """The same change in a text the agent wrote itself (`text`)."""
    if p.get("body") is None or old == new:
        return True
    flat = lambda t: r"\s*".join(map(re.escape, re.sub(r"\s", "", t)))
    a, b = old.split(), new.split()
    m = re.search(flat(old), p["body"])
    if m:
        part = m[0]
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, False).get_opcodes():
            if op != "equal":
                part = re.sub(flat("".join(a[i1:i2])), lambda _: " ".join(b[j1:j2]), part, count=1) if i2 > i1 else part
        p["body"] = p["body"][:m.start()] + part + p["body"][m.end():]
        return True
    pieces = [(" ".join(a[i1:i2]), " ".join(b[j1:j2])) for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, False).get_opcodes() if op != "equal"]
    if pieces and all(x and len(re.findall(flat(x), p["body"])) == 1 for x, _ in pieces):
        for x, y in pieces:
            p["body"] = re.sub(flat(x), lambda _: y, p["body"])
        return True
    return " ".join(b) in p["body"]


def same_number(a, b):
    x, y = (re.sub(r"[^\d.-]", "", str(v)) for v in (a, b))
    return x == y and x != ""


def in_receipts(R, no, old, new):
    """The same change in the receipts of that page, when exactly one field holds the old value."""
    hits = []
    pairs = [(a, b) for a, b in zip(re.findall(r"\S+", old), re.findall(r"\S+", new)) if a != b] if len(old.split()) == len(new.split()) else [(old, new)]
    for r in R.s["receipts"]:
        if r.get("쪽") == no:
            for d in (r, *(r.get("항목") or [])):
                for k, v in d.items():
                    for a, b in pairs:
                        if k not in ("쪽", "항목") and v not in (None, "") and (same_number(v, a) if isinstance(v, (int, float)) else str(v) == a or a in str(v) and len(a) >= 4):
                            hits.append((d, k, a, b))
    fields = {(k, a) for _, k, a, _ in hits}
    if hits and (len(hits) == 1 or len(fields) == len(hits)):
        for d, k, a, b in hits:
            d[k] = number(b) if isinstance(d[k], (int, float)) else str(d[k]).replace(a, b)
            print(f"  영수증 {R.s['receipts'].index(d) + 1 if d in R.s['receipts'] else ''} {k}도 {b}로 바꿈")


def number(t):
    from table_to_docx import num
    v = num(str(t).strip("₩\\ "))
    return int(v) if v is not None and v == int(v) else v if v is not None else t


def undo(a):
    R = Result(a.dir).need()
    old = sorted((R.work / "이전").glob("*.json"))
    if not old:
        print("되돌릴 것이 없습니다.")
        return
    written = R.s.get("written", {})
    shutil.move(str(old[-1]), R.file)
    R.load()
    R.s["written"] = written  # the files on disk are still ours to replace
    if R.s["receipts"]:
        (R.dir / "영수증.json").write_text(json.dumps(R.s["receipts"], ensure_ascii=False, indent=1), encoding="utf-8")
    R.refresh()
    R.save()
    print("마지막 고침을 되돌렸습니다.")
    remake(R)
    look(R)
    tell(R)


def fix(a):
    R = Result(a.dir).need()
    R.keep_history()
    ix, now = R.index(), datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    args = [x.strip() for c in a.changes for x in c.split("\n") if x.strip()]  # the review sheet copies one answer per line
    if "모두 맞음" in args:
        args = [c for c in args if c != "모두 맞음"] + [f"{l['id']}=ok" for _, l in R.open() if l["text"] != "[?]"]
    if a.file:
        d = json.loads(Path(a.file).read_text(encoding="utf-8"))
        args += [f"{k}={v}" for k, v in d.items()] if isinstance(d, dict) else d
    rest = None
    done = set()

    def log(where, old, new):
        R.s["fixes"].append(dict(where=where, old=old, new=new, when=now))
        print(f"  {where}: {old} → {new}" if old != new else f"  {where}: {old} (맞음)")

    for c in args:
        m = re.match(r"\s*(?:영수증\s*(\d+)\s*\.\s*(?:항목\s*(\d+)\s*\.\s*)?([^=]+?)|(\d+)\s*번|(\d+-\d+)|(나머지)|(\d+)@([\d.,]+))\s*(=|:)\s*(.*)$", c, re.S)
        if not m:
            print(f"  알아듣지 못함: {c}")
            continue
        rec, item, field, n, i, others, page, area, sign, val = m.groups()
        if others:
            rest = val
            continue
        if rec:
            try:
                d = R.s["receipts"][int(rec) - 1]
                d = d["항목"][int(item) - 1] if item else d
            except (IndexError, KeyError):
                print(f"  {c}: 그런 영수증이 없습니다")
                continue
            old, new = d.get(field), val.strip() in ("예", "포함", "네", "true", "True", "o", "O", "ok") if field == "포함" else number(val) if isinstance(d.get(field), (int, float)) or field in ("합계", "공급가액", "부가세", "면세", "금액", "수량", "단가") else val
            d[field] = new
            if old not in (None, "") and str(old) != str(new):  # the page text follows
                p = R.s["receipts"][int(rec) - 1].get("쪽")
                L = [(q, l) for q, l in ix.values() if q["no"] == p and any(same_number(w, old) if isinstance(old, (int, float)) else str(old) in l["text"] for w in l["text"].split())]
                if len(L) > 1:  # the same amount as an item and as the total: the one in the row that names the field
                    named = [r for q in R.pages if q["no"] == p for r in reading.rows_of(q["lines"]) if re.sub(r"\s", "", field)[:2] in re.sub(r"\s", "", " ".join(l["text"] for l in r))]
                    L = [(q, l) for q, l in L if any(l is x for r in named for x in r)]
                if len(L) == 1:
                    q, l = L[0]
                    was = l["text"]
                    shown = f"{new:,}" if isinstance(new, (int, float)) else str(new)
                    put(l, " ".join(shown if same_number(w, old) else w for w in was.split()) if isinstance(old, (int, float)) else was.replace(str(old), str(new)))
                    l.setdefault("first", was)
                    l["by"], l["why"] = "눈", None
                    in_body(q, was, l["text"])
            log(f"영수증 {rec} {field}", str(old), str(new))
            continue
        if page:  # something no engine saw: page@x0,y0,x1,y1=text
            p = next((p for p in R.pages if p["no"] == int(page)), None)
            x0, y0, x1, y1 = map(float, area.split(","))
            k = 1 + max((int(l["id"].split("-")[1]) for l in p["lines"]), default=0)
            l = dict(id=f"{page}-{k}", box=[[x0, y0], [x1, y0], [x1, y1], [x0, y1]], text="", words=[["", 0, 1]], score=1, second=None, why=None, by="눈", first="")
            put(l, val)
            p["lines"].append(l)
            p["lines"] = [l for b in reading.blocks(p["lines"]) for r in reading.rows_of(b) for l in r]
            log(l["id"], "", val)
            continue
        i = i or R.s["asked"].get(n)
        if i not in ix:
            print(f"  {c}: 그런 자리가 없습니다")
            continue
        p, l = ix[i]
        old = l["text"]
        done.add(i)
        if val.strip() in ("ok", "OK", "맞음"):
            l["by"], l["why"] = "눈", None
            l.pop("rank", None)
            log(i, old, old)
            continue
        if val.strip() == "?":
            l["why"], l["unread"] = (l.get("why") or "글자를 알아볼 수 없음"), True
            print(f"  {i}: 확인할 곳에 남김")
            continue
        new = val.strip()
        everywhere = new.startswith("=")  # '1-30==체인 스프로킷': every place that was read the same way
        if everywhere:
            new = new[1:].strip()
            if new in ("ok", "OK", "맞음"):
                new = old
            alike = [(q, x) for j, (q, x) in ix.items() if j != i and re.sub(r"\s", "", x["text"]) == re.sub(r"\s", "", old)]
            for q, x in alike:
                was = x["text"]
                x.setdefault("first", was)
                put(x, new)
                x["by"], x["why"] = "눈", None
                in_body(q, was, new)
            print(f"  같게 읽은 {len(alike)}군데도 함께 바꿈")
        if sign == ":" and ">" in val:
            x, y = (t.strip() for t in val.split(">", 1))
            if x not in old:
                print(f"  {i}: '{old}'에 '{x}'이 없습니다")
                continue
            new = old.replace(x, y, 1)
        elif n and " " in old and " " not in new and re.search(r"\d", new):  # "3번은 8,300" inside a longer line: the number most like it
            near = max((w for w in old.split() if re.search(r"\d", w)), key=lambda w: difflib.SequenceMatcher(None, w, new).ratio(), default=None)
            new = old.replace(near, new, 1) if near else new
        l.setdefault("first", old)
        put(l, new)
        l["by"], l["why"] = "눈", None
        l.pop("rank", None), l.pop("unread", None)
        if not in_body(p, old, l["text"]):
            print(f"  {i}: 직접 쓴 본문에서 '{old}'을 찾지 못했습니다. 원문을 고쳐 text로 다시 넣으세요.")
        in_receipts(R, p["no"], old, l["text"])
        log(i + (f" 외 {len(alike)}곳" if everywhere and alike else ""), old, l["text"])
    if rest is not None and rest.strip() in ("ok", "OK", "맞음"):
        n, looked = 0, set()
        for i, (p, l) in ix.items():
            if l.get("why") and i not in done and not l.get("unread") and "[?]" not in l["text"]:
                t = re.sub(r"\s", "", l["text"])
                l["why"], l["by"] = None, "눈" if t not in looked or len(t) <= 3 else "같은 값"  # one crop stood for all of them
                looked.add(t)
                l.pop("rank", None)
                n += 1
        print(f"  나머지 {n}군데: 읽은 값이 맞음")
    if R.s["receipts"]:
        (R.dir / "영수증.json").write_text(json.dumps(R.s["receipts"], ensure_ascii=False, indent=1), encoding="utf-8")
    R.refresh()
    R.save()
    remake(R)
    look(R)
    tell(R)


def take_text(a):
    R = Result(a.dir).need()
    R.keep_history()
    import searchpdf
    full = Path(a.mine).read_text(encoding="utf-8").strip()
    parts = {int(n): t.strip() for n, t in re.findall(r"^\[(\d+)쪽\][^\n]*\n(.*?)(?=^\[\d+쪽\]|\Z)", full, re.M | re.S)} or {R.pages[0]["no"]: full}
    for p in R.pages:
        if p["no"] not in parts:
            continue
        p["body"] = parts[p["no"]]
        for l, (_, words) in zip(p["lines"], searchpdf.corrected(p, p["body"], strict=True)):  # my words on the engine's places
            if not words:
                l["why"] = l.get("why") or "직접 읽은 글에 이 자리가 없음"
                continue
            new = " ".join(w[0] for w in words)
            if re.sub(r"\s", "", new) == re.sub(r"\s", "", l["text"]):  # nothing new: how sure the line is stays as it was
                l["text"], l["words"] = new, [list(w) for w in words]
                continue
            l.setdefault("first", l["text"])
            R.s["fixes"].append(dict(where=l["id"], old=l["text"], new=new, when=datetime.datetime.now().strftime("%Y-%m-%d %H:%M")))
            l["text"], l["words"], l["by"], l["why"] = new, [list(w) for w in words], "눈", None
            l.pop("rank", None)
    R.refresh()
    R.save()
    remake(R)
    look(R)
    tell(R)


# ── compare my reading ───────────────────────────────────────────────────────────────────────────────────
def number_keys(t):
    """Every number as digits only; dates zero-padded, so 2026. 1. 5. and 2026-01-05 and 2026년 1월 5일 are the same."""
    t = re.sub(r"(\d{4})\s?[년.\-/]\s?(\d{1,2})\s?[월.\-/]\s?(\d{1,2})(?!\d)\s?일?", lambda m: f" {m[1]}{int(m[2]):02d}{int(m[3]):02d} ", t)
    out = collections.OrderedDict()
    for m in re.finditer(r"\d(?:[\d,.:/*\-]*[\d*])?", t):
        k = re.sub(r"\D", "", re.sub(r"\.0+$", "", m[0]))
        if len(k) > 1:
            out.setdefault(k, m[0])
    return out


def compare(a):
    R = Result(a.dir).need()
    only = reading.numbers(a.pages)
    P = [p for p in R.pages if not only or p["no"] in only]
    raw = Path(a.mine).read_text(encoding="utf-8")
    try:  # a JSON file: its values, without the keys and page numbers
        walk = lambda v: [y for k, x in (v.items() if isinstance(v, dict) else enumerate(v)) if k != "쪽" for y in walk(x)] if isinstance(v, (dict, list)) else [str(v)] if v not in (None, "", True, False) else []
        mine = "\n".join(walk(json.loads(raw)))
    except ValueError:
        mine = re.sub(r"^\[\d+쪽\].*$", "", raw, flags=re.M)
    A = "\n".join(p.get("text") or "\n".join(l.get("first", l["text"]) for l in p["lines"]) for p in P)
    B = "\n".join(l.get("second") or "" for p in P for l in p["lines"])
    ka, kb, km = number_keys(A), number_keys(B), number_keys(mine)
    seen = lambda k, K: k in K or len(k) >= 5 and k in "|".join(K)
    where = lambda s: next((l["id"] for p in P for l in p["lines"] if s and s in (l["text"] + "|" + (l.get("second") or ""))), "")
    odd = [(v, [w for w in ka.values() if difflib.SequenceMatcher(None, k, re.sub(r"\D", "", w)).ratio() > .7][:2]) for k, v in km.items() if not seen(k, ka) and not seen(k, kb)]
    lost = [v for k, v in ka.items() if seen(k, kb) and len(k) > 2 and not seen(k, km)]
    flat = re.sub(r"\s", "", A) + "|" + re.sub(r"\s", "", B)
    words = [w for w in dict.fromkeys(re.findall(r"[가-힣]{2,}|[A-Za-z][A-Za-z0-9@._-]{2,}", mine)) if w.lower() not in flat.lower()]
    print(f"내가 읽은 숫자 {len(km)}개 가운데 {len(km) - len(odd)}개를 엔진도 봤습니다.")
    if odd:
        print("엔진이 보지 못한 숫자(확대해 다시 읽는다. 계산해 넣은 값이면 그대로 둔다):")
        for v, near in odd:
            print(f"  {v}" + (f"   비슷한 값: {', '.join(f'{n} ({where(n)})' for n in near)}" if near else ""))
    if lost:
        print("두 엔진이 모두 봤는데 내 결과에 없는 숫자: " + ", ".join(f"{v}({where(v)})" for v in lost[:40]))
    pool = sorted(set(re.findall(r"[가-힣]{2,}|[A-Za-z][A-Za-z0-9@._-]{2,}", A + " " + B)), key=len)
    near = [(w, difflib.get_close_matches(w, pool, 1, .5)) for w in words]
    if near:
        print("엔진이 다르게 읽은 말(이름·상호·주소면 확대해 확인한다):\n  " + ", ".join(w + (f"({m[0]}, {where(m[0])})" if m else "") for w, m in near[:60]))


def zoom(a):
    R = Result(a.dir).need()
    for w in a.where:
        no = int(re.match(r"\d+", w)[0])
        p = next(p for p in R.pages if p["no"] == no)
        im = R.image(p)
        if ":" in w:
            x0, y0, x1, y1 = map(float, w.split(":")[1].split(","))
        else:
            b = box(R.index()[w][1])
            m = (b[3] - b[1]) * .8
            x0, y0, x1, y1 = b[0] - m, b[1] - m, b[2] + m, b[3] + m
        c = im[max(0, int(y0)):int(y1), max(0, int(x0)):int(x1)]
        s = max(1, min(6, 1500 / c.shape[1], 900 / c.shape[0]))
        f = f"{R.work}/zoom-{re.sub(r'[^0-9]+', '-', w)}.png"
        cv2.imwrite(f, cv2.resize(c, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC))
        print(f)


# ── finished files ───────────────────────────────────────────────────────────────────────────────────────
def receipts(a):
    import expense
    R = Result(a.dir).need()
    R.refresh()
    f = R.dir / "영수증.json"
    if not a.json:
        done = {r.get("쪽") for r in R.s["receipts"]}
        todo = [p for p in R.pages if p["lines"] and p["no"] not in done]
        slip = [p for p in todo if expense.is_slip(p)] or todo
        if len(slip) < len(todo):
            print(f"영수증으로 보이지 않아 초안에서 뺀 쪽: {', '.join(str(p['no']) for p in todo if p not in slip)} (영수증이면 영수증.json에 직접 적는다)")
        new = [r for p in slip for r in expense.drafts(p)]
        f.write_text(json.dumps(R.s["receipts"] + new, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{f}: 초안 {len(new)}장. 쪽그림을 보며 고친 뒤 receipts {a.dir} {f} 로 넣는다.")
        for i, r in enumerate(new, 1 + len(R.s["receipts"])):
            print(f"  {i}. {r['쪽']}쪽 {r['일시'] or '(일시?)'} {r['가맹점'] or '(가맹점?)'} {expense.money(r['합계'], r) if r['합계'] is not None else '(합계?)'}, 품목 {len(r['항목'])}개, {r['결제'] or '(결제?)'}, 승인 {r['승인번호'] or '없음'}" + "".join(f"\n     {n}" for n in expense.check(r)))
        return
    R.keep_history()
    R.s["receipts"] = json.loads(Path(a.json).read_text(encoding="utf-8"))
    R.refresh()
    R.save()
    for n in expense.notes(R.s["receipts"]):
        print("  " + n)
    if not any(o["kind"] == "expense" for o in R.s["outputs"].values()):
        build(R, "expense")
    remake(R)
    look(R)
    tell(R)


def plain_book(head, rows, columns, path):
    """The user's own columns, in their order, under their names; nothing else on the sheet."""
    from openpyxl import Workbook
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter
    import sheets
    pick, bare = [], lambda t: re.sub(r"\W", "", t)
    for c in re.split(r"\s*,\s*", columns.strip()):
        name, _, src = c.partition("=")
        src = (src or name).strip()
        at = next((i for i, h in enumerate(head) if bare(h) == bare(src)), None)
        if at is None and (m := difflib.get_close_matches(src, head, 1, .6)):
            at = head.index(m[0])
        if at is None:
            print(f"  '{src}' 열은 읽은 자료에 없어 비워 둡니다. 있는 열: {', '.join(head)}")
        pick.append((name.strip(), at))
    out = [[r[i] if i is not None else None for _, i in pick] for r in rows]
    wb = Workbook()
    ws = wb.active
    ws.append([n for n, _ in pick])
    for k in range(len(pick)):  # one kind per column
        v = [r[k] for r in out if isinstance(r[k], str) and r[k].strip()]
        num = v and all(sheets.value(t) is not None and not re.match(r"0\d", t) and len(re.sub(r"\D", "", t)) < 13 for t in v)
        day = v and all(sheets.day(t) for t in v)
        for r in out:
            if isinstance(r[k], str):
                r[k] = (sheets.value(r[k]) if num else sheets.day(r[k]) if day else r[k]) if r[k].strip() else None
                r[k] = int(r[k]) if isinstance(r[k], float) and r[k].is_integer() else r[k]
    for r in out:
        ws.append(r)
    for k, col in enumerate(ws.iter_cols(min_row=1, max_row=ws.max_row), 1):
        col[0].font = Font(name="맑은 고딕", bold=True)
        w = [len(str(c.value)) + sum("가" <= x <= "힣" for x in str(c.value)) for c in col if c.value is not None]
        ws.column_dimensions[get_column_letter(k)].width = min(48, max(w, default=8) + 3)
        for c in col[1:]:
            c.font = Font(name="맑은 고딕")
            if hasattr(c.value, "year"):
                c.number_format = "yyyy-mm-dd"
            elif isinstance(c.value, (int, float)):
                c.number_format = "#,##0" if isinstance(c.value, int) else "#,##0.##"
    ws.freeze_panes = "A2"
    wb.save(path)


def build(R, kind, name=None, original=False, columns=None):
    """Make one file and remember how, so that every correction renews it."""
    if not R.groups and kind in ("excel", "report", "word"):
        R.refresh()
    if name is None and not columns and not original and any(o["kind"] == kind for o in R.s["outputs"].values()):
        for n in [n for n, o in R.s["outputs"].items() if o["kind"] == kind]:
            build(R, kind, n)
        return
    name = name or NAMES[kind].format(re.sub(r'[\\/:*?"<>|]', "_", R.s["title"]))
    have = R.s["outputs"].get(name, {})
    original, columns = original or have.get("original", False), columns or have.get("columns")
    tmp = R.work / f"new{Path(name).suffix}"
    tmp.unlink(missing_ok=True)
    if kind == "pdf":
        import searchpdf
        searchpdf.make([dict(p, source=str((R.dir / p["source"]).resolve())) for p in R.pages], R.text, R.picture, str(tmp), original)
    elif kind == "excel":
        import sheets
        groups = [g for g in R.groups if len(g["rows"]) >= 2]
        if not groups:
            print("표를 찾지 못했습니다. 쪽그림을 보고 셀을 직접 적습니다(references/table.md).")
            return
        if columns:
            want = [c.partition("=")[2] or c for c in columns.split(",")]
            fits = lambda g: sum(any(sheets.alike(w, h) > .6 for h in g["head"]) for w in want)
            best = max(groups, key=lambda g: (fits(g), len(g["rows"])))
            rows = [[c["text"].replace("\n", " ") for c in r["cells"]] + [r["page"], r["line"]] for r in best["rows"] if not r["total"]]
            plain_book(best["head"] + ["원본 쪽", "원본 행"], rows, columns, str(tmp))
        else:
            sheets.excel(R.s, groups, R.s["notes"], str(tmp), plain)
    elif kind == "expense":
        import expense
        if not R.s["receipts"]:
            print("영수증 자료가 없습니다. 먼저 receipts로 초안을 만들고 넣습니다.")
            return
        if columns:
            head = ["일자", "일시", "가맹점", "계정", "용도", "결제", "공급가액", "부가세", "면세", "합계", "통화", "승인번호", "사업자번호", "품목", "메모", "원본 쪽"]
            on = expense.used(R.s["receipts"])
            rows = sorted(([(r.get("일시") or "")[:10], r.get("일시"), r.get("가맹점"), r.get("계정"), r.get("용도"), expense.pay(r), r.get("공급가액"), r.get("부가세"), r.get("면세"), r.get("합계"), r.get("통화", "KRW") or "?", r.get("승인번호"), r.get("사업자번호"), ", ".join(x["품명"] for x in r.get("항목") or [] if x.get("품명")), r.get("메모"), r["쪽"]] for r, u in zip(R.s["receipts"], on) if u), key=lambda r: r[1] or "9")
            plain_book(head, rows, columns, str(tmp))
        else:
            expense.excel(R.s, str(tmp))
    else:
        import expense
        job = dict(mode=kind, title=R.s["title"], out=str(tmp.resolve()), pages=[dict(no=p["no"], text=R.text(p), tables=p.get("tables") or [], center=reading.centred(p), full=reading.fills(p), image=str(Path(R.picture(p)).resolve()) if p["lines"] or not p.get("layer") else None, w=p.get("w"), h=p.get("h")) for p in R.pages])
        if kind == "report":
            job["report"] = summary(R, expense)
        (R.work / "word.json").write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
        env = {**os.environ, "NODE_PATH": ":".join(filter(None, [os.environ.get("NODE_PATH"), subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()]))}
        if subprocess.run(["node", "-e", "require('docx/charts')"], env=env, capture_output=True).returncode:
            subprocess.run(["npm", "install", "-g", "docx@latest"], env=env, capture_output=True)
        r = subprocess.run(["node", str(HERE / "word.js"), str(R.work / "word.json")], env=env, capture_output=True, text=True)
        if r.returncode:
            sys.exit(f"Word 파일을 만들지 못했습니다: {r.stderr.strip()[-600:]}")
    if tmp.exists():
        R.s["outputs"][name] = dict(kind=kind, **({"original": True} if original else {}), **({"columns": columns} if columns else {}))
        R.keep(R.dir / name, tmp.read_bytes())
        tmp.unlink()
        print(f"만듦: {R.dir / name}")


def summary(R, expense):
    """Facts for the result report."""
    pics = R.work / "report"
    shutil.rmtree(pics, ignore_errors=True)
    pics.mkdir()
    spots = []
    asked = {v: k for k, v in R.s["asked"].items()}
    for p, l in R.open()[:20]:
        f = pics / f"{l['id']}.jpg"
        f.write_bytes(scene(R, p, l)[0])
        h, w = cv2.imread(str(f)).shape[:2]
        spots.append(dict(no=asked.get(l["id"], ""), page=p["no"], text=shown(l["text"]), other=other(l), why=plain(l["why"]), image=str(f.resolve()), w=w, h=h))
    changed = [f for f in R.s["fixes"] if f["old"] != f["new"]]
    return dict(count=tally(R), pages=len(R.pages), files=list(dict.fromkeys(p["name"] for p in R.pages)), empty=[p["no"] for p in R.pages if not p["lines"] and not p.get("text")], notes=R.s["notes"], open=len(R.open()), spots=spots, fixes=changed[-40:],
                tables=[dict(head=g["head"], rows=sum(not r["total"] for r in g["rows"]), formulas=g["formulas"]) for g in R.groups if len(g["rows"]) > 3], receipts=expense.totals(R.s["receipts"]) if R.s["receipts"] else None, receipt_notes=expense.notes(R.s["receipts"]), layer=sum(bool(p.get("layer")) for p in R.pages))


def remake(R):
    """Every finished file again from the corrected result, and the review sheet."""
    n = review(R)
    for name, o in list(R.s["outputs"].items()):
        build(R, o["kind"], name)
    R.file.write_text(json.dumps(R.s, ensure_ascii=False, indent=1), encoding="utf-8")
    if n:
        print(f"확인할 곳 {n}군데: {R.dir / '확인할 곳.html'}")


def make(a):
    R = Result(a.dir).need()
    R.refresh()
    n, jobs = review(R), []
    for w in a.what:
        if w in NAMES:
            jobs.append([w, None])
        elif jobs and jobs[-1][1] is None:
            jobs[-1][1] = w if Path(w).suffix else w + Path(NAMES[jobs[-1][0]]).suffix
        else:
            print(f"  모르는 종류: {w} (pdf word side excel expense report)")
    for kind, name in jobs:
        build(R, kind, name, a.original and kind == "pdf", a.columns if kind in ("excel", "expense") else None)
    R.file.write_text(json.dumps(R.s, ensure_ascii=False, indent=1), encoding="utf-8")
    if n:
        print(f"확인할 곳 {n}군데: {R.dir / '확인할 곳.html'}")
    tell(R)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("read"); s.add_argument("files", nargs="+"); s.add_argument("-o", "--out"); s.add_argument("--pages"); s.add_argument("--password"); s.set_defaults(f=read)
    s = sub.add_parser("fix"); s.add_argument("dir"); s.add_argument("changes", nargs="*"); s.add_argument("--file"); s.set_defaults(f=fix)
    s = sub.add_parser("undo"); s.add_argument("dir"); s.set_defaults(f=undo)
    s = sub.add_parser("lines"); s.add_argument("dir"); s.add_argument("what", nargs="*"); s.set_defaults(f=lines)
    s = sub.add_parser("text"); s.add_argument("dir"); s.add_argument("mine"); s.set_defaults(f=take_text)
    s = sub.add_parser("compare"); s.add_argument("dir"); s.add_argument("mine"); s.add_argument("--pages"); s.set_defaults(f=compare)
    s = sub.add_parser("receipts"); s.add_argument("dir"); s.add_argument("json", nargs="?"); s.set_defaults(f=receipts)
    s = sub.add_parser("make"); s.add_argument("dir"); s.add_argument("what", nargs="+"); s.add_argument("--original", action="store_true"); s.add_argument("--columns"); s.set_defaults(f=make)
    s = sub.add_parser("zoom"); s.add_argument("dir"); s.add_argument("where", nargs="+"); s.set_defaults(f=zoom)
    a, more = ap.parse_known_args()
    if more and a.cmd == "fix" and not any(m.startswith("--") for m in more):
        a.changes += more  # changes written after --file
    elif more and a.cmd == "make" and not any(m.startswith("--") for m in more):
        a.what += more
    elif more:
        ap.error("알 수 없는 인자: " + " ".join(more))
    a.f(a)


if __name__ == "__main__":
    try:
        main()
        sys.stdout.flush()
    except BrokenPipeError:  # … | head
        os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
