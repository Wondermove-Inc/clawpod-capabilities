"""요청 파일을 Google에 보내기 전에 눈으로 보는 근사 미리보기(요청을 그대로 실행한 흉내이며 Google의 렌더가 아니다).

    python3 preview.py body.json look.png            # Docs. look-1.png, look-2.png …
    python3 preview.py body.json look.png 2026-12-18  # Sheets. 날짜는 TODAY() 값(생략 가능), body.create.json이 옆에 있어야 한다
    python3 preview.py body.json look.png created.json # Slides. slides.presentations.create 결과 파일
요청의 위치 계산이 틀리면 어느 요청인지 말하고 멈춘다. 필요한 것: chromium, poppler(에이전트 이미지에 있음).
Sheets 수식은 GridCraft(gridcraft-cli)로 옮겨 계산하고, 수식 오류가 있으면 칸 주소와 함께 알린다. QUERY·IMPORTRANGE는 계산하지 못한다.
"""
import copy, html, json, pathlib, re, subprocess, sys, tempfile

CSS_FONT = "font-family:'Noto Sans KR','Noto Sans CJK KR',sans-serif"
esc = html.escape


def css_color(o):
    """Docs/Slides/Sheets 색 객체 → #rrggbb."""
    if not o: return None
    c = o.get("color", o).get("rgbColor") if "color" in o or "rgbColor" in o else (o.get("opaqueColor") or {}).get("rgbColor", o if {"red", "green", "blue"} & set(o) else None)
    return None if c is None else "#" + "".join(f"{round(c.get(k, 0) * 255):02x}" for k in ("red", "green", "blue"))


class Bad(ValueError):
    pass


