"""Google Slides 덱 키트: 새 프레젠테이션의 마스터(색 테마·글꼴·제목 자리)를 바꾸고, 편집 가능한 도형·표로 슬라이드를 만든다.

    d = Deck("3분기 실적", theme="cobalt", created=arg(2))      # created = slides.presentations.create 결과 파일
    d.cover("경영회의 보고", "3분기 매출은\n계획을 넘었습니다", "재고가 4분기 숙제입니다", "경영기획팀 · 2026. 10. 22.")
    p = d.slide("온라인이 성장을 이끌었습니다", kicker="채널", source="자료: 영업관리시스템", notes="발표할 말")
    y = p.columns(40, 104, 400, 220, [("1분기", 438), ("2분기", 487), ("3분기", 533)], title="온라인 매출(억 원)")
    p.points(470, 104, 210, [("비중 41.5%", "작년 36%에서 올랐습니다")])
    d.save(outdir())
Google이 요청을 거절하면: master=False(--no-master) 레이아웃을 고치지 않고, scheme=False(--no-scheme) 테마 색 대신 직접 색, plain=True(--plain) 둘 다.
화면은 720 x 405pt, 좌우 여백 40, 본문은 y 104~368. 색은 ink accent soft line muted good warn bad white.
"""
import json, pathlib, sys
from gkit import FONT, TONES, args, call, outdir, rgb, theme as _theme, u16, use, warn, write  # noqa: F401

W, H, M, TOP, BOTTOM = 720, 405, 40, 104, 368
INSET = 7.2  # Slides 글상자·표 칸의 고정 안쪽 여백(API로 못 바꾼다)
SCHEME = dict(ink="DARK1", white="LIGHT1", muted="DARK2", soft="LIGHT2", accent="ACCENT1", line="ACCENT2", good="ACCENT3", warn="ACCENT4", bad="ACCENT5", gray="ACCENT6")
pt = lambda v: {"magnitude": round(v, 2), "unit": "PT"}
arg = args


def width(text, size, bold=False):
    """Noto Sans KR로 쓴 한 줄 너비의 어림(pt)."""
    return sum(.92 if ord(c) > 0x2E80 else .23 if c == " " else .3 if c in ".,:;'|!()il" else .56 for c in text) * size * (1.03 if bold else 1)


def lines(text, size, w, bold=False):
    n = 0
    for para in text.split("\n"):
        used, n = 0, n + 1
        for word in para.split(" "):
            ww = width(word, size, bold)
            if used and used + width(" ", size) + ww > w: n, used = n + 1, ww
            else: used += (width(" ", size) if used else 0) + ww
    return n


def fit(text, size, w, most, floor):
    """줄 수가 most를 넘지 않을 때까지 글자를 줄인다."""
    while size > floor and lines(text, size, w, True) > most: size -= 1
    return size


