"""Google Docs 문서 키트: 내용을 블록으로 쌓으면 docs.documents.batch-update 한 번에 넣을 요청 파일을 만든다.

    d = Doc("12월 3주차 주간 보고", theme="cobalt")
    d.masthead("주간 보고", "결론을 담은 제목", [("작성", "박서연"), ("기간", "12. 14. ~ 12. 18.")])
    d.callout([("결론", "..."), ("요청", "...")])
    d.h1("소제목"); d.p("본문 **굵게** [링크](https://...)"); d.bullets(["항목", ["하위 항목"]]); d.checks(["할 일"])
    d.table(["항목", "금액"], [["임차", 1200000]], widths=[3, 1], total=False)
    d.save(outdir())

문장 안 표시: **굵게** · [글](URL) · @[이름](메일) 사람 칩 · <2026-12-22> 날짜 칩 · [[진행 중]] 드롭다운(choices로 등록).
빈 새 문서(본문 인덱스 1)에 넣는 것을 전제로 위치를 모두 계산한다.
Google이 요청을 거절하면: chips=False(--no-chips) 칩 대신 글자, styles=False(--no-styles) 문서 스타일 대신 문단마다 서식, plain=True(--plain) 둘 다.
"""
import datetime as dt, re
from gkit import FONT, TONES, call, outdir, rgb, theme as _theme, u16, use, warn, write  # noqa: F401 (outdir는 견본이 쓴다)

PAGE_W, PAGE_H = 595.28, 841.89
MARGIN = dict(marginTop=56, marginBottom=54, marginLeft=62, marginRight=62)
WIDTH = PAGE_W - 124
INLINE = re.compile(r"\*\*(?P<b>.+?)\*\*|(?P<at>@)?\[(?P<t>[^\[\]]+)\]\((?P<u>(?:[^()\s]|\([^()\s]*\))+)\)|<(?P<d>\d{4}-\d\d-\d\d)>|\[\[(?P<s>[^\]]+)\]\]")
STATUS = [("예정", "idle"), ("진행 중", "info"), ("완료", "good"), ("지연", "bad")]
pt = lambda v: {"magnitude": round(v, 2), "unit": "PT"}
col = lambda h: {"color": {"rgbColor": rgb(h)}}
P_FIELDS = "namedStyleType,alignment,lineSpacing,spaceAbove,spaceBelow,indentStart,indentFirstLine,indentEnd,keepWithNext,keepLinesTogether,shading,borderTop,borderBottom,borderLeft,borderRight,borderBetween"
T_FIELDS = "bold,italic,underline,foregroundColor,backgroundColor,fontSize,weightedFontFamily,link"