# ── Docs ────────────────────────────────────────────────────────────────────────────────────
class DocSim:
    """본문을 위치 하나에 원소 하나인 목록으로 두고 요청을 차례로 적용한다. 위치 규칙은 Docs API와 같다."""

    def __init__(self, items=None):
        self.items = items or [{"k": "sect"}, {"k": "nl", "p": {}, "b": None, "s": {}}]
        self.named, self.doc, self.drops = {}, {}, {}

    def unit(self, s):
        return [c for ch in s for c in ([ch] if ord(ch) < 0x10000 else [ch, ""])]

    def at(self, i):
        if not 0 < i < len(self.items): raise Bad(f"index {i} is outside the body (end {len(self.items)})")
        if self.items[i]["k"] not in ("c", "nl", "chip", "br"): raise Bad(f"index {i} is not inside a paragraph ({self.items[i]['k']})")
        return i

    def rng(self, r):
        a, b = r["startIndex"], r["endIndex"]
        if not 0 < a < b <= len(self.items): raise Bad(f"range {a}..{b} is outside the body (end {len(self.items)})")
        return a, b

    def nl(self, i):
        while self.items[i]["k"] != "nl": i += 1
        return i

    def paragraphs(self, a, b):
        out, i = [], a
        while i < b:
            if self.items[i]["k"] in ("c", "nl", "chip", "br"):
                i = self.nl(i); out.append(self.items[i])
            i += 1
        return out

    def table(self, loc):
        i = loc["index"]
        if i >= len(self.items) or self.items[i]["k"] != "table": raise Bad(f"no table starts at {i}")
        return self.items[i]

    def run(self, requests):
        for n, r in enumerate(requests):
            (verb, a), = r.items()
            try: getattr(self, "do_" + verb)(a)
            except Bad as e: raise Bad(f"requests[{n}].{verb}: {e}") from None
        return self

    def do_updateDocumentStyle(self, a): self.doc.update(a["documentStyle"])
    def do_updateNamedStyle(self, a): self.named[a["namedStyle"]["namedStyleType"]] = a["namedStyle"]
    def do_createDropdownDefinition(self, a):
        d = a["dropdownDefinition"]; self.drops[d["dropdownDefinitionId"]] = {o["optionId"]: o for o in d["dropdownDefinitionProperties"]["options"]}

    def do_insertText(self, a):
        i = self.at(a["location"]["index"]); base = self.items[i - 1].get("s", {}) if self.items[i - 1]["k"] == "c" else self.items[i].get("s", {}); para = self.items[self.nl(i)]
        self.items[i:i] = [{**copy.deepcopy(para)} if c == "\n" else {"k": "c", "c": c, "s": dict(base)} for c in self.unit(a["text"])]

    def chip(self, a, **kw):
        i = self.at(a["location"]["index"]); self.items.insert(i, {"k": "chip", "s": {}, **kw})
    def do_insertPerson(self, a): self.chip(a, text=a["personProperties"].get("name") or a["personProperties"]["email"], type="person")
    def do_insertDate(self, a):
        import datetime as dt
        d = dt.datetime.fromisoformat(a["dateElementProperties"]["timestamp"].replace("Z", "+00:00")) + dt.timedelta(hours=9)
        self.chip(a, text=f"{d.month}월 {d.day}일", type="date")
    def do_insertDropdown(self, a):
        o = self.drops.get(a["dropdownDefinitionId"], {}).get(a["selectedOptionId"])
        if o is None: raise Bad("unknown dropdown option")
        self.chip(a, text=o["displayValue"], type="drop", style=o["textStyle"])
    def do_insertPageBreak(self, a):
        i = self.at(a["location"]["index"]); self.items[i:i] = [{"k": "br"}, copy.deepcopy(self.items[self.nl(i)])]

    def do_insertTable(self, a):
        i = self.at(a["location"]["index"]); R, C = a["rows"], a["columns"]
        t = {"k": "table", "R": R, "C": C, "cells": {(r, c): {} for r in range(R) for c in range(C)}, "w": {}}
        seq = [t]
        for r in range(R):
            seq.append({"k": "row"})
            for c in range(C): seq += [{"k": "cell", "r": r, "c": c}, {"k": "nl", "p": {}, "b": None, "s": {}}]
        self.items[i:i] = [copy.deepcopy(self.items[self.nl(i)]), *seq, {"k": "tend"}]

    def do_updateParagraphStyle(self, a):
        s, e = self.rng(a["range"])
        for p in self.paragraphs(s, e):
            for f in a["fields"].split(","):
                p["p"].pop(f, None)
                if f in a["paragraphStyle"]: p["p"][f] = a["paragraphStyle"][f]
    def do_updateTextStyle(self, a):
        s, e = self.rng(a["range"])
        for x in self.items[s:e]:
            if "s" in x:
                for f in a["fields"].split(","):
                    x["s"].pop(f, None)
                    if f in a["textStyle"]: x["s"][f] = a["textStyle"][f]
    def do_createParagraphBullets(self, a):
        s, e = self.rng(a["range"]); i = s
        while i < e:
            j, level = self.nl(i), 0
            while self.items[i].get("c") == "\t": del self.items[i]; level += 1; j -= 1; e -= 1
            self.items[j]["b"] = (a["bulletPreset"], level); i = j + 1
    def do_deleteParagraphBullets(self, a):
        for p in self.paragraphs(*self.rng(a["range"])): p["b"] = None
    def do_deleteContentRange(self, a):
        s, e = self.rng(a["range"])
        if e == len(self.items): raise Bad("the last newline of the body cannot be deleted")
        del self.items[s:e]
    def do_replaceAllText(self, a):
        find, new = a["containsText"]["text"], a["replaceText"]; i = 0
        while i < len(self.items):
            if "".join(x["c"] if x["k"] == "c" else "\0" for x in self.items[i:i + len(self.unit(find))]) == find:
                st = self.items[i]["s"]; self.items[i:i + len(self.unit(find))] = [{"k": "c", "c": c, "s": dict(st)} for c in self.unit(new)]; i += len(self.unit(new))
            else: i += 1
    def do_insertTableRow(self, a):
        t = self.table(a["tableCellLocation"]["tableStartLocation"]); r = a["tableCellLocation"]["rowIndex"]
        i = next(n for n, x in enumerate(self.items) if x is t); rows, depth, j = [], 0, i
        while self.items[j]["k"] != "tend":
            if self.items[j]["k"] == "row": rows.append(j)
            j += 1
        at = (rows + [j])[r + 1 if a.get("insertBelow") else r]
        src = r; new = r + 1 if a.get("insertBelow") else r
        t["cells"] = {((q + 1 if q >= new else q), c): v for (q, c), v in t["cells"].items()} | {(new, c): dict(t["cells"][src, c]) for c in range(t["C"])}
        for x in self.items[at:j]:
            if x["k"] == "cell": x["r"] += 1
        t["R"] += 1
        self.items[at:at] = [{"k": "row"}] + sum(([{"k": "cell", "r": new, "c": c}, {"k": "nl", "p": {}, "b": None, "s": {}}] for c in range(t["C"])), [])
    def do_deleteTableRow(self, a):
        t = self.table(a["tableCellLocation"]["tableStartLocation"]); r = a["tableCellLocation"]["rowIndex"]
        i = j = next(n for n, x in enumerate(self.items) if x is t); rows = []
        while self.items[j]["k"] != "tend":
            if self.items[j]["k"] == "row": rows.append(j)
            j += 1
        for x in self.items[rows[r]:j]:
            if x["k"] == "cell": x["r"] -= 1
        del self.items[rows[r]:(rows + [j])[r + 1]]
        t["cells"] = {(q - (q > r), c): v for (q, c), v in t["cells"].items() if q != r}; t["R"] -= 1
    def do_updateTableColumnProperties(self, a):
        t = self.table(a["tableStartLocation"])
        for c in a["columnIndices"]:
            if c >= t["C"]: raise Bad(f"column {c} of {t['C']}")
            t["w"][c] = a["tableColumnProperties"]["width"]["magnitude"]
    def do_updateTableCellStyle(self, a):
        g = a["tableRange"]; l = g["tableCellLocation"]; t = self.table(l["tableStartLocation"])
        for r in range(l["rowIndex"], l["rowIndex"] + g["rowSpan"]):
            for c in range(l["columnIndex"], l["columnIndex"] + g["columnSpan"]):
                if (r, c) not in t["cells"]: raise Bad(f"cell {r},{c} is outside the {t['R']}x{t['C']} table")
                t["cells"][r, c].update(a["tableCellStyle"])
                for side, other, dr, dc in (("borderBottom", "borderTop", 1, 0), ("borderTop", "borderBottom", -1, 0), ("borderLeft", "borderRight", 0, -1), ("borderRight", "borderLeft", 0, 1)):
                    if side in a["tableCellStyle"] and (r + dr, c + dc) in t["cells"]: t["cells"][r + dr, c + dc][other] = a["tableCellStyle"][side]
    def do_pinTableHeaderRows(self, a): self.table(a["tableStartLocation"])["head"] = a["pinnedHeaderRowsCount"]
    def do_updateTableRowStyle(self, a): self.table(a["tableStartLocation"])
    def do_createNamedRange(self, a): self.rng(a["range"])

    def text(self):
        return "".join({"c": x.get("c"), "chip": x.get("text"), "nl": "\n"}.get(x["k"]) or "" for x in self.items)

    # 렌더
    def tcss(self, s):
        out = []
        if s.get("bold") is not None: out.append(f"font-weight:{700 if s['bold'] else 400}")
        if s.get("italic"): out.append("font-style:italic")
        if s.get("underline"): out.append("text-decoration:underline")
        if s.get("fontSize"): out.append(f"font-size:{s['fontSize']['magnitude']}pt")
        for k, p in (("foregroundColor", "color"), ("backgroundColor", "background")):
            if css_color(s.get(k)): out.append(f"{p}:{css_color(s[k])}")
        return ";".join(out)

    def para(self, items, nl, num):
        named = self.named.get(nl["p"].get("namedStyleType", "NORMAL_TEXT"), {}); base = self.named.get("NORMAL_TEXT", {})
        p = {**base.get("paragraphStyle", {}), **named.get("paragraphStyle", {}), **nl["p"]}; m = lambda k: (p.get(k) or {}).get("magnitude", 0)
        st = {**base.get("textStyle", {}), **named.get("textStyle", {})}
        size = max([(x["s"].get("fontSize") or st.get("fontSize") or {"magnitude": 11})["magnitude"] for x in items if x["k"] == "c"] or [(nl["s"].get("fontSize") or st.get("fontSize") or {"magnitude": 11})["magnitude"]])
        css = f"margin:{m('spaceAbove')}pt 0 {m('spaceBelow')}pt {m('indentStart')}pt;line-height:{1.448 * p.get('lineSpacing', 115) / 100:.3f};text-align:{dict(CENTER='center', END='right').get(p.get('alignment'), 'left')};{self.tcss(st)};font-size:{size}pt;min-height:{size * 1.448 * p.get('lineSpacing', 115) / 100:.2f}pt;"
        if p.get("pageBreakBefore"): css += "break-before:page;"
        if p.get("keepWithNext"): css += "break-after:avoid;"
        out, run, cur = [], "", None
        def flush():
            nonlocal run
            if run: out.append(f"<span style=\"{self.tcss(cur)}\">{esc(run)}</span>"); run = ""
        for x in items:
            if x["k"] == "c":
                if x["s"] != cur: flush(); cur = x["s"]
                run += x["c"]
            elif x["k"] == "chip":
                flush(); c = x.get("style", {})
                out.append(f"<span class=chip style=\"background:{css_color(c.get('backgroundColor')) or '#e8eaed'};color:{css_color(c.get('foregroundColor')) or '#3c4043'}\">{'<i class=who></i>' if x['type'] == 'person' else ''}{esc(x['text'])}{' ▾' if x['type'] == 'drop' else ''}</span>")
            else: flush(); css += "break-before:page;"
        flush()
        mark = ""
        if nl["b"]:
            preset, level = nl["b"]
            glyph = "<i class=box></i>" if "CHECKBOX" in preset else f"{num}." if "NUMBERED" in preset else "●○■"[level % 3]
            mark = f"<span class='mark' style='left:{m('indentFirstLine') - m('indentStart')}pt;{'font-size:55%' if 'DISC' in preset else ''}'>{glyph}</span>"
        return f"<p style=\"{css}\">{mark}{''.join(out)}</p>"

    def html(self):
        i, num = 1, [0] * 9
        def flow(stop):
            nonlocal i
            out, buf = [], []
            while i < len(self.items) and self.items[i]["k"] not in stop:
                x = self.items[i]
                if x["k"] == "table": out.append(table(x)); continue
                if x["k"] == "nl":
                    if x["b"]: lv = x["b"][1]; num[lv] += 1; num[lv + 1:] = [0] * (8 - lv)
                    else: num[:] = [0] * 9
                    out.append(self.para(buf, x, num[x["b"][1]] if x["b"] else 0)); buf = []
                else: buf.append(x)
                i += 1
            return "".join(out)
        def table(t):
            nonlocal i
            i += 1; rows = []
            while self.items[i]["k"] == "row":
                i += 1; tds = []
                while self.items[i]["k"] == "cell":
                    q = t["cells"][self.items[i]["r"], self.items[i]["c"]]; i += 1; css = f"vertical-align:{'middle' if q.get('contentAlignment') == 'MIDDLE' else 'top'};"
                    for s in ("Top", "Right", "Bottom", "Left"):
                        b = q.get("border" + s, {"width": {"magnitude": 1}, "color": None}); css += f"border-{s.lower()}:{b['width'].get('magnitude', 0)}pt solid {css_color(b['color']) or '#000'};padding-{s.lower()}:{q.get('padding' + s, {}).get('magnitude', 5)}pt;"
                    if css_color(q.get("backgroundColor")): css += f"background:{css_color(q['backgroundColor'])};"
                    tds.append(f"<td style=\"{css}\">{flow(('cell', 'row', 'tend'))}</td>")
                rows.append("<tr>" + "".join(tds) + "</tr>")
            i += 1; h = t.get("head", 0)
            return "<table><colgroup>" + "".join(f"<col style='width:{t['w'].get(c, 0)}pt'>" for c in range(t["C"])) + "</colgroup><thead>" + "".join(rows[:h]) + "</thead><tbody>" + "".join(rows[h:]) + "</tbody></table>"
        body = flow(())
        d = self.doc; m = lambda k: d.get(k, {"magnitude": 72})["magnitude"]
        w, h = (d["pageSize"][k]["magnitude"] for k in ("width", "height")) if "pageSize" in d else (612, 792)
        if d.get("documentFormat", {}).get("documentMode") == "PAGELESS": h = 1190
        return f"""<!doctype html><html lang=ko><meta charset=utf-8><style>@page{{size:{w}pt {h}pt;margin:{m('marginTop')}pt {m('marginRight')}pt {m('marginBottom')}pt {m('marginLeft')}pt}}
body{{margin:0;{CSS_FONT}}}p{{position:relative;word-break:keep-all;overflow-wrap:anywhere;white-space:pre-wrap}}table{{border-collapse:collapse;table-layout:fixed;width:100%}}tr{{break-inside:avoid}}
.chip{{border-radius:9pt;padding:.5pt 6pt;white-space:nowrap}}.who{{display:inline-block;width:7pt;height:7pt;border-radius:50%;background:#9aa0a6;margin-right:3pt}}.mark{{position:absolute;white-space:nowrap}}.box{{display:inline-block;width:8pt;height:8pt;border:1pt solid #5f6368;border-radius:1.5pt;vertical-align:-1pt}}</style>{body}"""