class Deck:
    def __init__(self, title, theme="cobalt", created=None, plain=False, master=None, scheme=None, **colors):
        if not created:
            print("먼저 빈 프레젠테이션을 만들고, 저장된 파일을 두 번째 인자로 주어 다시 실행하세요.")
            print(call("slides.presentations.create", {"title": title}, outputPath="/workspace/out/created.json", overwrite=True))
            sys.exit(0)
        self.title, self.t = title, _theme(theme, **colors)
        self.scheme = use("scheme", scheme, plain)
        t = self.t
        self.hex = dict(ink=t["ink"], white="#FFFFFF", muted=t["muted"], soft=t["soft"], accent=t["accent"], line=t["line"], good=TONES["good"][0], warn=TONES["warn"][0], bad=TONES["bad"][0], gray="#8C96A3")
        self.info = json.loads(pathlib.Path(created).read_text(encoding="utf-8"))
        self.req, self.pages, self.notes = [], [], {}
        self._master(use("master", master, plain))

    def color(self, name):
        return {"opaqueColor": {"themeColor": SCHEME[name]} if name in SCHEME and self.scheme else {"rgbColor": rgb(self.hex.get(name, name))}}

    def style(self, size=None, bold=None, color=None, font=False, link=None):
        s = {}
        if font: s["weightedFontFamily"] = {"fontFamily": FONT, "weight": 400}
        if size: s["fontSize"] = pt(size)
        if bold is not None: s["bold"] = bold
        if color: s["foregroundColor"] = self.color(color)
        if link: s["link"] = {"url": link}
        return s

    def _master(self, whole):
        """테마 색과 글꼴을 마스터에, 제목 자리를 '제목만' 레이아웃에 적용한다. 사용자가 새로 넣는 슬라이드도 같은 모습이 된다.
        whole=False면 색만 마스터에 두고 제목 서식은 슬라이드마다 직접 준다(Google이 레이아웃 글자 수정을 거절할 때)."""
        m = self.info["masters"][0]
        hexes = {**{SCHEME[k]: v for k, v in self.hex.items()}, "HYPERLINK": self.t["accent"], "FOLLOWED_HYPERLINK": self.t["accent"]}
        if self.scheme: self.req.append({"updatePageProperties": {"objectId": m["objectId"], "pageProperties": {"colorScheme": {"colors": [{"type": k, "color": rgb(v)} for k, v in hexes.items()]}}, "fields": "colorScheme.colors"}})
        for e in m.get("pageElements", []):
            if whole and e.get("shape", {}).get("placeholder", {}).get("type") in ("TITLE", "BODY"):
                self.req.append({"updateTextStyle": {"objectId": e["objectId"], "textRange": {"type": "ALL"}, "style": self.style(font=True, color="ink"), "fields": "weightedFontFamily,foregroundColor"}})
        layout = next(x for x in self.info["layouts"] if x["layoutProperties"]["name"] == "TITLE_ONLY")
        self.layout = layout["objectId"]
        e = next(x for x in layout["pageElements"] if x.get("shape", {}).get("placeholder", {}).get("type") == "TITLE")
        size = e["size"]
        emu = lambda k: size[k]["magnitude"] * (12700 if size[k].get("unit") == "PT" else 1)
        transform = {"scaleX": (W - 2 * M + 2 * INSET) * 12700 / emu("width"), "scaleY": 50 * 12700 / emu("height"), "translateX": (M - INSET) * 12700, "translateY": 40 * 12700, "unit": "EMU"}
        self.heading = lambda oid: [{"updatePageElementTransform": {"objectId": oid, "applyMode": "ABSOLUTE", "transform": transform}},
                                    {"updateTextStyle": {"objectId": oid, "textRange": {"type": "ALL"}, "style": self.style(22, True, "ink", True), "fields": "weightedFontFamily,fontSize,bold,foregroundColor"}},
                                    {"updateShapeProperties": {"objectId": oid, "shapeProperties": {"contentAlignment": "TOP"}, "fields": "contentAlignment"}}]
        self.whole = whole
        if whole: self.req += self.heading(e["objectId"])
        for s in self.info.get("slides", []): self.first = s["objectId"]

    def page(self, layout=None, bg=None, notes=""):
        p = Page(self, len(self.pages) + 1)
        ref = {"slideLayoutReference": {"layoutId": layout}, "placeholderIdMappings": [{"layoutPlaceholder": {"type": "TITLE", "index": 0}, "objectId": p.id + "_title"}]} if layout else {"slideLayoutReference": {"predefinedLayout": "BLANK"}}
        self.req.append({"createSlide": {"objectId": p.id, **ref}})
        if bg: self.req.append({"updatePageProperties": {"objectId": p.id, "pageProperties": {"pageBackgroundFill": {"solidFill": {"color": self.color(bg)["opaqueColor"]}}}, "fields": "pageBackgroundFill.solidFill.color"}})
        self.pages.append(p)
        if notes: self.notes[p.id] = notes
        return p

    def slide(self, title, kicker="", source="", notes=""):
        """제목이 주장인 본문 슬라이드. 제목은 40자 안쪽 한 줄."""
        p = self.page(self.layout, notes=notes)
        self.req.append({"insertText": {"objectId": p.id + "_title", "text": title}})
        p._place(M, 47, M + min(W - 2 * M, width(title, 22, True)), 47 + lines(title, 22, W - 2 * M, True) * 22 * 1.448, title)
        if not self.whole: self.req += self.heading(p.id + "_title")
        if kicker: p.text(M, 28, 500, kicker, 10, True, "accent")
        if source: p.text(M, 380, W - 2 * M, source, 8, color="muted")
        size = fit(title, 22, W - 2 * M, 1 + title.count("\n"), 17)
        if size < 22: self.req.append({"updateTextStyle": {"objectId": p.id + "_title", "textRange": {"type": "ALL"}, "style": self.style(size), "fields": "fontSize"}})
        if width(title, size, True) > W - 2 * M: warn(f"{p.id} 제목이 두 줄이 됩니다: {title}")
        return p

    def cover(self, kicker, title, sub="", meta="", style="dark", notes=""):
        """dark(짙은 바탕) · split(왼쪽 색면) · light(흰 바탕)."""
        if style == "split":
            size = fit(title, 32, 410, 4, 22); n = lines(title, size, 410, True)
            p = self.page(notes=notes)
            p.rect(0, 0, 232, H, "accent")
            p.text(M, 40, 170, kicker, 11, True, "white")
            p.text(M, H - 58, 170, meta, 10, color="white")
            y = p.text(272, 190 - n * size * .76, 410, title, size, True, "ink", spacing=105)
            p.text(272, y + 12, 400, sub, 14, color="muted")
            return p
        dark = style == "dark"
        p = self.page(bg="ink" if dark else None, notes=notes)
        p.text(M, 40, 500, kicker, 11, True, "white" if dark else "accent")
        y = p.text(M, 104, 620, title, fit(title, 36, 620, 3, 24), True, "white" if dark else "ink", spacing=105)
        p.text(M, y + 14, 600, sub, 15, color="line" if dark else "muted")
        p.hline(M, 350, W - 2 * M, "gray" if dark else "ink", .75)
        p.text(M, 360, 600, meta, 10, color="line" if dark else "muted")
        return p

    def section(self, number, title, sub="", notes=""):
        p = self.page(bg="soft", notes=notes)
        p.text(M, 132, 100, str(number), 40, True, "accent")
        p.text(M + 84, 138, 540, title, 28, True, "ink")
        if sub: p.text(M + 84, 184, 520, sub, 13, color="muted")
        return p

    def requests(self):
        done = [{"deleteObject": {"objectId": self.first}}] if getattr(self, "first", None) else []
        return self.req + done

    def save(self, folder, name="deck", got=None):
        """batch-update 파일을 쓴다. got(slides.presentations.get 결과)을 주면 발표자 노트 파일도 쓴다."""
        pid = self.info.get("presentationId", "<presentationId>")
        for p in self.pages: p._overlaps()
        path = write(folder / f"{name}.json", {"requests": self.requests()})
        print(f"# {path} ({path.stat().st_size // 1024 + 1} KB, {len(self.pages)}장)")
        print(call("slides.presentations.batch-update", params={"presentationId": pid}, inputPath=str(path), fields="presentationId"))
        if self.notes and not got:
            print("# 발표자 노트: 아래 결과 파일을 세 번째 인자로 주어 다시 실행하면 노트 요청 파일이 나온다")
            print(call("slides.presentations.get", params={"presentationId": pid}, fields="slides(objectId,slideProperties(notesPage(notesProperties)))", outputPath=str(folder / f"{name}.got.json"), overwrite=True))
        elif self.notes:
            ids = {s["objectId"]: s["slideProperties"]["notesPage"]["notesProperties"]["speakerNotesObjectId"] for s in json.loads(pathlib.Path(got).read_text(encoding="utf-8"))["slides"]}
            notes = write(folder / f"{name}.notes.json", {"requests": [{"insertText": {"objectId": ids[k], "text": v}} for k, v in self.notes.items()]})
            print(call("slides.presentations.batch-update", params={"presentationId": pid}, inputPath=str(notes), fields="presentationId"))
        print(f"# https://docs.google.com/presentation/d/{pid}/edit")
        return path