class Doc:
    def __init__(self, title, theme="cobalt", plain=False, pageless=False, chips=None, styles=None, **colors):
        self.title, self.t, self.pageless = title, _theme(theme, **colors), pageless
        self.chips, self.styles = use("chips", chips, plain), use("styles", styles, plain)
        self.blocks, self.defs, self.brk, self.single = [], [], False, set()
        self.choices("상태", STATUS)

    # ── 내용 ────────────────────────────────────────────────────────────────────────────────
    def choices(self, name, options):
        """[[값]]으로 쓰는 드롭다운. options: [("승인", "good"), ...] 색은 good·warn·bad·info·idle."""
        n = len(self.defs)
        if len(options) < 2: self.single |= {o for o, _ in options}; return  # 드롭다운은 값이 둘 이상이어야 한다: 하나면 글자로 쓴다
        self.defs.append((f"kix.ddkit{n}", name, [(f"dropdownItem.kit{n}{i:02d}", o, tone) for i, (o, tone) in enumerate(options)]))

    def par(self, text, named="NORMAL_TEXT", para=None, text_style=None, bullet=None, level=0):
        self.blocks.append(dict(k="p", text=text, named=named, para=(para or {}) | ({"pageBreakBefore": True} if self.brk else {}), style=text_style or {}, bullet=bullet, level=level))
        self.brk = False

    def _table_block(self, block):
        if self.brk: self.par("", para=dict(lineSpacing=100, spaceBelow=pt(0)), text_style=dict(fontSize=pt(1)))  # 쪽 나눔은 문단에만 붙는다
        self.blocks.append(block)

    def masthead(self, kind, title, meta=(), columns=2):
        """문서 머리: 종류, 제목, (이름, 값) 표. meta 값이 길면 columns=1."""
        self.par(kind, para=dict(spaceBelow=pt(2)), text_style=dict(bold=True, foregroundColor=col(self.t["accent"]), fontSize=pt(10)))
        self.par(title, "TITLE")
        if meta:
            rows = [sum(([k, v] for k, v in meta[i:i + columns]), []) for i in range(0, len(meta), columns)]
            rows[-1] += [""] * (2 * columns - len(rows[-1]))
            label = self._label(k for k, _ in meta) + 4
            self._table_block(dict(k="t", kind="meta", rows=rows, widths=[label, WIDTH / columns - label] * columns, align="l" * 2 * columns))

    def _label(self, texts):
        """줄이 바뀌지 않을 이름 칸 너비(pt)."""
        return max(sum(5.2 if c in " .:" else 9.6 for c in t) for t in texts) + 12

    def h1(self, text): self.par(text, "HEADING_1")
    def h2(self, text): self.par(text, "HEADING_2")
    def p(self, text): self.par(text)
    def note(self, text): self.par(text, para=dict(spaceAbove=pt(4)), text_style=dict(fontSize=pt(9), foregroundColor=col(self.t["muted"])))

    def _list(self, items, bullet, level=0):
        for it in items:
            if isinstance(it, (list, tuple)): self._list(it, bullet, level + 1)
            else: self.par(it, bullet=bullet, level=level, para=dict(spaceBelow=pt(3)))

    def bullets(self, items): self._list(items, "BULLET_DISC_CIRCLE_SQUARE")
    def numbers(self, items): self._list(items, "NUMBERED_DECIMAL_ALPHA_ROMAN")
    def checks(self, items):
        """체크박스 할 일."""
        self._list(items, "BULLET_CHECKBOX")

    def callout(self, rows):
        """옅은 바탕의 요약 상자. rows: [("결론", "..."), ("이유", "...")], 첫 줄이 가장 크게 보인다."""
        if not rows: return
        label = self._label(k for k, _ in rows) + 16
        self._table_block(dict(k="t", kind="callout", rows=[list(r) for r in rows], widths=[label, WIDTH - label], align="ll"))

    def kpis(self, items):
        """큰 숫자 줄. items: [(이름, 값, 설명[, good|warn|bad])], 3~4개."""
        if not items: return
        items = [["" if v is None else str(v) for v in i[:3]] + list(i[3:]) for i in items]
        self._table_block(dict(k="t", kind="kpi", rows=[[i[0] for i in items], [i[1] for i in items], [i[2] for i in items]],
                                widths=[1] * len(items), align="l" * len(items), tones=[i[3] if len(i) > 3 else None for i in items]))

    def table(self, head, rows, widths=None, align=None, total=False, hi_col=None, bold_first=False):
        """자료 표. 숫자 칸은 저절로 오른쪽 정렬, total=True면 마지막 행이 합계, hi_col은 강조할 열 번호(0부터)."""
        rows = [["" if v is None else f"{v:,}" if isinstance(v, (int, float)) else str(v) for v in r] + [""] * (len(head) - len(r)) for r in rows]
        num = [any(r[c] for r in rows) and all(re.fullmatch(r"[+\-−△▲▼]?[\d,.]+ ?(%p?|원|건|명|개|배|일|시간|억 원|만 원)?|[-–]?", r[c]) for r in rows) for c in range(len(head))]
        self._table_block(dict(k="t", kind="data", rows=[list(head)] + rows, widths=widths or [1] * len(head),
                                align=align or "".join("r" if n else "l" for n in num), total=total, hi=hi_col, bold_first=bold_first))

    def page_break(self):
        """다음에 오는 소제목(문단)을 새 쪽에서 시작한다."""
        self.brk = True

    # ── 요청 만들기 ─────────────────────────────────────────────────────────────────────────
    def _runs(self, text, bold=False):
        """[(종류, 글자, 값, 굵게)] 칩은 문서에서 한 칸을 차지한다."""
        out, at = [], 0
        plain = lambda s: ("t", s.replace("**", ""), None, bold)
        for m in INLINE.finditer(text):
            if m.start() > at: out.append(plain(text[at:m.start()]))
            at = m.end()
            if m["b"]: out += self._runs(m["b"], True)
            elif m["at"]: out.append(("person", m["t"], m["u"], bold) if self.chips and re.fullmatch(r"[^@]+@[^@]+\.[^@]+", m["u"]) else plain(m["t"]))
            elif m["t"]: out.append(("link", m["t"], m["u"], bold))
            elif m["d"]:
                try: d = dt.date.fromisoformat(m["d"])
                except ValueError: warn(f"없는 날짜라 글자로 넣었습니다: {m['d']}"); out.append(plain(m["d"])); continue
                out.append(("date", f"{d.month}월 {d.day}일", d, bold) if self.chips else plain(f"{d.month}월 {d.day}일"))
            else:
                hit = next(((did, oid) for did, _, opts in self.defs for oid, o, _ in opts if o == m["s"]), None)
                if hit is None and m["s"] not in self.single: warn(f"choices()에 없는 값이라 글자로 넣었습니다: {m['s']}")
                out.append(("drop", m["s"], hit, bold) if hit and self.chips else plain(m["s"]))
        if at < len(text): out.append(plain(text[at:]))
        return [r for r in out if r[1]]

    def _insert(self, req, text, index):
        """index에 한 문단 내용을 넣고 (차지한 길이, [(시작, 끝, 스타일)])을 돌려준다."""
        i, styles = index, []
        for kind, s, v, bold in self._runs(text):
            loc = {"index": i}
            if kind in ("t", "link"):
                req.append({"insertText": {"location": loc, "text": s}})
                n = u16(s)
                if bold: styles.append((i, i + n, {"bold": True}))
                if kind == "link": styles.append((i, i + n, {"link": {"url": v}, "underline": True, "foregroundColor": col(self.t["accent"])}))
            else:
                n = 1
                if kind == "person": req.append({"insertPerson": {"location": loc, "personProperties": {"email": v, "name": s}}})
                elif kind == "date":
                    ts = dt.datetime(v.year, v.month, v.day, tzinfo=dt.timezone(dt.timedelta(hours=9))).astimezone(dt.timezone.utc)
                    req.append({"insertDate": {"location": loc, "dateElementProperties": {"timestamp": ts.strftime("%Y-%m-%dT%H:%M:%SZ"), "timeZoneId": "Asia/Seoul", "locale": "ko", "dateFormat": "DATE_FORMAT_MONTH_DAY_ABBREVIATED", "timeFormat": "TIME_FORMAT_DISABLED"}}})
                else: req.append({"insertDropdown": {"location": loc, "dropdownDefinitionId": v[0], "selectedOptionId": v[1]}})
            i += n
        return i - index, styles

    def _style(self, req, a, b, named, para, text, spans=()):
        if not self.styles: text, para = {**self.named[named][0], **text}, {**self.named[named][1], **para}
        req.append({"updateParagraphStyle": {"range": {"startIndex": a, "endIndex": b}, "paragraphStyle": {"namedStyleType": named, **para},
                                                 "fields": P_FIELDS + (",pageBreakBefore" if "pageBreakBefore" in para else "")}})
        req.append({"updateTextStyle": {"range": {"startIndex": a, "endIndex": b}, "textStyle": text, "fields": T_FIELDS}})
        for s, e, st in spans:
            req.append({"updateTextStyle": {"range": {"startIndex": s, "endIndex": e}, "textStyle": st, "fields": ",".join(st)}})

    def setup(self):
        t = self.t
        doc = {k: pt(v) for k, v in MARGIN.items()} | {"pageSize": {"width": pt(PAGE_W), "height": pt(PAGE_H)}}
        fields = ",".join(doc)
        if self.pageless: doc["documentFormat"], fields = {"documentMode": "PAGELESS"}, fields + ",documentFormat"
        req, self.named = [{"updateDocumentStyle": {"documentStyle": doc, "fields": fields}}], {}
        for name, size, color, bold, line, above, below in (
                ("NORMAL_TEXT", 10.5, t["ink"], False, 115, 0, 6), ("TITLE", 20, t["ink"], True, 100, 0, 8), ("SUBTITLE", 12, t["muted"], False, 110, 0, 8),
                ("HEADING_1", 14, t["ink"], True, 100, 20, 6), ("HEADING_2", 11.5, t["accent"], True, 105, 12, 4), ("HEADING_3", 10.5, t["muted"], True, 105, 8, 3)):
            ts = {"weightedFontFamily": {"fontFamily": FONT, "weight": 400}, "bold": bold, "fontSize": pt(size), "foregroundColor": col(color), "italic": False}
            ps = {"lineSpacing": line, "spaceAbove": pt(above), "spaceBelow": pt(below), "keepWithNext": name != "NORMAL_TEXT"}
            self.named[name] = (ts, ps)
            if self.styles: req.append({"updateNamedStyle": {"namedStyle": {"namedStyleType": name, "textStyle": ts, "paragraphStyle": ps},
                                             "fields": ",".join(["namedStyleType"] + [f"textStyle.{k}" for k in ts] + [f"paragraphStyle.{k}" for k in ps])}})
        used = str([b.get("text") or b.get("rows") for b in self.blocks])
        for did, name, opts in self.defs:
            if not self.chips or not any(f"[[{o}]]" in used for _, o, _ in opts): continue
            req.append({"createDropdownDefinition": {"dropdownDefinition": {"dropdownDefinitionId": did, "dropdownDefinitionProperties": {"title": name, "options": [
                {"optionId": oid, "displayValue": o, "textStyle": {"foregroundColor": col(TONES[tone][0]), "backgroundColor": col(TONES[tone][1])}} for oid, o, tone in opts]}}}})
        return req

    def requests(self):
        req, c, prev_list = self.setup(), 1, False
        for n, b in enumerate(self.blocks):
            nxt = self.blocks[n + 1]["k"] if n + 1 < len(self.blocks) else None
            if b["k"] == "p":
                tabs = b["level"] if b["bullet"] else 0
                if tabs: req.append({"insertText": {"location": {"index": c}, "text": "\t" * tabs}})
                size, spans = self._insert(req, b["text"], c + tabs)
                open_ = nxt == "t"  # 표는 앞에 줄바꿈을 스스로 넣는다: 문단을 닫지 않아야 빈 줄이 안 생긴다
                if not open_: req.append({"insertText": {"location": {"index": c + tabs + size}, "text": "\n"}})
                if b["bullet"]:
                    req.append({"createParagraphBullets": {"range": {"startIndex": c, "endIndex": c + tabs + size + 1}, "bulletPreset": b["bullet"]}})
                spans = [(s - tabs, e - tabs, st) for s, e, st in spans]  # 글머리표가 탭을 지운다
                para = dict(b["para"])
                if open_ and b["named"] == "NORMAL_TEXT" and n > 0: para["spaceBelow"] = pt(9)
                if n and self.blocks[n - 1]["k"] == "t" and b["named"] == "NORMAL_TEXT": para.setdefault("spaceAbove", pt(9))
                if b["bullet"]: para |= dict(indentStart=pt(18 * (b["level"] + 1)), indentFirstLine=pt(18 * b["level"] + 4))
                self._style(req, c, c + size + 1, b["named"], para, b["style"], spans)
                c += size + (0 if open_ else 1)
                prev_list = bool(b["bullet"])
            else:
                if n == 0 or self.blocks[n - 1]["k"] != "p":  # 표와 표 사이에 남는 빈 문단은 얇게
                    self._style(req, c, c + 1, "NORMAL_TEXT", dict(lineSpacing=100, spaceBelow=pt(0)), dict(fontSize=pt(7)))
                c = self._table(req, b, c)
                broke = n and "pageBreakBefore" in self.blocks[n - 1].get("para", {})  # 표 뒤 문단은 표 앞 문단의 서식을 물려받는다
                self._style(req, c, c + 1, "NORMAL_TEXT", {"pageBreakBefore": False} if broke else {}, {})
                if prev_list: req.append({"deleteParagraphBullets": {"range": {"startIndex": c, "endIndex": c + 1}}}); prev_list = False
        self._style(req, c, c + 1, "NORMAL_TEXT", dict(lineSpacing=100, spaceBelow=pt(0)), dict(fontSize=pt(1)))  # 끝의 빈 문단이 새 쪽을 만들지 않게
        return req

    def _table(self, req, b, c):
        t, rows, kind = self.t, b["rows"], b["kind"]
        R, C = len(rows), len(rows[0])
        req.append({"insertTable": {"rows": R, "columns": C, "location": {"index": c}}})
        start = c + 1
        cell = lambda r, k: start + 3 + r * (2 * C + 1) + 2 * k
        done = {}
        for r in range(R - 1, -1, -1):
            for k in range(C - 1, -1, -1):
                done[r, k] = self._insert(req, rows[r][k], cell(r, k)) if rows[r][k] else (0, [])
        shift = 0
        for r in range(R):
            for k in range(C):
                size, spans = done[r, k]
                a = cell(r, k) + shift
                para, text = self._cell_style(b, r, k, R)
                self._style(req, a, a + size + 1, "NORMAL_TEXT", para, text, [(s + shift, e + shift, st) for s, e, st in spans])
                shift += size
        loc, total = {"index": start}, sum(b["widths"])
        for k, w in enumerate(b["widths"]):
            req.append({"updateTableColumnProperties": {"tableStartLocation": loc, "columnIndices": [k], "tableColumnProperties": {"widthType": "FIXED_WIDTH", "width": pt(WIDTH * w / total)}, "fields": "widthType,width"}})
        rng = lambda r, k, rs, cs: {"tableCellLocation": {"tableStartLocation": loc, "rowIndex": r, "columnIndex": k}, "rowSpan": rs, "columnSpan": cs}
        line = lambda h, w: {"color": col(h), "width": pt(w), "dashStyle": "SOLID"}
        none = line("#FFFFFF" if kind != "callout" else t["soft"], 0)
        pad = dict(callout=(7, 12), kpi=(3, 8), meta=(4, 4)).get(kind, (4.5, 6))
        base = {"paddingTop": pt(pad[0]), "paddingBottom": pt(pad[0]), "paddingLeft": pt(pad[1]), "paddingRight": pt(pad[1]), "contentAlignment": "MIDDLE" if kind in ("data", "meta") else "TOP",
                **{f"border{s}": none for s in ("Left", "Right", "Top", "Bottom")}}
        cs = lambda style, where: req.append({"updateTableCellStyle": {"tableCellStyle": style, "tableRange": where, "fields": ",".join(style)}})
        if kind == "callout": base["backgroundColor"] = col(t["soft"])
        cs(base, rng(0, 0, R, C))
        if kind in ("data", "meta"):
            if R > 1: cs({"borderBottom": line(t["line"], .5)}, rng(0, 0, R - 1, C))
            cs({"borderTop": line(t["ink"], 1)}, rng(0, 0, 1, C))
            cs({"borderBottom": line(t["ink"], 1)}, rng(R - 1, 0, 1, C))
        if kind == "data":
            cs({"backgroundColor": col(t["soft"]), "borderBottom": line(t["ink"], .5)}, rng(0, 0, 1, C))
            if b["hi"] is not None: cs({"backgroundColor": col(t["soft"])}, rng(1, b["hi"], R - 1, 1))
            if b["total"]: cs({"backgroundColor": col(t["soft"]), "borderTop": line(t["ink"], .75)}, rng(R - 1, 0, 1, C))
            req.append({"pinTableHeaderRows": {"tableStartLocation": loc, "pinnedHeaderRowsCount": 1}})
            req.append({"updateTableRowStyle": {"tableStartLocation": loc, "rowIndices": list(range(R)), "tableRowStyle": {"preventOverflow": True}, "fields": "preventOverflow"}})
        if kind == "kpi":
            cs({"borderTop": line(t["ink"], 1)}, rng(0, 0, 1, C))
            cs({"borderBottom": line(t["line"], .5)}, rng(R - 1, 0, 1, C))
            for k in range(1, C): cs({"borderLeft": line(t["line"], .5)}, rng(0, k, R, 1))
        return start + 2 + R * (2 * C + 1) + shift  # 표 바로 뒤 문단

    def _cell_style(self, b, r, k, R):
        t, kind = self.t, b["kind"]
        para = {"alignment": {"l": "START", "r": "END", "c": "CENTER"}[b["align"][k]], "lineSpacing": 105, "spaceBelow": pt(0)}
        text = {"fontSize": pt(9.5)}
        if kind == "meta":
            if k % 2 == 0: text |= {"bold": True, "foregroundColor": col(t["accent"])}
        elif kind == "callout":
            if k == 0: text |= {"bold": True, "foregroundColor": col(t["accent"])}; para["spaceAbove"] = pt(2.5 if r == 0 else 0)
            elif r == 0: text |= {"bold": True, "fontSize": pt(12.5)}
            else: text |= {"fontSize": pt(10)}
        elif kind == "kpi":
            tone = b["tones"][k]
            if r == 0: text |= {"bold": True, "fontSize": pt(9)}
            elif r == 1: text |= {"bold": True, "fontSize": pt(max(11, min(19, (WIDTH / len(b["widths"]) - 18) / max(sum(1 if ord(c) > 255 else .6 for c in b["rows"][1][k]), 1)))), "foregroundColor": col(TONES[tone][0] if tone else t["ink"])}; para["lineSpacing"] = 95
            else: text |= {"fontSize": pt(9), "foregroundColor": col(t["muted"])}
        else:
            if r == 0: text |= {"bold": True, "fontSize": pt(9)}
            elif b["total"] and r == R - 1: text |= {"bold": True}
            elif b["bold_first"] and k == 0: text |= {"bold": True}
            if b["hi"] == k: text |= {"bold": True, "foregroundColor": col(t["accent"])}
        return para, text

    def save(self, folder, name=None):
        """<folder>/<name>.json을 쓰고 호출 두 줄을 출력한다."""
        path = write(folder / ((name or re.sub(r"[^\w-]+", "_", self.title)) + ".json"), {"requests": self.requests()})
        print(f"# {path} ({path.stat().st_size // 1024 + 1} KB)")
        print(call("docs.documents.create", {"title": self.title}, fields="documentId"))
        print(call("docs.documents.batch-update", params={"documentId": "<documentId>"}, inputPath=str(path), fields="documentId"))
        print("# https://docs.google.com/document/d/<documentId>/edit")
        return path