# ── Sheets ──────────────────────────────────────────────────────────────────────────────────
def col_name(n):
    s = ""; n += 1
    while n: n, r = divmod(n - 1, 26); s = chr(65 + r) + s
    return s


def shift(formula, dr, dc):
    """조건부 서식 수식의 상대 주소를 칸 위치만큼 옮긴다."""
    def one(m):
        if m[0].startswith('"'): return m[0]
        c = 0
        for ch in m[2]: c = c * 26 + ord(ch) - 64
        return m[1] + (m[2] if m[1] else col_name(c - 1 + dc)) + m[3] + (m[4] if m[3] else str(int(m[4]) + dr))
    return re.sub(r'"[^"]*"|(?<![A-Za-z0-9_가-힣$])(\$?)([A-Z]{1,3})(\$?)(\d+)(?![\d(])', one, formula)


def to_excel(f, today):
    """Sheets에만 있는 문법을 GridCraft가 아는 Excel 문법으로: 열린 범위, 여러 조건 FILTER, 범위 기준 SORT, ARRAY_CONSTRAIN, SPARKLINE."""
    f = re.sub(r'"[^"]*"|(\$?[A-Z]{1,3}\$?\d+:\$?[A-Z]{1,3})(?![\d$A-Z(])', lambda m: m[1] + "600" if m[1] else m[0], f)
    if today: f = f.replace("TODAY()", "DATE({},{},{})".format(*map(int, today.split("-"))))
    names, out, i = "ARRAY_CONSTRAIN|SPARKLINE|FILTER|SORT|ARRAYFORMULA", "", 0
    while i < len(f):
        m = re.compile(rf'(?<![A-Za-z_.])({names})\(').match(f, i)
        if f[i] == '"': j = f.index('"', i + 1) + 1; out += f[i:j]; i = j; continue
        if not m: out += f[i]; i += 1; continue
        depth, q, start, args, j = 0, False, m.end(), [], m.end()
        while True:
            ch = f[j]
            if ch == '"': q = not q
            elif not q:
                if ch in "({": depth += 1
                elif ch in ")}" and depth: depth -= 1
                elif ch == ")": args.append(f[start:j]); break
                elif ch == "," and not depth: args.append(f[start:j]); start = j + 1
            j += 1
        a = [to_excel(x, None).lstrip("=") if x else x for x in args]; i = j + 1
        if m[1] == "ARRAY_CONSTRAIN": out += f"TAKE({a[0]},{a[1]},{a[2]})"
        elif m[1] == "ARRAYFORMULA": out += f"({a[0]})"
        elif m[1] == "FILTER": out += f"FILTER({a[0]}," + "*".join(f"({x})" for x in a[1:]) + ")"
        elif m[1] == "SORT":
            way = -1 if len(a) > 2 and a[2].upper() == "FALSE" else 1
            out += f"SORT({a[0]})" if len(a) == 1 else f"SORT({a[0]},{a[1]},{way})" if a[1].isdigit() else f"SORTBY({a[0]},{a[1]},{way})"
        else:
            opts = [o.split(",", 1) for o in a[1].strip("{}").split(";")] if len(a) > 1 else []
            out += f'"SPARK:"&TEXTJOIN("|",FALSE,{a[0]})&"#' + "".join(f';{k.strip(chr(34))}="&{v}&"' for k, v in opts) + '"'
    return out