class Page:
    def __init__(self, deck, n):
        self.d, self.id, self.n, self.placed = deck, f"slide{n:02d}", 0, []

    def _place(self, x, y, x2, y2, what):
        """글과 표가 겹치거나 화면을 벗어나면 저장할 때 알린다."""
        self.placed.append((x, y, x2, y2, " ".join(what.split())[:18]))

    def _overlaps(self):
        for i, a in enumerate(self.placed):
            if a[3] > H - 4: warn(f"{self.id}: 화면 아래로 나갑니다: {a[4]}")
            for b in self.placed[i + 1:]:
                if min(a[2], b[2]) - max(a[0], b[0]) > 4 and min(a[3], b[3]) - max(a[1], b[1]) > 4: warn(f"{self.id}: 겹칩니다: {a[4]} / {b[4]}")

    def new(self, kind="el"):
        self.n += 1
        return f"{self.id}_{kind}{self.n:03d}"

    def el(self, x, y, w, h):
        return {"pageObjectId": self.id, "size": {"width": pt(w), "height": pt(h)}, "transform": {"scaleX": 1, "scaleY": 1, "translateX": round(x, 2), "translateY": round(y, 2), "unit": "PT"}}

    def _fill(self, oid, text, size, bold, color, align="l", spacing=112, below=0, cell=None):
        """글을 넣고 서식을 준다. **굵게**는 강조색."""
        d, at = self.d, {"cellLocation": {"rowIndex": cell[0], "columnIndex": cell[1]}} if cell else {}
        parts = text.split("**")
        plain = "".join(parts)
        if not plain: return
        d.req.append({"insertText": {"objectId": oid, **at, "text": plain}})
        d.req.append({"updateTextStyle": {"objectId": oid, **at, "textRange": {"type": "ALL"}, "style": d.style(size, bold, color, True), "fields": "weightedFontFamily,fontSize,bold,foregroundColor"}})
        d.req.append({"updateParagraphStyle": {"objectId": oid, **at, "textRange": {"type": "ALL"}, "style": {"alignment": {"l": "START", "c": "CENTER", "r": "END"}[align], "lineSpacing": spacing, "spaceBelow": pt(below)}, "fields": "alignment,lineSpacing,spaceBelow"}})
        i = 0
        for n, s in enumerate(parts):
            if n % 2: d.req.append({"updateTextStyle": {"objectId": oid, **at, "textRange": {"type": "FIXED_RANGE", "startIndex": i, "endIndex": i + u16(s)}, "style": d.style(bold=True, color="accent" if color == "ink" else None), "fields": "bold" + (",foregroundColor" if color == "ink" else "")}})
            i += u16(s)

    def text(self, x, y, w, text, size=12, bold=False, color="ink", align="l", spacing=112, h=None, valign="TOP"):
        """글상자. x·y는 글자가 시작하는 자리다. 글이 끝나는 y를 돌려준다."""
        if not text: return y
        need = lines(text.replace("**", ""), size, w, bold) * size * 1.448 * spacing / 100
        oid = self.new("text")
        self.d.req.append({"createShape": {"objectId": oid, "shapeType": "TEXT_BOX", "elementProperties": self.el(x - INSET, y - INSET, w + 2 * INSET + 1, (h or need) + 2 * INSET)}})
        self._fill(oid, text, size, bold, color, align, spacing)
        if valign != "TOP": self.d.req.append({"updateShapeProperties": {"objectId": oid, "shapeProperties": {"contentAlignment": valign}, "fields": "contentAlignment"}})
        run = min(w, max(width(s, size, bold) for s in text.replace("**", "").split("\n")))
        left = {"l": x, "c": x + (w - run) / 2, "r": x + w - run}[align]
        self._place(left, y, left + run, y + need, text)
        return y + (h or need)

    def rect(self, x, y, w, h, fill="soft", shape="RECTANGLE", border=None):
        oid = self.new("box")
        self.d.req.append({"createShape": {"objectId": oid, "shapeType": shape, "elementProperties": self.el(x, y, w, h)}})
        self.d.req.append({"updateShapeProperties": {"objectId": oid, "shapeProperties": {"shapeBackgroundFill": {"solidFill": {"color": self.d.color(fill)["opaqueColor"]}}, "outline": {"outlineFill": {"solidFill": {"color": self.d.color(border)["opaqueColor"]}}, "weight": pt(.75)} if border else {"propertyState": "NOT_RENDERED"}},
                                                         "fields": "shapeBackgroundFill.solidFill.color," + ("outline.outlineFill.solidFill.color,outline.weight" if border else "outline.propertyState")}})
        return oid

    def hline(self, x, y, w, color="line", weight=.75):
        """가로줄. 높이 0인 선 대신 얇은 사각형으로 그린다."""
        self.rect(x, y - weight / 2, w, weight, color)

    # ── 부품 ────────────────────────────────────────────────────────────────────────────────
    def stats(self, y, items, x=M, w=W - 2 * M):
        """큰 숫자 줄: [(이름, 값, 설명[, good|warn|bad|accent])]. 3~4개가 읽기 좋다."""
        end = y
        k = (w - 18 * (len(items) - 1)) / len(items)
        for i, it in enumerate(items):
            a = x + i * (k + 18)
            self.hline(a, y, k, "ink", 1)
            self.text(a, y + 9, k, it[0], 10, True, "muted")
            size = max(11, min(25, 25 * k / max(width(str(it[1]), 25, True), 1)))
            self.text(a, y + 27, k, str(it[1]), size, True, it[3] if len(it) > 3 else "ink", spacing=100)
            end = self.text(a, y + 66, k, it[2], 10, color="muted")
        return end

    def points(self, x, y, w, items, gap=14, size=13):
        """소제목과 한두 문장: [(제목, 설명)]."""
        for i, (head, body) in enumerate(items):
            self.hline(x, y, w, "ink" if i == 0 else "line", .75)
            y = self.text(x, y + 9, w, head, size, True)
            y = self.text(x, y + 3, w, body, 11, color="muted") + gap if body else y + gap
        return y

    def callout(self, x, y, w, head, body="", h=None):
        th = lines(head, 13, w - 28, True) * 13 * 1.62 + (lines(body, 11, w - 28) * 11 * 1.62 + 4 if body else 0)
        h = h or th + 24
        self.rect(x, y, w, h, "soft")
        at = y + (h - th) / 2
        at = self.text(x + 14, at, w - 28, head, 13, True, "accent")
        if body: self.text(x + 14, at + 4, w - 28, body, 11)
        return y + h

    def table(self, x, y, w, head, rows, widths=None, align=None, total=False, hi_col=None, size=10.5, row_h=30, bold_first=True, tones=None):
        """진짜 표. tones: {글자: good|warn|bad}로 상태에 색. 숫자 칸은 오른쪽 정렬."""
        rows = [["" if v is None else f"{v:,}" if isinstance(v, (int, float)) else str(v) for v in r] + [""] * (len(head) - len(r)) for r in rows]
        R, C, d, oid = len(rows) + 1, len(head), self.d, self.new("table")
        widths = [v / sum(widths or [1] * C) * w for v in (widths or [1] * C)]
        align = align or "".join("r" if any(r[c] for r in rows) and all(r[c][:1] in "0123456789+-△▲▼–" for r in rows) else "l" for c in range(C))
        d.req.append({"createTable": {"objectId": oid, "rows": R, "columns": C, "elementProperties": self.el(x, y, w, row_h * R)}})
        for c, v in enumerate(widths): d.req.append({"updateTableColumnProperties": {"objectId": oid, "columnIndices": [c], "tableColumnProperties": {"columnWidth": pt(max(v, 32))}, "fields": "columnWidth"}})
        d.req.append({"updateTableRowProperties": {"objectId": oid, "rowIndices": list(range(R)), "tableRowProperties": {"minRowHeight": pt(row_h)}, "fields": "minRowHeight"}})
        rng = lambda r, c, rs, cs: {"location": {"rowIndex": r, "columnIndex": c}, "rowSpan": rs, "columnSpan": cs}
        def border(where, pos, color, weight):
            fill = {"solidFill": {"color": d.color(color)["opaqueColor"], **({"alpha": 0} if not weight else {})}}
            d.req.append({"updateTableBorderProperties": {"objectId": oid, "tableRange": where, "borderPosition": pos, "tableBorderProperties": {"tableBorderFill": fill, "weight": pt(weight or .75)}, "fields": "tableBorderFill,weight"}})
        border(rng(0, 0, R, C), "ALL", "white", 0)
        border(rng(0, 0, R, C), "INNER_HORIZONTAL", "line", .75)
        for r, pos, wt in ((0, "TOP", 1.25), (0, "BOTTOM", .75), (R - 1, "BOTTOM", 1.25)): border(rng(r, 0, 1, C), pos, "ink", wt)
        d.req.append({"updateTableCellProperties": {"objectId": oid, "tableRange": rng(0, 0, R, C), "tableCellProperties": {"contentAlignment": "MIDDLE"}, "fields": "contentAlignment"}})
        def bg(where): d.req.append({"updateTableCellProperties": {"objectId": oid, "tableRange": where, "tableCellProperties": {"tableCellBackgroundFill": {"solidFill": {"color": d.color("soft")["opaqueColor"]}}}, "fields": "tableCellBackgroundFill.solidFill.color"}})
        bg(rng(0, 0, 1, C))
        if hi_col is not None: bg(rng(1, hi_col, R - 1, 1))
        if total: bg(rng(R - 1, 0, 1, C)); border(rng(R - 1, 0, 1, C), "TOP", "ink", .75)
        for r, row in enumerate([list(head)] + rows):
            for c, v in enumerate(row):
                strong = r == 0 or c == 0 and bold_first or total and r == R - 1 or c == hi_col
                self._fill(oid, v, size if r else size - 1, strong, (tones or {}).get(v) or ("accent" if c == hi_col else "muted" if r == 0 else "ink"), align[c], 100, cell=(r, c))
                if v in (tones or {}): d.req.append({"updateTextStyle": {"objectId": oid, "cellLocation": {"rowIndex": r, "columnIndex": c}, "textRange": {"type": "ALL"}, "style": {"bold": True}, "fields": "bold"}})
        end = y + sum(max(row_h, max(lines(v, size, widths[c] - 2 * INSET, True) for c, v in enumerate(row)) * size * 1.448 + 2 * INSET) for row in [list(head)] + rows)
        self._place(x, y, x + w, end, "표 " + str(head[0]))
        return end

    def columns(self, x, y, w, h, items, title="", highlight=-1, fmt="{:,}", target=None):
        """세로 막대(도형으로 그린 진짜 개체). items: [(이름, 값)], target: (이름, 값) 기준선. 자료가 자주 바뀌면 linked_chart를 쓴다."""
        if title: self.text(x, y, w, title, 11, True); y += 24; h -= 24
        values = [v or 0 for _, v in items] + ([target[1]] if target else [])
        top, low = max(values + [0]) * 1.02, min(values + [0]) * 1.02
        room, k = h - 40 - (18 if low < 0 else 0), w / len(items)
        unit = room / ((top - low) or 1)
        base = y + 20 + top * unit if top > low else y + h - 20  # 0의 자리
        foot = y + h - 20
        for i, (name, v) in enumerate(items):
            hot, none, v = i == highlight % len(items), v is None, v or 0
            bh = max(abs(v) * unit, 1)
            self.rect(x + i * k + k * .17, base - bh if v >= 0 else base, k * .66, bh, "bad" if v < 0 else "accent" if hot else "line")
            self.text(x + i * k, base - bh - 18 if v >= 0 else base + bh + 2, k, "–" if none else fmt.format(v), 12 if hot else 10.5, hot, "bad" if v < 0 else "accent" if hot else "ink", "c", 100)
            self.text(x + i * k, foot + 5, k, name, 9.5, hot, "ink" if hot else "muted", "c", 100)
        self.hline(x, base, w, "muted", .75)
        if target:
            ty = base - target[1] * unit
            self.hline(x, ty, w, "ink", 1)
            self.text(x, ty - 15, 140, f"{target[0]} {fmt.format(target[1])}", 9, True, "ink", spacing=100)
        return y + h

    def bars(self, x, y, w, items, title="", highlight=0, fmt="{:,}", row=30, label=110):
        """가로 막대: 순위·비중 비교."""
        if title: self.text(x, y, w, title, 11, True); y += 26
        top = max([abs(v or 0) for _, v in items] + [0]) or 1
        for i, (name, v) in enumerate(items):
            hot, yy = i == highlight, y + i * row
            self.text(x, yy + (row - 16) / 2, label - 8, name, 10.5, hot, spacing=100)
            none, v = v is None, v or 0
            bw = max((w - label - 48) * abs(v) / top, 1)
            self.rect(x + label, yy + row * .2, bw, row * .6, "bad" if v < 0 else "accent" if hot else "line")
            self.text(x + label + bw + 6, yy + (row - 16) / 2, 60, "–" if none else fmt.format(v), 10.5, hot, "bad" if v < 0 else "accent" if hot else "ink", spacing=100)
        return y + row * len(items)

    def steps(self, y, items, now=None, x=M, w=W - 2 * M):
        """시간 순서: [(언제, 무엇, 설명)]. now는 지금 단계 번호(0부터)."""
        k, dot, low = w / len(items), 9, y
        self.hline(x, y + dot / 2, w - k + dot, "line", 1.5)
        for i, (when, head, body) in enumerate(items):
            a = x + i * k
            self.rect(a, y, dot, dot, "accent" if now is None or i <= now else "gray", "ELLIPSE")
            self.text(a, y + 20, k - 16, when, 10, True, "accent" if i == now or now is None else "muted")
            e = self.text(a, y + 38, k - 16, head, 13, True)
            low = max(low, self.text(a, e + 4, k - 16, body, 10.5, color="muted"))
        return low

    def linked_chart(self, x, y, w, h, spreadsheet, chart):
        """Sheets 차트를 연결해 넣는다. 시트가 바뀌면 '업데이트'로 새로 고친다. chart = 차트 번호(gsheets의 chart()가 돌려준 값)."""
        self.d.req.append({"createSheetsChart": {"objectId": self.new("chart"), "spreadsheetId": spreadsheet, "chartId": chart, "linkingMode": "LINKED", "elementProperties": self.el(x, y, w, h)}})

    def image(self, x, y, w, h, url):
        """누구나 열 수 있는 이미지 주소만 된다(PNG·JPEG·GIF)."""
        self.d.req.append({"createImage": {"objectId": self.new("image"), "url": url, "elementProperties": self.el(x, y, w, h)}})
