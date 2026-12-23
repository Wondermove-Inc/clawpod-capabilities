"""Tables on scanned pages: find rows and columns (ruled or not), join pages, use the arithmetic printed in the table to
settle doubtful cells, write Excel. Used by ocr.py."""
import collections, datetime, difflib, re, sys
from pathlib import Path

from reading import blocks, box, cv2, np, rows_of
from table_to_docx import num

SUM = re.compile(r"^\W*(?:이?\s*쪽|이?\s*페이지|page)?\s*(?:합\s*계|총\s*계|소\s*계|누\s*계|계|총\s*액|total|sub\s*total|grand\s*total)\s*(?:금액)?\s*(?:\(.*\))?\W*$", re.I)

NET = re.compile(r"^\W*(?:공\s*급\s*가\s*액?|과\s*세\s*(?:물\s*품|금\s*액|매\s*출))\W*$")
TAX = re.compile(r"^\W*(?:부\s*가\s*(?:가\s*치\s*)?세\s*액?|세\s*액|VAT|면\s*세\s*(?:물\s*품|금\s*액|매\s*출))\W*(?:\(?\s*10\s*%\s*\)?)?\W*$", re.I)


# ── find the tables of one page ─────────────────────────────────────────────────────────────────────────
def ruled(im, em):
    """Cells closed by rules: [[(x0, y0, x1, y1), ...] per table]. em: height of a text line; a stroke shorter than a line and a
    half is a letter stem, not a rule."""
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    if np.median(g) < 110:
        g = 255 - g
    H, W = g.shape
    bw = cv2.adaptiveThreshold(~cv2.GaussianBlur(g, (0, 0), .8), 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, max(15, W // 60) | 1, -7)
    h = cv2.dilate(cv2.morphologyEx(cv2.dilate(bw, np.ones((3, 1), np.uint8)), cv2.MORPH_OPEN, np.ones((1, max(W // 32, int(2.2 * em))), np.uint8)), np.ones((1, 9), np.uint8))
    v = cv2.dilate(cv2.morphologyEx(cv2.dilate(bw, np.ones((1, 3), np.uint8)), cv2.MORPH_OPEN, np.ones((max(20, H // 70, int(1.35 * em)), 1), np.uint8)), np.ones((9, 1), np.uint8))
    lines = cv2.dilate(h | v, np.ones((3, 3), np.uint8))
    tables = []
    n, lab, st, _ = cv2.connectedComponentsWithStats(lines, connectivity=8)
    for i in range(1, n):  # each connected set of rules is one table; the edge of the paper or a frame is another set
        x, y, w, t = map(int, st[i][:4])
        if w < .2 * W or t < 30:
            continue
        cs, tree = cv2.findContours((lab[y:y + t, x:x + w] == i).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        cells = [(x + a, y + b, x + a + cw, y + b + ch) for j, q in enumerate(cs) if tree[0][j][3] >= 0 for a, b, cw, ch in [cv2.boundingRect(q)] if cw > 10 and ch > 10]
        holds = lambda o: sum(o is not c and o[0] <= (c[0] + c[2]) / 2 <= o[2] and o[1] <= (c[1] + c[3]) / 2 <= o[3] for c in cells)
        cells = [c for c in cells if (c[2] - c[0]) * (c[3] - c[1]) < .4 * W * H and (len(cells) > 900 or holds(c) < 2)]
        if len(cells) >= 4:
            tables.append(cells)
    keep = []  # a frame around a table, or the same grid found from two outlines, is one table
    area = lambda t: (min(c[0] for c in t), min(c[1] for c in t), max(c[2] for c in t), max(c[3] for c in t))
    for t in sorted(tables, key=len, reverse=True):
        a = area(t)
        if all(max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1])) < .5 * min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])) for b in map(area, keep)):
            keep.append(t)
    return sorted(keep, key=lambda t: min(c[1] for c in t))


def edges(v, tol):
    out = []
    for x in sorted(v):
        if out and x - out[-1][-1] <= tol:
            out[-1].append(x)
        else:
            out.append([x])
    return [sum(g) / len(g) for g in out]


def words_of(lines):
    out = []
    for l in lines:
        q = np.float32(l["box"])
        for t, u, v in l["words"]:
            a, b = q[0] + (q[1] - q[0]) * (u + v) / 2, q[3] + (q[2] - q[3]) * (u + v) / 2
            x0, x1 = (q[0] + (q[1] - q[0]) * u)[0], (q[0] + (q[1] - q[0]) * v)[0]
            out.append(dict(x=float((a + b)[0] / 2), y=float((a + b)[1] / 2), h=float(np.linalg.norm(b - a)), x0=float(x0), x1=float(x1), t=t, id=l["id"]))
    return out


def cell(words, r=0, c=0, rs=1, cs=1, area=None):
    rows = []
    for w in sorted(words, key=lambda w: w["y"]):
        if rows and abs(rows[-1][0]["y"] - w["y"]) < .6 * w["h"]:
            rows[-1].append(w)
        else:
            rows.append([w])
    text = "\n".join(" ".join(w["t"] for w in sorted(k, key=lambda w: w["x"])) for k in rows)
    return dict(text=text, ids=list(dict.fromkeys(w["id"] for w in words)), r=r, c=c, rowspan=rs, colspan=cs, box=[round(float(v)) for v in area] if area else None)


def tables_of(page, im):
    """[{cells, rows, cols}] with cells = [{text, ids, r, c, rowspan, colspan, box}] for one page."""
    out, words, taken = [], words_of(page["lines"]), set()
    em = float(np.median([box(l)[3] - box(l)[1] for l in page["lines"]])) if page["lines"] else 20
    for cells in ruled(im, em) if im is not None else []:
        hs = float(np.median([c[3] - c[1] for c in cells]))
        X, Y = edges([c[0] for c in cells], 14), edges([c[1] for c in cells], max(8, .3 * hs))
        if len(X) < 2 or len(Y) < 2:
            continue
        got = []
        for c in cells:
            r, k = (int(np.argmin([abs(e - v) for e in E])) for E, v in ((Y, c[1]), (X, c[0])))
            r2, k2 = (sum(e < v - d for e in E) for E, v, d in ((Y, c[3], .35 * hs), (X, c[2], 12)))
            got.append(cell([w for w in words if c[0] - 3 <= w["x"] <= c[2] + 3 and c[1] - 3 <= w["y"] <= c[3] + 3], r, k, max(1, r2 - r), max(1, k2 - k), c))
        if sum(bool(c["text"]) for c in got) < max(4, .12 * len(X) * len(Y)):
            continue  # a picture, a frame, an empty form
        if np.mean([c["text"].count("\n") for c in got]) > 2:
            continue  # frame around a list without inner rules: columns come from the blanks below
        ids = {i for c in got for i in c["ids"]}
        inside = lambda w: any(c[0] - 3 <= w["x"] <= c[2] + 3 and c[1] - 3 <= w["y"] <= c[3] + 3 for c in cells)
        lost = [w for w in words if w["id"] in ids and not inside(w)]
        if len(lost) > .25 * sum(w["id"] in ids for w in words):
            continue  # not a table: the lines run through the "cells"
        for w in lost:  # a word on a rule goes to the nearest cell: nothing may drop out of the text
            k = min(range(len(got)), key=lambda k: max(cells[k][0] - w["x"], 0, w["x"] - cells[k][2]) + max(cells[k][1] - w["y"], 0, w["y"] - cells[k][3]))
            c = got[k]
            got[k] = cell([x for x in words if x["id"] in c["ids"] and inside(x) and cells[k][0] - 3 <= x["x"] <= cells[k][2] + 3 and cells[k][1] - 3 <= x["y"] <= cells[k][3] + 3] + [w], c["r"], c["c"], c["rowspan"], c["colspan"], cells[k])
        out.append(dict(cells=got, rows=len(Y), cols=len(X), top=Y[0]))
        taken |= ids
    rest = [l for l in page["lines"] if l["id"] not in taken]
    return sorted(out + [t for b in blocks(rest) for t in unruled_tables(b)], key=lambda t: t["top"])  # newspaper columns are not a table


def unruled_tables(lines):
    """Rows that share blank columns: lists printed with few or no rules."""
    if len(lines) < 12:
        return []
    rows = rows_of(lines)
    em = float(np.median([box(l)[3] - box(l)[1] for l in lines]))
    runs, cur, loose = [], [], 0
    for r in rows:
        if len(r) >= 3:
            cur, loose = cur + [r], 0
        elif cur and len(r) == 2 and loose < 2 or cur and any(q.match(r[0]["text"]) for q in (SUM, NET, TAX)):
            cur, loose = cur + [r], loose + 1
        else:
            runs.append(cur)
            cur, loose = [], 0
    out = []
    for run in runs + [cur]:
        if len(run) < 4:
            continue
        W = [words_of(r) for r in run]
        most = np.percentile([len(r) for r in run], 80)
        x0 = min(w["x0"] for r in W for w in r)
        cover = np.zeros(int(max(w["x1"] for r in W for w in r) - x0) + 2)
        full = 0
        for r, ws in zip(run, W):
            if len(r) >= .6 * most:
                full += 1
                row = np.zeros_like(cover)
                for l in r:
                    b = box(l)
                    row[max(0, int(b[0] - x0 + .2 * em)):max(1, int(b[2] - x0 - .2 * em))] = 1
                cover += row
        blank = cover <= .1 * full
        cuts, i = [], 0
        while i < len(blank):
            j = i
            while j < len(blank) and blank[j]:
                j += 1
            if j - i >= .15 * em and i and j < len(blank):
                cuts.append(x0 + (i + j) / 2)
            i = max(j, i + 1)
        if len(cuts) >= 2:
            t = dict(words=W, cuts=cuts, top=box(run[0][0])[1])
            out.append(fill(t))
    return out


def fill(t):
    """Cells of an unruled table from its cuts."""
    ws = [w for r in t["words"] for w in r]
    X = [min(w["x0"] for w in ws) - 1, *t["cuts"], max(w["x1"] for w in ws) + 1]
    got = []
    for i, r in enumerate(t["words"]):
        y0, y1 = min(w["y"] - w["h"] / 2 for w in r), max(w["y"] + w["h"] / 2 for w in r)
        for k in range(len(X) - 1):
            got.append(cell([w for w in r if (k == 0 or X[k] <= w["x"]) and (k == len(X) - 2 or w["x"] < X[k + 1])], i, k, area=(X[k], y0, X[k + 1], y1)))
    return by_kind(dict(t, cells=got, rows=len(t["words"]), cols=len(X) - 1))


def by_kind(t):
    """Two columns so close that no blank strip runs between them on a tilted photo (금액 | 비고): figures in one, words in the
    other. Split where the boxes of the rows say so."""
    grid = {(c["r"], c["c"]): c for c in t["cells"]}
    words = {i: r for i, r in enumerate(t["words"])}
    fig = lambda ws: value(" ".join(w["t"] for w in ws)) is not None
    for k in range(t["cols"] - 1, -1, -1):
        rows = {}
        for r in range(1, t["rows"]):
            boxes = {}
            for w in sorted((w for w in words[r] if w["id"] in grid[r, k]["ids"] and grid[r, k]["box"] and grid[r, k]["box"][0] - 2 <= w["x"] <= grid[r, k]["box"][2] + 2), key=lambda w: w["x"]):
                boxes.setdefault(w["id"], []).append(w)
            b = list(boxes.values())
            if len(b) == 1 and len(b[0]) > 1 and fig(b[0][:1]) and not fig(b[0]) and not any(fig([w]) for w in b[0][1:]):
                b = [b[0][:1], b[0][1:]]  # one box over both: 590,000 재고
            rows[r] = b
        two = [b for b in rows.values() if len(b) == 2]
        if len(two) < 2 or len(two) < .15 * len(rows) or sum(fig(a) and not fig(b) for a, b in two) < .85 * len(two):
            continue
        one = [b[0] for b in rows.values() if len(b) == 1]
        if one and sum(map(fig, one)) < .7 * len(one):
            continue
        head = sorted((w for w in words[0] if w["id"] in grid[0, k]["ids"]), key=lambda w: w["x"])
        rows[0] = [head[:1], head[1:]] if len(head) > 1 else [head, []]
        cells = []
        for c in t["cells"]:
            if c["c"] != k:
                cells.append(dict(c, c=c["c"] + (c["c"] > k)))
                continue
            b = rows[c["r"]]
            b = b if len(b) == 2 else [b[0], []] if len(b) == 1 and (c["r"] == 0 or fig(b[0])) else [[], b[0]] if len(b) == 1 else [[], [w for x in b for w in x]]
            for j in (0, 1):
                xs = [w["x0"] for w in b[j]] + [w["x1"] for w in b[j]]
                cells.append(cell(b[j], c["r"], k + j, area=(min(xs), c["box"][1], max(xs), c["box"][3]) if xs else c["box"]))
        t = dict(t, cells=cells, cols=t["cols"] + 1)
        grid = {(c["r"], c["c"]): c for c in t["cells"]}
    return t


def same_cuts(T):
    """Pages of one list share their columns: a page where two columns touch takes the cuts of the page that shows them best."""
    head = lambda t: re.sub(r"\W", "", "".join(w["t"] for w in sorted(t["words"][0], key=lambda w: w["x"])))
    ends = lambda t: (min(w["x0"] for w in t["words"][0]), max(w["x1"] for w in t["words"][0]))
    free = [t for _, L in T for t in L if "cuts" in t]
    count = collections.Counter(t["cols"] for t in free)
    for t in free:
        best = max((o for o in free if o["cols"] > t["cols"] and count[o["cols"]] >= .25 * len(free) and alike(head(o), head(t)) > .85), key=lambda o: count[o["cols"]], default=None)
        if best:
            (a, b), (c, d) = ends(best), ends(t)
            t.update(fill(dict(t, cuts=[c + (x - a) * (d - c) / (b - a) for x in best["cuts"]])))


def as_text(t):
    """The table as | rows | for the reading text, and which lines it covers."""
    grid = [[""] * t["cols"] for _ in range(t["rows"])]
    for c in t["cells"]:
        grid[c["r"]][c["c"]] = c["text"].replace("\n", " ")
    rows = ["| " + " | ".join(r) + " |" for r in grid if any(r)]
    return dict(merged=as_json(t)["rows"] if any(c["rowspan"] > 1 or c["colspan"] > 1 for c in t["cells"]) else None, text="\n".join([rows[0], "|" + "---|" * t["cols"], *rows[1:]]), top=float(t["top"]), ids=sorted({i for c in t["cells"] for i in c["ids"]}))


def as_json(t):
    """The format of table_to_docx.py, merged cells included."""
    rows = [[] for _ in range(t["rows"])]
    for c in sorted(t["cells"], key=lambda c: (c["r"], c["c"])):
        rows[c["r"]].append({"text": c["text"], "rowspan": c["rowspan"], "colspan": c["colspan"]} if c["rowspan"] > 1 or c["colspan"] > 1 else c["text"])
    return {"headerRows": 1, "rows": [r for r in rows if r]}


# ── join pages into lists ────────────────────────────────────────────────────────────────────────────────
def alike(a, b):
    a, b = (re.sub(r"\W", "", x) for x in (a, b))
    return 1.0 if a == b else difflib.SequenceMatcher(None, a, b, False).ratio()


def tables_by_page(P, image):
    T = [(p, tables_of(p, image(p)) if p["lines"] else []) for p in P]
    same_cuts(T)
    return T


def lists(T):
    """[{head, rows: [{page, line, total, cells}]}]: tables with the same columns run on from page to page."""
    groups = []
    for p, L in T:
        for t in L:
            grid = [[None] * t["cols"] for _ in range(t["rows"])]
            for c in sorted(t["cells"], key=lambda c: -c["rowspan"]):
                for r in range(c["r"], min(t["rows"], c["r"] + c["rowspan"])):
                    grid[r][c["c"]] = c
            blank = lambda: dict(text="", ids=[], box=None)
            grid = [[c or blank() for c in r] for r in grid if any(c and c["text"] for c in r)]
            if len(grid) < 2:
                continue
            words = [c["text"].replace("\n", " ") for c in grid[0]]
            is_head = sum(bool(w) for w in words) >= .6 * len(words) and sum(num(w) is not None or bool(re.search(r"\d{3}", w)) for w in words) <= .2 * len(words)
            again = next((q for q in reversed(groups) if q["cols"] == len(words) and sum(alike(h, w) > .6 for h, w in zip(q["head"], words) if h) >= .5 * len(words)), None)
            g, is_head = again, is_head or bool(again)  # the same heading printed on every page, perhaps misread in places
            for q in reversed(groups) if g is None else ():
                if is_head and sum(max((alike(h, w) for w in words if w), default=0) > .6 for h in q["head"] if h) >= .7 * sum(bool(h) for h in q["head"]):
                    g = q
                    break
                if not is_head and q["cols"] == len(words) and q["last"] >= p["no"] - 1 and q["source"] == p["source"]:
                    g = q
                    break
            order = list(range(len(words)))
            if g is None:
                g = dict(head=[w or f"열 {i + 1}" for i, w in enumerate(words)] if is_head else [f"열 {i + 1}" for i in range(len(words))], cols=len(words), rows=[])
                groups.append(g)
            elif is_head and len(words) != g["cols"]:  # a column that is empty on this page was not found, or one was split
                order = [max(range(len(words)), key=lambda i: alike(h, words[i])) for h in g["head"]]
                order = [i if alike(h, words[i]) > .5 else None for h, i in zip(g["head"], order)]
            g["last"], g["source"] = p["no"], p["source"]
            for r in grid[1:] if is_head else grid:
                cs = [r[i] if i is not None else blank() for i in order]
                if len(order) != len(r):  # keep what found no column
                    lost = [c for i, c in enumerate(r) if i not in order and c["text"]]
                    for c in lost:
                        cs[-1] = dict(cs[-1], text=(cs[-1]["text"] + " " + c["text"]).strip(), ids=cs[-1]["ids"] + c["ids"])
                g["rows"].append(dict(page=p["no"], source=p["source"], line=len([1 for x in g["rows"] if x["page"] == p["no"]]) + 1, cells=cs, total=next((k for k, pat in (("sum", SUM), ("net", NET), ("tax", TAX)) if any(pat.match(c["text"].replace("\n", "")) for c in cs[:max(2, len(cs) - 2)] if c["text"])), "")))
    return groups


# ── arithmetic ───────────────────────────────────────────────────────────────────────────────────────────
def value(t):
    v = num(t)
    return v if v is not None else num(re.sub(r"(?<=\d)[ .](?=\d{3}(?:\D|$))", ",", t.strip("₩\\ .|")))


def relations(M, names, first=()):
    """Formulas that hold on most rows: [(text, columns, expected(values, previous values), target column, uses the row before)].
    first: rows that start a new document, where nothing carries over. In a running balance an empty 출금 or 입금 is nothing."""
    n = len(names)
    cols = [k for k in range(n) if sum(r[k] is not None for r in M) >= max(3, .5 * len(M))]
    part = [k for k in range(n) if any(r[k] is not None for r in M)]
    out = []

    def test(text, need, f, k, back=False):
        ok = all_ = 0
        for i in range(len(M)):
            r = holds(M, first, i, need, f, k, back)
            all_ += r is not None
            ok += bool(r)
        if all_ >= 3 and ok >= max(3, .7 * all_) and not any(o[1] == need and o[3] == k for o in out):
            out.append((text, need, f, k, back))
    varied = lambda c: len({r[c] for r in M if r[c] is not None}) > 2
    for a in cols:
        for b in cols:
            if a < b:
                for k in cols:
                    if k not in (a, b) and varied(k):
                        if sum(1 for r in M if r[a] not in (None, 0, 1) and r[b] not in (None, 0, 1)) >= 2:
                            test(f"{names[a]} × {names[b]} = {names[k]}", (a, b, k), lambda r, p, a=a, b=b: r[a] * r[b], k)
                        if varied(a) and varied(b):
                            test(f"{names[a]} + {names[b]} = {names[k]}", (a, b, k), lambda r, p, a=a, b=b: r[a] + r[b], k)
                        if varied(a):
                            test(f"{names[a]} − {names[b]} = {names[k]}", (a, b, k), lambda r, p, a=a, b=b: r[a] - r[b], k)
    for k in cols:
        for a in part:
            for b in part:
                if a < b and k not in (a, b):
                    for s, t in ((1, f"앞 {names[k]} + {names[a]} − {names[b]}"), (-1, f"앞 {names[k]} − {names[a]} + {names[b]}")):
                        test(t, (a, b, k), lambda r, p, a=a, b=b, k=k, s=s: p[k] + s * ((r[a] or 0) - (r[b] or 0)), k, True)
        test(f"{names[k]}가 1씩 늘어남", (k,), lambda r, p, k=k: p[k] + 1, k, True)
    return out


def holds(M, first, i, need, f, k, back):
    """Does the formula hold in row i? None when it says nothing there."""
    r, p = M[i], M[i - 1] if i else None
    if back:
        if p is None or i in first or r[k] is None or p[k] is None or len(need) > 1 and all(r[c] is None for c in need if c != k) or len(need) == 1 and r[k] == 1:
            return None
    elif any(r[c] is None for c in need):
        return None
    v = [r[c] for c in need if r[c] is not None] + ([p[k]] if back else [])
    return abs(f(r, p) - r[k]) < (1.01 if any(x != int(x) for x in v) else .5)  # whole numbers must fit exactly


PROPER = re.compile(r"[-△▲(]?[₩$€¥]?\d{1,3}(,\d{3})*(\.\d+)?\s?[%)원]?|-?\d+(\.\d+)?%?")


def outvoted(l):
    """The two other engines agree with each other and not with the first."""
    d = lambda t: re.sub(r"\D", "", t or "")
    return bool(l.get("apart")) and l.get("by") != "눈" and d(l.get("third")) == d(l.get("second")) != d(l["text"]) and bool(d(l.get("second")))


def regroup(g, line):
    """Dot-matrix and faint print: 27.500 and 27500 in a column that prints 27,500. The digits stay, the commas come back."""
    comma, dot, bare = re.compile(r"-?\d{1,3}(,\d{3})+"), re.compile(r"-?\d{1,3}(\.\d{3})+"), re.compile(r"-?\d{4,}")
    for k in range(len(g["head"])):
        cells = [r["cells"][k] for r in g["rows"] if len(r["cells"][k]["ids"]) == 1 and re.search(r"\d", r["cells"][k]["text"])]
        n = [sum(bool(p.fullmatch(c["text"])) for c in cells) for p in (comma, dot, bare)]
        other = sum(bool(re.search(r"\.(\d{1,2}|\d{4,})(?!\d)", c["text"])) for c in cells)  # real decimals in this column
        if n[0] < 3 or n[0] < 2 * n[2]:
            continue
        for c in cells:
            if bare.fullmatch(c["text"]) and len(c["text"]) < 8 or dot.fullmatch(c["text"]) and not other:
                l, new = line(c["ids"][0]), f"{int(re.sub('[.]', '', c['text'])):,}"
                at = [w for w in l["words"] if w[0] == c["text"]]
                if len(at) != 1:
                    continue
                l.setdefault("first", l["text"])
                at[0][0] = c["text"] = new
                l["text"] = " ".join(w[0] for w in l["words"])
                if l.get("why") == "쉼표인지 소수점인지":
                    l["why"] = None


def reckon(g, line):
    """Check a list with its own arithmetic. Clears doubts it proves wrong, repairs a cell when the second engine's reading makes
    the sum right, and marks what does not add up. line(id) -> the line record. Returns the notes about printed totals."""
    names, body, notes = g["head"], [r for r in g["rows"] if not r["total"]], []
    regroup(g, line)
    whole = lambda c: line(c["ids"][0]) if len(c["ids"]) == 1 and re.sub(r"\s", "", line(c["ids"][0])["text"]) == re.sub(r"\s", "", c["text"]) else None
    M = [[value(c["text"]) if c["text"] else None for c in r["cells"]] for r in body]
    first = {i for i in range(1, len(body)) if body[i].get("source") != body[i - 1].get("source")}
    sure, broken, offer = set(), [], {}
    rel = relations(M, names, first)
    second = lambda c: value(whole(c).get("second") or "") if whole(c) else None
    settled = lambda c: any(line(i).get("by") == "눈" for i in c["ids"])
    right = lambda f, need, k, back, i: holds(M, first, i, need, f, k, back)

    def adopt(i, k, v, text):
        """The other reading makes the sum right. A first reading that is no number at all is replaced; a proper number stays and both are
        shown: the original itself may be wrong. -> True when replaced"""
        l = whole(body[i]["cells"][k])
        shown = f"{v:,.0f}" if "," in l["text"] or abs(v) >= 1000 else f"{v:g}"
        if PROPER.fullmatch(re.sub(r"\s", "", l["text"])):
            offer[i, k] = f"다른 읽기 {shown}이면 계산이 맞음 ({text})"
            return False
        l.setdefault("first", l["text"])
        l["text"] = shown
        l["words"] = [[l["text"], l["words"][0][1], l["words"][-1][2]]]
        l["by"], l["why"] = "검산", None
        body[i]["cells"][k]["text"], M[i][k] = l["text"], v
        return True

    for text, need, f, k, back in rel:
        for i in range(len(M)):
            ok = right(f, need, k, back, i)
            lack = not back and ok is None and sum(M[i][c] is None for c in need) == 1
            if ok is False or lack:
                for c in need:  # the other engine's value, if it alone makes the row right
                    v, old = second(body[i]["cells"][c]), M[i][c]
                    if v is None or v == old or settled(body[i]["cells"][c]):
                        continue
                    M[i][c] = v
                    good = right(f, need, k, back, i) and (not back or i + 1 >= len(M) or right(f, need, k, back, i + 1) is not False)
                    M[i][c] = old
                    if good:
                        ok = adopt(i, c, v, text) or None
                        break
            if ok:
                sure |= {(i, c) for c in need if M[i][c] is not None}
            elif ok is False:
                broken.append((i, text, need, f, k, back))
    slips = {(i, text) for i, text, *_ in broken}
    for i, text, need, f, k, back in broken:
        if back and (i - 1, text) in slips and (i - 2, text) not in slips:
            continue  # one wrong balance breaks its own row and the next: named once
        pair = back and (i + 1, text) in slips
        cells = [k] if pair else [c for c in need if not back or len(need) == 1 or c != k]
        want = f(M[i], M[i - 1] if i else None)
        cs = [body[i]["cells"][c] for c in cells if body[i]["cells"][c]["ids"]]
        if cs and all(settled(c) for c in cs):
            notes.append(f"{body[i]['page']}쪽 {body[i]['line']}행: 원본의 숫자가 서로 맞지 않음 ({text})")
            continue
        cs = [c for c in cs if not settled(c)] or [body[i]["cells"][k]]
        worst = min((line(j) for c in cs for j in c["ids"]), key=lambda l: (not l.get("why"), l["score"]), default=None)
        if worst is None or any((i, c) in offer for c in need):
            continue
        worst["why"], worst["rank"] = f"계산이 안 맞음 ({text}: 계산 {want:,.10g}, 적힌 값 {M[i][k]:,.10g})", 0
        sure -= {(i, c) for c in need}
    for (i, k), why in offer.items():
        l = whole(body[i]["cells"][k])
        l["why"], l["rank"] = why, 0
        sure -= {(i, c) for c in range(len(names))}
    # printed totals
    close = lambda a, b, parts: abs(a - b) < (1.01 if any(x != int(x) for x in [b, *parts]) else .5)
    number_cols = [k for k in range(len(names)) if sum(r[k] is not None for r in M) >= .5 * max(1, len(M))]
    at = {id(r): i for i, r in enumerate(body)}
    adds = [k for k in number_cols if not re.search(r"율|률|비중|단가|평균|번호|^No\.?$", names[k]) and sum("%" in r["cells"][k]["text"] for r in body) < .5 * len(body)]  # rates and prices are not added up
    for n, t in enumerate(g["rows"]):
        if t["total"] not in ("sum", "net"):
            continue
        earlier = next((i for i in range(n - 1, -1, -1) if g["rows"][i]["total"] in ("sum", "net")), None)
        taxes = [r for r in g["rows"][earlier + 1:n] if r["total"] == "tax"] if earlier is not None else []
        above = [r for r in g["rows"][:n] if not r["total"]]
        since = []
        for r in reversed(g["rows"][:n]):
            if r["total"]:
                break
            since.insert(0, r)
        for k in adds:
            want = value(t["cells"][k]["text"]) if t["cells"][k]["text"] else None
            if want is None:
                continue
            if taxes and abs(sum(value(r["cells"][k]["text"]) or 0 for r in (g["rows"][earlier], *taxes)) - want) < .5:  # 공급가액 + 부가세 = 합계
                for r in (g["rows"][earlier], *taxes, t):
                    for i in r["cells"][k]["ids"]:
                        line(i).update(why=None, by=line(i).get("by") or "검산")
                notes.append(f"{t['page']}쪽 {names[k]} {t['cells'][k]['text']}: 공급가액과 부가세를 더한 값과 같음")
                continue
            fits = None
            for part in (since, [r for r in above if r["page"] == t["page"]], above):
                have = [M[at[id(r)]][k] or 0 for r in part]
                if part and close(sum(have), want, have):
                    fits = part
                    break
                swaps = [(r, second(r["cells"][k])) for r in part if second(r["cells"][k]) is not None and not settled(r["cells"][k])]
                hit = [(r, v) for r, v in swaps if close(sum(have) - (M[at[id(r)]][k] or 0) + v, want, [v, *have]) and v != M[at[id(r)]][k] and (at[id(r)], k) not in sure]
                if len(hit) == 1:
                    if adopt(at[id(hit[0][0])], k, hit[0][1], f"{names[k]} 합계"):
                        fits = part
                    else:
                        l = whole(hit[0][0]["cells"][k])
                        l["why"], l["rank"] = offer[at[id(hit[0][0])], k], 0
                    break
            label = next((c["text"] for c in t["cells"] if SUM.match(c["text"].replace("\n", "")) or NET.match(c["text"].replace("\n", ""))), "합계")
            if fits:
                sure |= {(at[id(r)], k) for r in fits}
                for i in t["cells"][k]["ids"]:
                    if not outvoted(line(i)):
                        line(i).update(why=None, by=line(i).get("by") or "검산")
                notes.append(f"{t['page']}쪽 {label} {names[k]} {t['cells'][k]['text']}: 더한 값과 같음")
            elif t["total"] == "net" and (after := [r for r in g["rows"][n + 1:n + 4] if r["total"] == "tax"]) and any(abs(want + sum(value(r["cells"][k]["text"]) or 0 for r in after) - sum(M[at[id(r)]][k] or 0 for r in q)) < 1.01 for q in (since, above) if q):  # net prices are rounded
                pass  # the items are printed with VAT
            elif not any(line(i).get("by") == "눈" for i in t["cells"][k]["ids"]) and t["cells"][k]["ids"] and (since or above):
                got = sum(M[at[id(r)]][k] or 0 for r in (since or above))
                l = line(t["cells"][k]["ids"][0])
                l["why"], l["rank"] = f"{label}와 안 맞음 (위 {names[k]}을 더하면 {got:,.10g}, 적힌 값과 차이 {want - got:,.10g})", 0
                notes.append(f"{t['page']}쪽 {label} {names[k]} {t['cells'][k]['text']}: 더한 값 {got:,.10g}과 다름")
            elif since or above:
                got = sum(M[at[id(r)]][k] or 0 for r in (since or above))
                notes.append(f"{t['page']}쪽 {label} {names[k]} {t['cells'][k]['text']}: 원본의 합계가 더한 값 {got:,.10g}과 다름")
    for i, k in sure:
        for j in body[i]["cells"][k]["ids"]:
            l = line(j)
            if whole(body[i]["cells"][k]) is l and l.get("rank") != 0 and not outvoted(l):
                l["why"] = None
                l["by"] = l.get("by") or "검산"
    for r in body:  # a letter in a number column, or a hole that every other row fills
        for k in number_cols:
            c = r["cells"][k]
            if c["text"] and value(c["text"]) is None and c["ids"] and not settled(c) and not line(c["ids"][0]).get("why"):
                line(c["ids"][0])["why"] = "숫자 칸인데 숫자로 읽히지 않음"
    shape = lambda t: re.sub(r"[가-힣]", "가", re.sub(r"[a-z]", "a", re.sub(r"[A-Z]", "A", re.sub(r"\d", "9", t))))
    for k in range(len(names)):  # codes and dates of one column share a pattern: B98-3912, 2026-08-15
        v = [shape(r["cells"][k]["text"]) for r in body if r["cells"][k]["text"]]
        if len(v) >= 6 and k not in number_cols:
            usual, n = collections.Counter(v).most_common(1)[0]
            if n >= .8 * len(v) and "9" in usual and len(usual) >= 4:
                for r in body:
                    c = r["cells"][k]
                    if c["ids"] and shape(c["text"]) != usual and not settled(c):
                        line(c["ids"][0])["why"] = line(c["ids"][0]).get("why") or f"같은 열의 다른 값과 모양이 다름 (보통 {next(q['cells'][k]['text'] for q in body if shape(q['cells'][k]['text']) == usual)} 꼴)"
    g["formulas"] = [r[0] for r in rel]
    return notes


# ── Excel ────────────────────────────────────────────────────────────────────────────────────────────────
def day(t):
    m = re.fullmatch(r"\s*(\d{4})\s*[-./년]\s*(\d{1,2})\s*[-./월]\s*(\d{1,2})\s*[일.]?\s*", t)
    try:
        return datetime.date(*map(int, m.groups())) if m else None
    except ValueError:
        return None


def kit():
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "excel/scripts"))
    import xlkit
    return xlkit


def excel(state, groups, notes, path, say=str):
    """One sheet per list (page and line of every row), printed totals against live sums, places to look at."""
    x = kit()
    bk = x.Book("civic", state["title"])
    made = []
    for n, g in enumerate(groups, 1):
        body = [r for r in g["rows"] if not r["total"]]
        kinds, cols = [], []
        for k, h in enumerate(g["head"]):
            v = [r["cells"][k]["text"].replace("\n", " ") for r in body if r["cells"][k]["text"]]
            kind = "num" if v and sum(value(t) is not None for t in v) >= .8 * len(v) and not any(re.match(r"0\d", t) for t in v) else "day" if v and all(day(t) for t in v) else "text"
            if kind == "num" and max(map(len, v)) > 15 and not any("," in t for t in v):
                kind = "text"
            pct = kind == "num" and all("%" in t for t in v)
            kinds.append("pct" if pct else kind)
            dec = max((len(t.split(".")[1].rstrip("%")) for t in v if re.search(r"\.\d+%?$", t)), default=0) if kind == "num" else 0
            cols.append(x.Col(h.replace("\n", " "), fmt=("0." + "0" * dec + "%" if dec else "0%") if pct else "#,##0" + ("." + "0" * dec if dec else "") if kind == "num" else None))
        rows = []
        for r in body:
            out = []
            for c, kd in zip(r["cells"], kinds):
                t = c["text"].replace("\n", " ")
                v = value(t) if kd in ("num", "pct") else day(t) if kd == "day" else t
                out.append((v / 100 if kd == "pct" else v) if v is not None and v != "" else (t or None))
            rows.append([*out, r["page"], r["line"]])
        name = "내용" if len(groups) == 1 else f"내용 {n}"
        ref = bk.data(name, f"내용{n}", [*cols, "원본 쪽", "원본 행"], rows, title=state["title"], note=f"원본 {len({r['page'] for r in body})}쪽, {len(rows):,}행")
        for k, kd in enumerate(kinds):
            if kd == "text" and k and kinds[k - 1] in ("num", "pct"):  # text right after figures needs air
                for c in ref.ws[f"{ref.letters[k]}{ref.first}:{ref.letters[k]}{ref.last}"]:
                    c[0].alignment = x.Alignment(horizontal="left", vertical="center", indent=1)
        made.append((g, kinds, ref))
    tot = [(g, kinds, ref, r, k) for g, kinds, ref in made for r in g["rows"] if r["total"] in ("sum", "net") for k in range(len(kinds)) if kinds[k] == "num" and not re.search(r"율|률|비중|단가|평균|번호", g["head"][k]) and value(r["cells"][k]["text"]) is not None]
    if tot:
        s = bk.sheet("합계 확인")
        s.title("적힌 합계와 더한 값", sub="원본에 인쇄된 합계를 내용 시트의 행으로 다시 더해 견줍니다. 내용 시트를 고치면 바로 바뀝니다.")
        rows = []
        for g, kinds, ref, r, k in tot:
            label = next(c["text"] for c in r["cells"] if SUM.match(c["text"].replace("\n", "")) or NET.match(c["text"].replace("\n", "")))
            want = value(r["cells"][k]["text"])
            nums = [value(q["cells"][k]["text"]) or 0 for q in g["rows"] if not q["total"]]
            page = [value(q["cells"][k]["text"]) or 0 for q in g["rows"] if not q["total"] and q["page"] == r["page"]]
            col, pg = ref.col(k), ref.col(len(kinds))
            whole_ = abs(sum(nums) - want) < .5 or re.search(r"총|누", label) and abs(sum(page) - want) > 1
            rows.append([r["page"], label.replace("\n", ""), g["head"][k], want, f"=SUM({col})" if whole_ else f"=SUMIFS({col},{pg},{r['page']})", "=E{r}-F{r}", '=IF(ABS(G{r})<1,"일치","차이 있음")'])
        cols = [x.Col("쪽"), x.Col("원본 표시", 2), x.Col("항목", 2), x.Col("적힌 값", 2, "#,##0"), x.Col("더한 값", 2, "#,##0"), x.Col("차이", 2, "#,##0"), x.Col("결과", 1)]
        L = lambda i: x.L(2 + sum(c.span for c in cols[:i]))
        s.table(cols, [[f"={L(3)}{{r}}-{L(4)}{{r}}" if i == 5 else f'=IF(ABS({L(5)}{{r}})<1,"일치","차이 있음")' if i == 6 else v for i, v in enumerate(r)] for r in rows])
        s.lights(f"{L(6)}1:{L(6)}{s.r}", good=("일치",), warn=(), bad=("차이 있음",))
    odd = [(p["no"], l) for p in state["pages"] for l in p["lines"] if l.get("why")]
    if odd:
        s = bk.sheet("확인할 곳")
        s.title("확인할 곳", sub="원본에서 다시 볼 값입니다. 그림은 같은 폴더의 '확인할 곳' 파일에 있습니다.")
        s.table([x.Col("쪽", 1), x.Col("읽은 값", 3), x.Col("다른 후보", 3), x.Col("까닭", 5, wrap=True)], [[n, l["text"].replace("[?]", "(못 읽음)"), l.get("second") or "", say(l["why"])] for n, l in odd])
    bk.save(path)