class SheetSim:
    def __init__(self, props, today=None):
        self.sheets = {p["properties"]["sheetId"]: dict(p["properties"], v={}, f={}, w={}, h={}, borders={}, merges=[], cf=[], charts=[], dv={}) for p in props["sheets"]}
        self.today = today

    def box(self, g):
        s = self.sheets[g["sheetId"]]; q = s["gridProperties"]
        r0, r1, c0, c1 = g.get("startRowIndex", 0), g.get("endRowIndex", q["rowCount"]), g.get("startColumnIndex", 0), g.get("endColumnIndex", q["columnCount"])
        if not (0 <= r0 < r1 <= q["rowCount"] and 0 <= c0 < c1 <= q["columnCount"]): raise Bad(f"{s['title']}: range {g} is outside the {q['rowCount']}x{q['columnCount']} grid")
        return s, range(r0, r1), range(c0, c1)

    def run(self, requests):
        for n, r in enumerate(requests):
            (verb, a), = r.items()
            try: getattr(self, "do_" + verb)(a)
            except Bad as e: raise Bad(f"requests[{n}].{verb}: {e}") from None
        return self

    def do_updateSpreadsheetProperties(self, a): pass
    def do_updateDimensionProperties(self, a):
        g = a["range"]; s = self.sheets[g["sheetId"]]; d = s["w" if g["dimension"] == "COLUMNS" else "h"]
        for i in range(g["startIndex"], g["endIndex"]): d[i] = a["properties"]["pixelSize"]
    def do_updateCells(self, a):
        at = a["start"]; s = self.sheets[at["sheetId"]]; q = s["gridProperties"]
        for r, row in enumerate(a["rows"]):
            for c, x in enumerate(row["values"]):
                if at["rowIndex"] + r >= q["rowCount"] or at["columnIndex"] + c >= q["columnCount"]: raise Bad(f"{s['title']}: cell is outside the grid")
                v = x.get("userEnteredValue"); s["v"][at["rowIndex"] + r, at["columnIndex"] + c] = next(iter(v.values())) if v else None
    def do_repeatCell(self, a):
        s, rs, cs_ = self.box(a["range"]); f = a["cell"]["userEnteredFormat"]; whole = "startRowIndex" not in a["range"] and "startColumnIndex" not in a["range"]
        if whole: s["base"] = f; return
        for r in rs:
            for c in cs_:
                d = s["f"].setdefault((r, c), {})
                for k, v in f.items(): d[k] = {**d.get(k, {}), **v} if k == "textFormat" else v
    def do_updateBorders(self, a):
        s, rs, cs_ = self.box(a["range"])
        for r in rs:
            for c in cs_:
                b = s["borders"]
                if "top" in a and r == rs[0]: b[r, c, "t"] = a["top"]; b.pop((r - 1, c, "b"), None)
                if "bottom" in a and r == rs[-1]: b[r, c, "b"] = a["bottom"]
                if "innerHorizontal" in a and r != rs[-1]: b[r, c, "b"] = a["innerHorizontal"]
                if "innerVertical" in a and c != cs_[-1]: b[r, c, "r"] = a["innerVertical"]
    def do_mergeCells(self, a):
        s, rs, cs_ = self.box(a["range"])
        if any(set(rs) & set(m[0]) and set(cs_) & set(m[1]) for m in s["merges"]): raise Bad(f"{s['title']}: merged ranges overlap")
        s["merges"].append((rs, cs_))
    def do_addTable(self, a):
        t = a["table"]; s, rs, cs_ = self.box(t["range"]); heads = [s["v"].get((rs[0], c)) for c in cs_]
        if heads != [c["columnName"] for c in t["columnProperties"]] or len(set(heads)) != len(heads): raise Bad(f"{t['name']}: column names must equal the unique header cells")
        if any(set(rs) & set(m[0]) and set(cs_) & set(m[1]) for m in s["merges"]): raise Bad(f"{t['name']}: a table cannot contain merged cells")
    def do_setDataValidation(self, a):
        s, rs, cs_ = self.box(a["range"]); k = a["rule"]["condition"]["type"]
        for r in rs:
            for c in cs_: s["dv"][r, c] = "check" if k == "BOOLEAN" else a["rule"].get("customUiMode", "ARROW") if a["rule"].get("showCustomUi") else ""
    def do_addConditionalFormatRule(self, a):
        if "!" in re.sub(r"INDIRECT\([^)]*\)|\"[^\"]*\"", "", a["rule"]["booleanRule"]["condition"]["values"][0]["userEnteredValue"]): raise Bad("a conditional format can reach another sheet only through INDIRECT")
        for g in a["rule"]["ranges"]: s, rs, cs_ = self.box(g); s["cf"].insert(a["index"], (rs, cs_, a["rule"]["booleanRule"]))
    def do_addChart(self, a):
        o = a["chart"]["position"]["overlayPosition"]; self.sheets[o["anchorCell"]["sheetId"]]["charts"].append((o, a["chart"]["spec"]))
    def do_addProtectedRange(self, a): self.box(a["protectedRange"]["range"])
    def do_addDimensionGroup(self, a): pass

    def evaluate(self):
        """수식을 값으로. 조건부 서식 수식도 칸마다 계산한다(각 시트의 먼 오른쪽 열에 놓고)."""
        import openpyxl
        wb, script, where, far = openpyxl.Workbook(), [], {}, 300
        wb.remove(wb.active)
        put = lambda t, r, c, f: script.append("cell.set=" + json.dumps({"sheet": t, "cell": f"{col_name(c)}{r + 1}", "input": to_excel(f, self.today)}, ensure_ascii=False))
        for s in self.sheets.values(): wb.create_sheet(s["title"])
        for i, s in self.sheets.items():
            ws, t = wb[s["title"]], s["title"]
            for (r, c), v in s["v"].items():
                if isinstance(v, str) and v.startswith("="): put(t, r, c, v)
                elif v is not None: ws.cell(r + 1, c + 1, v)
            used = 1 + max([r for (r, c), v in s["v"].items() if v is not None] + [0]); n = 0
            for rs, cs_, rule in s["cf"]:
                f = rule["condition"]["values"][0]["userEnteredValue"]
                for r in rs:
                    if r >= used + 5: break
                    for c in cs_: where[t, n // 100, far + n % 100] = (i, r, c, rule["format"]); put(t, n // 100, far + n % 100, shift(f, r - rs[0], c - cs_[0])); n += 1
        with tempfile.TemporaryDirectory() as d:
            wb.save(f"{d}/a.xlsx"); pathlib.Path(f"{d}/s.jsonl").write_text("\n".join(script), encoding="utf-8")
            run = subprocess.run(["gridcraft-cli", "run", "--in", f"{d}/a.xlsx", "--script", f"{d}/s.jsonl", "--out", f"{d}/b.xlsx", "--quiet"], capture_output=True, text=True)
            if run.returncode: raise Bad("GridCraft: " + (run.stderr or run.stdout)[-300:])
            out = openpyxl.load_workbook(f"{d}/b.xlsx", data_only=True)
        import datetime as dt
        num = lambda v: (v - dt.datetime(1899, 12, 30)).total_seconds() / 86400 if isinstance(v, dt.datetime) else v
        vals, cf, self.errors = {}, {}, []
        for s in self.sheets.values():
            t = s["title"]; vals[t] = {}
            for row in out[t].iter_rows():
                for x in row:
                    if x.value in (None, ""): continue
                    if (t, x.row - 1, x.column - 1) in where: continue
                    vals[t][x.row - 1, x.column - 1] = num(x.value)
                    if isinstance(x.value, str) and re.match(r"#[A-Z/0]+[!?A]", x.value): self.errors.append(f"{t}!{x.coordinate}: {x.value}")
        for (t, r, c), (i, rr, cc, f) in sorted(where.items(), key=lambda x: (x[0][0], x[0][1], x[0][2])):
            v = out[t].cell(r + 1, c + 1).value
            if isinstance(v, str) and v.startswith("#"): self.errors.append(f"{t} 조건부 서식 {col_name(cc)}{rr + 1}: {v}")
            elif v:
                for k, x in f.items(): cf.setdefault((i, rr, cc), {}).setdefault(k, x)
        return vals, cf

    def html(self):
        vals, cf = self.evaluate()
        pages = []
        for i, s in self.sheets.items():
            if s.get("hidden"): continue
            V = vals.get(s["title"], {}); q = s["gridProperties"]; C = q["columnCount"]
            X = [0]; [X.append(X[-1] + s["w"].get(c, 100)) for c in range(C)]
            last = max([r for r, c in V] + [r for r, c, k in s["borders"] if r < 400] + [0]) + 1
            bottom = 0
            Y = [0]; [Y.append(Y[-1] + s["h"].get(r, 21)) for r in range(q["rowCount"])]
            for o, _ in s["charts"]: bottom = max(bottom, Y[o["anchorCell"]["rowIndex"]] + o["heightPixels"] + 12)
            H = max(Y[min(last + 1, q["rowCount"])], bottom)
            H = min(H, 1700)
            hidden = {(r, c) for rs, cs_ in s["merges"] for r in rs for c in cs_ if (r, c) != (rs[0], cs_[0])}
            span = {(rs[0], cs_[0]): (len(rs), len(cs_)) for rs, cs_ in s["merges"]}
            out = []
            for r in range(q["rowCount"]):
                if Y[r] >= H: break
                for c in range(C):
                    if (r, c) in hidden: continue
                    f = {**s.get("base", {}), **s["f"].get((r, c), {})}; f["textFormat"] = {**s.get("base", {}).get("textFormat", {}), **s["f"].get((r, c), {}).get("textFormat", {})}
                    k = cf.get((i, r, c), {}); f = {**f, **{a: b for a, b in k.items() if a != "textFormat"}}; f["textFormat"] = {**f["textFormat"], **k.get("textFormat", {})}
                    rs, cc = span.get((r, c), (1, 1)); v = V.get((r, c)); w, h = X[c + cc] - X[c], Y[r + rs] - Y[r]
                    bg = css_color(f.get("backgroundColorStyle")); b = [s["borders"].get((r + (rs - 1 if side == "b" else 0), c, side)) for side in "tb"] + [s["borders"].get((r, c + cc - 1, "r"))]
                    if v is None and not bg and not any(b) and (r, c) not in s["dv"]: continue
                    pad = f.get("padding", {}); css = f"padding-left:{pad.get('left', 4)}px;padding-right:{pad.get('right', 4)}px;left:{X[c]}px;top:{Y[r]}px;width:{w}px;height:{h}px;" + (f"background:{bg};" if bg else "")
                    for side, x in zip(("top", "bottom", "right"), b):
                        if x: css += f"border-{side}:{2 if 'MEDIUM' in x['style'] else 1}px solid {css_color(x['colorStyle'])};"
                    inner, dv = "", s["dv"].get((r, c))
                    if dv == "check" and (isinstance(v, bool)): inner = f"<span class=ck>{'☑' if v else '☐'}</span>"; css += "justify-content:center;"
                    elif isinstance(v, str) and v.startswith("SPARK:"): inner = self.spark(v[6:], w - 8, h - 8)
                    elif v is not None:
                        tf = f["textFormat"]; num = isinstance(v, (int, float)) and not isinstance(v, bool)
                        al = f.get("horizontalAlignment") or ("RIGHT" if num else "LEFT")
                        css += f"justify-content:{dict(LEFT='flex-start', CENTER='center', RIGHT='flex-end')[al]};text-align:{al.lower()};font-size:{tf.get('fontSize', 10) * 4 / 3:.1f}px;color:{css_color(tf.get('foregroundColorStyle')) or '#000'};font-weight:{700 if tf.get('bold') else 400};"
                        css += {"TOP": "align-items:flex-start;"}.get(f.get("verticalAlignment"), "")
                        free = al == "LEFT" and not num and all(V.get((r, x)) is None for x in range(c + cc, min(c + cc + 1, C)))
                        free = free or al == "RIGHT" and not num and c and V.get((r, c - 1)) is None
                        css += "white-space:pre-wrap;overflow:hidden;line-height:1.35;" if f.get("wrapStrategy") == "WRAP" else "z-index:2;" if free and f.get("wrapStrategy") != "CLIP" else "overflow:hidden;"
                        t = esc(self.fmt_value(v, f)); inner = f"<span class=chip>{t} ▾</span>" if dv == "CHIP" else f"<span>{t}{' <small>▾</small>' if dv == 'ARROW' else ''}</span>"
                    out.append(f"<div class=c style=\"{css}\">{inner}</div>")
            for o, spec in s["charts"]:
                a = o["anchorCell"]; out.append(f"<div class=ch style='left:{X[a['columnIndex']] + 2}px;top:{Y[a['rowIndex']] + 2}px;width:{o['widthPixels']}px;height:{o['heightPixels']}px'>{self.chart(spec, vals, o['widthPixels'], o['heightPixels'])}</div>")
            W = X[-1] + 20
            pages.append((W, H + 40, f"<div class=tab>{esc(s['title'])}</div>" + "".join(out)))
        css = "".join(f"@page p{n}{{size:{w}px {h}px;margin:0}}.p{n}{{page:p{n};width:{w}px;height:{h - 1}px}}" for n, (w, h, _) in enumerate(pages))
        if self.errors: print("수식 오류:", *self.errors[:20], sep="\n  ", file=sys.stderr)
        return f"""<!doctype html><html lang=ko><meta charset=utf-8><style>{css}body{{margin:0;{CSS_FONT}}}section{{position:relative;overflow:hidden;break-after:page}}
.c{{position:absolute;box-sizing:border-box;padding:2px 4px;display:flex;align-items:center;white-space:nowrap}}.ch{{position:absolute;box-sizing:border-box;background:#fff;border:1px solid #d9dde3}}
.chip{{background:#e8eaed;border-radius:9px;padding:1px 8px}}.ck{{font-size:17px;color:#5f6368}}small{{opacity:.6;font-size:.75em}}.tab{{position:absolute;right:10px;top:8px;font-size:11px;color:#9aa0a6}}</style>""" + "".join(f"<section class=p{n}>{b}</section>" for n, (_, _, b) in enumerate(pages))

    def fmt_value(self, v, f):
        if isinstance(v, bool): return "TRUE" if v else "FALSE"
        if not isinstance(v, (int, float)): return str(v)
        pat = (f.get("numberFormat") or {}).get("pattern")
        if not pat: return f"{v:g}" if abs(v) < 1e6 else f"{v:.0f}"
        return num_text(v, pat)

    def spark(self, s, w, h):
        data, _, opts = s.partition("#;"); d = [float(x or 0) for x in data.split("|")]; o = dict(x.split("=", 1) for x in opts.split(";"))
        if o.get("charttype") == "bar":
            m = float(o.get("max") or max(sum(d), 1e-9)) or 1; x, out = 0, ""
            for n, v in enumerate(d): k = min(max(v / m, 0), 1) * w; out += f"<rect x={x} y={h * .22} width={k} height={h * .56} fill='{o.get(f'color{n + 1}', '#ccc')}'/>"; x += k
        elif o.get("charttype") == "column":
            m = max(d + [1e-9]); bw = w / max(len(d), 1); out = "".join(f"<rect x={n * bw + 1} y={h - max(v, 0) / m * h} width={bw - 2} height={max(v, 0) / m * h} fill='{o.get('lastcolor') if n == len(d) - 1 and o.get('lastcolor') else o.get('color')}'/>" for n, v in enumerate(d))
        else:
            lo, hi = min(d + [0] if not d else d), max(d + [1e-9] if not d else d); pts = " ".join(f"{n / max(len(d) - 1, 1) * w},{h - 3 - (v - lo) / ((hi - lo) or 1) * (h - 6)}" for n, v in enumerate(d)); out = f"<polyline points='{pts}' fill=none stroke='{o.get('color')}' stroke-width={o.get('linewidth', 1.5)} />"
        return f"<svg width={w} height={h}>{out}</svg>"

    def series(self, src, vals):
        g = src["sourceRange"]["sources"][0]; s, rs, cs_ = self.box(g); V = vals[s["title"]]
        return [(V.get((r, c)), s["f"].get((r, c), {})) for r in rs for c in cs_]

    def chart(self, spec, vals, w, h):
        head = f"<text x=14 y=24 font-size=14.5 font-weight=700 fill='#1b2430'>{esc(spec['title'])}</text>"
        if "pieChart" in spec:
            p = spec["pieChart"]; lab, val = self.series(p["domain"], vals)[1:], self.series(p["series"], vals)[1:]
            data = [(self.fmt_value(a[0], a[1]), b[0]) for a, b in zip(lab, val) if a[0] is not None and isinstance(b[0], (int, float)) and b[0] > 0]; tot = sum(v for _, v in data) or 1
            import math
            cx, cy, R, ang, out, pal = w * .34, h * .56, min(w * .28, h * .36), -math.pi / 2, "", ["#1F5FBF", "#8C96A3", "#1E8A5A", "#D08A00", "#C0392B", "#6B7785"]
            for n, (l, v) in enumerate(data):
                a2 = ang + v / tot * 2 * math.pi - 1e-4; out += f"<path d='M{cx + R * math.cos(ang)},{cy + R * math.sin(ang)}A{R},{R} 0 {int(v / tot > .5)} 1 {cx + R * math.cos(a2)},{cy + R * math.sin(a2)}' stroke='{pal[n % 6]}' stroke-width={R * .45} fill=none /><text x={w * .68} y={h * .3 + n * 22} font-size=12 fill='#444'><tspan fill='{pal[n % 6]}'>● </tspan>{esc(l)} {v / tot:.0%}</text>"; ang = a2
            return f"<svg width={w} height={h}>{head}{out}</svg>"
        b = spec["basicChart"]; dom = self.series(b["domains"][0]["domain"], vals)
        names = [self.fmt_value(v, f) if v is not None else "" for v, f in dom[1:]]
        S = []
        for s in b["series"]:
            x = self.series(s["series"], vals); S.append(dict(name=str(x[0][0] or ""), v=[y if isinstance(y, (int, float)) else None for y, _ in x[1:]], f=x[1][1] if len(x) > 1 else {}, color=css_color(s["colorStyle"]), type=s.get("type", b["chartType"]), lab="dataLabel" in s, base=(s.get("dataLabel") or {}).get("placement") == "INSIDE_BASE", over={o["index"]: css_color(o["colorStyle"]) for o in s.get("styleOverrides", [])}))
        while names and not names[-1] and all(s["v"][-1] in (None, 0) for s in S): names.pop(); [s["v"].pop() for s in S]
        n = max(len(names), 1); stacked, horiz = "stackedType" in b, b["chartType"] == "BAR"
        if b.get("stackedType") == "PERCENT_STACKED":
            for i in range(len(names)):
                tot = sum(s["v"][i] or 0 for s in S) or 1
                for s in S: s["v"][i] = (s["v"][i] or 0) / tot; s["f"] = {"numberFormat": {"pattern": "0%"}}
        bars = [s for s in S if s["type"] in ("COLUMN", "BAR")]
        tops = [sum((s["v"][i] or 0) for s in bars) for i in range(len(names))] if stacked else [v or 0 for s in S for v in s["v"]]
        mx = max(tops + [v or 0 for s in S if s not in bars for v in s["v"]] + [1e-9]); import math
        step = 10 ** math.floor(math.log10(mx / 4)); step = next(step * k for k in (1, 2, 2.5, 5, 10) if step * k * 4.6 >= mx); ticks = [step * k for k in range(int(mx * 1.06 / step) + 2) if b.get("stackedType") != "PERCENT_STACKED" or step * k <= 1]; top = 1 if b.get("stackedType") == "PERCENT_STACKED" else ticks[-1]
        lab = lambda v, s: self.fmt_value(v, s["f"])
        L = max([11 * len(x) for x in names] + [30]) + 16 if horiz else max(len(lab(top, S[0])) * 7 + 22, 40)
        L = min(L, w * .4); T, B, Rr = (62 if len(S) > 1 else 44), h - (20 if horiz else 34), w - (34 if horiz else 16); out = head
        if len(S) > 1 and b.get("legendPosition") != "NO_LEGEND":
            x = L
            for s in S: out += f"<rect x={x} y=36 width=10 height=10 fill='{s['color']}'/><text x={x + 15} y=45.5 font-size=11.5 fill='#5b6675'>{esc(s['name'])}</text>"; x += 34 + 11 * len(s["name"])
        if horiz:
            bh = (B - T) / n
            for t in ticks: X = L + t / top * (Rr - L); out += f"<line x1={X} x2={X} y1={T} y2={B} stroke='#e6e9ee'/><text x={X} y={B + 15} font-size=10.5 text-anchor=middle fill='#7a8494'>{lab(t, S[0])}</text>"
            for i, nm in enumerate(names):
                out += f"<text x={L - 6} y={T + bh * i + bh / 2 + 4} font-size=11.5 text-anchor=end fill='#444'>{esc(nm)}</text>"; x = L
                for j, s in enumerate(bars):
                    v = s["v"][i] or 0; bw = v / top * (Rr - L); hh = bh * .62 / (1 if stacked else len(bars)); y = T + bh * i + bh * .19 + (0 if stacked else hh * j)
                    out += f"<rect x={x if stacked else L} y={y} width={bw} height={hh} fill='{s['over'].get(i, s['color'])}'/>"
                    if s["lab"] and v: out += f"<text x={(x + bw / 2) if stacked else L + bw + 5} y={y + hh / 2 + 4} font-size=11 {'text-anchor=middle fill=#fff' if stacked else ''}>{lab(v, s)}</text>"
                    x += bw
            return f"<svg width={w} height={h}>{out}</svg>"
        Yp = lambda v: B - v / top * (B - T); bw = (Rr - L) / n
        for t in ticks: out += f"<line x1={L} x2={Rr} y1={Yp(t)} y2={Yp(t)} stroke='#e6e9ee'/><text x={L - 6} y={Yp(t) + 4} font-size=10.5 text-anchor=end fill='#7a8494'>{lab(t, S[0])}</text>"
        skip = math.ceil(max([7 * len(x) for x in names] + [1]) / bw)
        for i, nm in enumerate(names):
            if i % skip == 0: out += f"<text x={L + bw * i + bw / 2} y={B + 17} font-size=11 text-anchor=middle fill='#5b6675'>{esc(nm)}</text>"
            y0 = 0
            for j, s in enumerate(bars):
                v = s["v"][i] or 0; ww = bw * .62 / (1 if stacked else len(bars)); x = L + bw * i + bw * .19 + (0 if stacked else ww * j)
                out += f"<rect x={x} y={Yp(y0 + v)} width={ww} height={max(B - Yp(v), 0)} fill='{s['over'].get(i, s['color'])}'/>"
                if s["lab"] and v: out += f"<text x={x + ww / 2} y={(Yp(y0 + v / 2) + 4) if stacked else B - 7 if s['base'] else Yp(v) - 5} font-size=10.5 text-anchor=middle fill='{'#fff' if stacked or i in s['over'] and s['base'] else '#333'}'>{lab(v, s)}</text>"
                if stacked: y0 += v
        for s in S:
            if s in bars: continue
            pts = [(L + bw * i + bw / 2, Yp(v), v) for i, v in enumerate(s["v"]) if v is not None and i < n]
            if s["type"] == "AREA" and pts: out += f"<polygon points='{pts[0][0]},{B} " + " ".join(f"{x},{y}" for x, y, _ in pts) + f" {pts[-1][0]},{B}' fill='{s['color']}' opacity=.25 />"
            out += f"<polyline points='{' '.join(f'{x},{y}' for x, y, _ in pts)}' fill=none stroke='{s['color']}' stroke-width=2 />" + "".join(f"<circle cx={x} cy={y} r=3 fill='{s['color']}'/>" + (f"<text x={x} y={y - 8} font-size=10.5 text-anchor=middle>{lab(v, s)}</text>" if s["lab"] else "") for x, y, v in pts)
        return f"<svg width={w} height={h}>{out}</svg>"


def num_text(v, pat):
    """Sheets 숫자·날짜 서식의 흔한 부분."""
    import datetime as dt
    if re.search("[ymd]", re.sub('"[^"]*"', "", pat)):
        d = dt.datetime(1899, 12, 30) + dt.timedelta(days=v); wd = "월화수목금토일"[d.weekday()]
        table = dict(yyyy=f"{d.year}", yy=f"{d.year % 100:02d}", mm=f"{d.month:02d}", m=str(d.month), dddd=wd + "요일", ddd=wd, dd=f"{d.day:02d}", d=str(d.day))
        return re.sub(r'"([^"]*)"|yyyy|yy|mm|m|dddd|ddd|dd|d', lambda m: m[1] if m[1] is not None else table[m[0]], pat)
    parts = pat.split(";"); part = parts[1] if v < 0 and len(parts) > 1 else parts[2] if v == 0 and len(parts) > 2 else parts[0]
    m = re.search(r"[#0][#0,.]*%?", part)
    if not m: return part.replace('"', "")
    dec = len(re.sub("[^0#]", "", m[0].split(".")[1])) if "." in m[0] else 0; pct = m[0].endswith("%"); scale = len(re.search(r",*(?=%?$)", m[0])[0])
    t = f"{abs(v) * (100 if pct else 1) / 1000 ** scale:{',' if ',' in m[0] else ''}.{dec}f}" + ("%" if pct else "")
    return ("-" if v < 0 and len(parts) < 2 else "") + (part[:m.start()] + t + part[m.end():]).replace('"', "")


# ── Slides ──────────────────────────────────────────────────────────────────────────────────
class SlideSim:
    """요청을 720x405pt 화면에 그린다."""

    def __init__(self, created=None):
        self.scheme = dict(DARK1="#000000", LIGHT1="#ffffff"); self.slides, self.obj, self.title = [], {}, {"x": 24.5, "y": 35, "w": 671, "h": 45, "s": {"fontSize": {"magnitude": 28}}}
        self.layouts = {x["objectId"]: x for x in (created or {}).get("layouts", [])}; self.known = {e["objectId"]: e for g in ("layouts", "masters") for x in (created or {}).get(g, []) for e in x.get("pageElements", [])}
        self.known |= {x["objectId"]: x for g in ("layouts", "masters", "slides") for x in (created or {}).get(g, [])}

    def color(self, o):
        o = (o or {}).get("opaqueColor", o) or {}
        return self.scheme.get(o["themeColor"], "#f0f") if "themeColor" in o else css_color(o)

    def run(self, requests):
        for n, r in enumerate(requests):
            (verb, a), = r.items()
            for k in ("objectId",):
                if k in a and verb not in ("createSlide", "createShape", "createLine", "createTable", "createSheetsChart", "createImage") and a[k] not in self.obj and a[k] not in self.known: raise Bad(f"requests[{n}].{verb}: no object {a[k]}")
                if k in a and verb.startswith("create") and (a[k] in self.obj or not 5 <= len(a[k]) <= 50): raise Bad(f"requests[{n}].{verb}: object id {a[k]} is taken or not 5-50 characters")
            try: getattr(self, "do_" + verb)(a)
            except Bad as e: raise Bad(f"requests[{n}].{verb}: {e}") from None
        return self

    def do_updatePageProperties(self, a):
        p = a["pageProperties"]
        if "colorScheme" in p: self.scheme = {c["type"]: css_color({"rgbColor": c["color"]}) for c in p["colorScheme"]["colors"]}
        else: self.obj[a["objectId"]]["bg"] = p["pageBackgroundFill"]["solidFill"]["color"]
    def do_updatePageElementTransform(self, a):
        if a["objectId"] not in self.known: size, box = {"width": {"magnitude": 3000000}, "height": {"magnitude": 3000000}}, self.obj[a["objectId"]]
        else: size, box = self.known[a["objectId"]]["size"], self.title
        t = a["transform"]; box.update(x=t["translateX"] / 12700, y=t["translateY"] / 12700, w=size["width"]["magnitude"] * t["scaleX"] / 12700, h=size["height"]["magnitude"] * t["scaleY"] / 12700)
    def do_deleteObject(self, a): pass
    def do_createSlide(self, a):
        s = {"k": "slide", "id": a["objectId"], "items": [], "bg": None}; self.slides.append(s); self.obj[a["objectId"]] = s
        for m in a.get("placeholderIdMappings", []): e = {"k": "shape", "type": "TEXT_BOX", **{k: self.title[k] for k in "xywh"}, "t": [], "p": {}, "f": {}, "base": self.title["s"]}; self.obj[m["objectId"]] = e; s["items"].append(e)
    def add(self, a, **kw):
        e = a["elementProperties"]; page = self.obj.get(e["pageObjectId"])
        if page is None: raise Bad(f"no page {e['pageObjectId']}")
        o = {"x": e["transform"]["translateX"], "y": e["transform"]["translateY"], "w": e["size"]["width"]["magnitude"], "h": e["size"]["height"]["magnitude"], **kw}
        if o["x"] < -8 or o["y"] < -8 or o["x"] + o["w"] > 728 or o["y"] + o["h"] > 414: print(f"화면 밖: {a['objectId']}", file=sys.stderr)
        page["items"].append(o); self.obj[a["objectId"]] = o
    def do_createShape(self, a): self.add(a, k="shape", type=a["shapeType"], t=[], p={}, f={})
    def do_createLine(self, a): self.add(a, k="line", f={})
    def do_createSheetsChart(self, a): self.add(a, k="note", text="Sheets 차트(연결됨)")
    def do_createImage(self, a): self.add(a, k="note", text="이미지")
    def do_createTable(self, a): self.add(a, k="table", R=a["rows"], C=a["columns"], cells={(r, c): {"t": [], "p": {}, "f": {}, "b": {}} for r in range(a["rows"]) for c in range(a["columns"])}, cw={}, rh=30)
    def target(self, a):
        if a["objectId"] in self.known and a["objectId"] not in self.obj: return None
        o = self.obj[a["objectId"]]
        if "cellLocation" in a: return o["cells"][a["cellLocation"]["rowIndex"], a["cellLocation"]["columnIndex"]]
        return o
    def do_insertText(self, a):
        o = self.target(a)
        if o is None: raise Bad("text goes to a slide, not a layout")
        o["t"] = [[c, {}] for c in a["text"].replace("\v", "\n")]
    def do_updateTextStyle(self, a):
        o = self.target(a); s = {k: a["style"].get(k) for k in a["fields"].split(",")}
        if o is None:
            if self.known[a["objectId"]].get("shape", {}).get("placeholder", {}).get("type") == "TITLE" and "fontSize" in s: self.title["s"] = s
            return
        r = a["textRange"]
        if r["type"] == "ALL" and not o["t"]: raise Bad("the shape has no text")
        if r["type"] == "FIXED_RANGE" and r["endIndex"] > sum(1 + (ord(c) > 0xffff) for c, _ in o["t"]): raise Bad("text range is past the end")
        lo, hi = (0, len(o["t"])) if r["type"] == "ALL" else (r["startIndex"], r["endIndex"])
        for x in o["t"][lo:hi]: x[1] = {**x[1], **s}
    def do_updateParagraphStyle(self, a): self.target(a)["p"] = a["style"]
    def do_updateShapeProperties(self, a):
        o = self.obj.get(a["objectId"])
        if o: o["f"] = {**o["f"], **a["shapeProperties"]}
    def do_updateLineProperties(self, a): self.obj[a["objectId"]]["f"] = a["lineProperties"]
    def do_updateTableColumnProperties(self, a):
        for c in a["columnIndices"]:
            if a["tableColumnProperties"]["columnWidth"]["magnitude"] < 32: raise Bad("a column is at least 32pt wide")
            self.obj[a["objectId"]]["cw"][c] = a["tableColumnProperties"]["columnWidth"]["magnitude"]
    def do_updateTableRowProperties(self, a): self.obj[a["objectId"]]["rh"] = a["tableRowProperties"]["minRowHeight"]["magnitude"]
    def cells(self, a):
        t, g = self.obj[a["objectId"]], a["tableRange"]; r0, c0 = g["location"]["rowIndex"], g["location"]["columnIndex"]
        if r0 + g["rowSpan"] > t["R"] or c0 + g["columnSpan"] > t["C"]: raise Bad("the range is outside the table")
        return t, r0, c0, g["rowSpan"], g["columnSpan"]
    def do_updateTableCellProperties(self, a):
        t, r0, c0, rs, cs_ = self.cells(a)
        for r in range(r0, r0 + rs):
            for c in range(c0, c0 + cs_): t["cells"][r, c]["f"].update(a["tableCellProperties"])
    def do_updateTableBorderProperties(self, a):
        t, r0, c0, rs, cs_ = self.cells(a); p, pos = a["tableBorderProperties"], a["borderPosition"]
        fill = p["tableBorderFill"]["solidFill"]; css = None if fill.get("alpha") == 0 else f"{p['weight']['magnitude']}pt solid {self.color(fill['color'])}"
        for r in range(r0, r0 + rs):
            for c in range(c0, c0 + cs_):
                b = t["cells"][r, c]["b"]
                if pos == "ALL": b.update(top=css, bottom=css)
                if pos == "TOP" and r == r0 or pos == "INNER_HORIZONTAL" and r > r0: b["top"] = css; r and t["cells"][r - 1, c]["b"].update(bottom=css)
                if pos == "BOTTOM" and r == r0 + rs - 1 or pos == "INNER_HORIZONTAL" and r < r0 + rs - 1: b["bottom"] = css

    def text(self, o):
        out, run, cur = "", "", None
        css = lambda s: f"font-weight:{700 if s.get('bold') else 400};font-size:{(s.get('fontSize') or {'magnitude': 14})['magnitude']}pt;color:{self.color(s.get('foregroundColor')) or self.scheme['DARK1']}"
        for c, s in o["t"] + [["", None]]:
            s = {**o.get("base", {}), **(s or {})} if s is not None else None
            if s != cur:
                if run: out += f"<span style='{css(cur)}'>{esc(run)}</span>"
                run, cur = "", s
            run += c
        p = o["p"]; size = max([((x[1].get("fontSize") or o.get("base", {}).get("fontSize") or {"magnitude": 14})["magnitude"]) for x in o["t"]] or [10])
        return f"<div style='font-size:{size}pt;line-height:{1.448 * p.get('lineSpacing', 100) / 100:.3f};text-align:{dict(CENTER='center', END='right').get(p.get('alignment'), 'left')};white-space:pre-wrap;word-break:keep-all;overflow-wrap:anywhere;width:100%'>{out}</div>"

    def html(self):
        pages = ""
        for s in self.slides:
            body = ""
            for o in s["items"]:
                box = f"left:{o['x']}pt;top:{o['y']}pt;width:{o['w']}pt;height:{o['h']}pt;"
                if o["k"] == "shape":
                    fill = self.color(((o["f"].get("shapeBackgroundFill") or {}).get("solidFill") or {}).get("color")); border = o["f"].get("outline", {}).get("weight")
                    al = dict(MIDDLE="center", BOTTOM="flex-end").get(o["f"].get("contentAlignment"), "flex-start")
                    body += f"<div class=e style='{box}{f'background:{fill};' if fill else ''}{'border-radius:50%;' if o['type'] == 'ELLIPSE' else ''}{'border:.75pt solid ' + self.color(o['f']['outline']['outlineFill']['solidFill']['color']) + ';' if border else ''}{'padding:7.2pt;' if o['t'] else ''}display:flex;align-items:{al}'>{self.text(o) if o['t'] else ''}</div>"
                elif o["k"] == "line":
                    f = o["f"]; col_ = self.color(f["lineFill"]["solidFill"]["color"]); style = "dashed" if f["dashStyle"] != "SOLID" else "solid"
                    body += f"<div class=e style='left:{o['x']}pt;top:{o['y'] - f['weight']['magnitude'] / 2}pt;width:{o['w']}pt;height:{o['h']}pt;border-{'top' if o['w'] else 'left'}:{f['weight']['magnitude']}pt {style} {col_}'></div>"
                elif o["k"] == "table":
                    body += f"<table class=e style='left:{o['x']}pt;top:{o['y']}pt;width:{sum(o['cw'].values())}pt'><colgroup>" + "".join(f"<col style='width:{o['cw'][c]}pt'>" for c in range(o["C"])) + "</colgroup>"
                    for r in range(o["R"]):
                        body += f"<tr style='height:{o['rh']}pt'>"
                        for c in range(o["C"]):
                            q = o["cells"][r, c]; fill = self.color(((q["f"].get("tableCellBackgroundFill") or {}).get("solidFill") or {}).get("color"))
                            body += f"<td style='{f'background:{fill};' if fill else ''}" + "".join(f"border-{k}:{v};" for k, v in q["b"].items() if v) + f"'>{self.text(q)}</td>"
                        body += "</tr>"
                    body += "</table>"
                else: body += f"<div class=e style='{box}border:1pt dashed #9aa3af;color:#5b6675;display:flex;align-items:center;justify-content:center;font-size:11pt'>{o['text']}</div>"
            pages += f"<section style='background:{self.color(s['bg']) if s['bg'] else '#fff'}'>{body}</section>"
        return f"<!doctype html><html lang=ko><meta charset=utf-8><style>@page{{size:720pt 405pt;margin:0}}body{{margin:0;{CSS_FONT}}}section{{position:relative;width:720pt;height:405pt;overflow:hidden;break-after:page}}.e{{position:absolute;box-sizing:border-box}}table{{border-collapse:collapse;table-layout:fixed}}td{{padding:0 7.2pt;vertical-align:middle}}</style>{pages}"


def chrome_pdf(page, pdf):
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / "p.html"; f.write_text(page, encoding="utf-8")
        subprocess.run(["chromium", "--headless", "--no-sandbox", "--disable-gpu", f"--user-data-dir={d}/c", "--no-pdf-header-footer", f"--print-to-pdf={pdf}", str(f)], check=True, capture_output=True)


def main(src, out, today=None):
    body, out = json.loads(pathlib.Path(src).read_text(encoding="utf-8")), pathlib.Path(out).resolve()
    verbs = {k for r in body["requests"] for k in r}
    if verbs & {"createSlide", "createShape"}: page = SlideSim(json.loads(pathlib.Path(today).read_text(encoding="utf-8")) if today else None).run(body["requests"]).html()
    elif verbs & {"updateCells", "addSheet", "updateSheetProperties"}: page = SheetSim(json.loads(pathlib.Path(src).with_suffix(".create.json").read_text(encoding="utf-8")), today).run(body["requests"]).html()
    else: page = DocSim().run(body["requests"]).html()
    pdf = out.with_suffix(".pdf"); chrome_pdf(page, pdf)
    if out.suffix == ".png":
        for old in out.parent.glob(out.stem + "-*.png"): old.unlink()
        subprocess.run(["pdftoppm", "-r", "110", "-png", str(pdf), str(out.with_suffix(""))], check=True)
        print(*sorted(map(str, out.parent.glob(out.stem + "-*.png"))), sep="\n")
    else: print(pdf)


if __name__ == "__main__":
    main(*sys.argv[1:4])
