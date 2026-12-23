"""Google Sheets 키트: 표·수식·드롭다운·조건부 서식·차트를 쌓으면 sheets.spreadsheets.batch-update 요청 파일을 만든다.

    b = Book("지출 관리", theme="pine")
    s = b.sheet("지출 내역", cols=[90, 120, 260, 110], rows=500, freeze=4)
    s.title("지출 내역", "행을 이어 쓰면 요약에 바로 반영됩니다")
    s.grid("A4", ["날짜", "항목", "내용", "금액"], rows, fmt=[DATE, None, None, WON], name="지출", types={"항목": ["회의비", "출장비"]})
    s.put("F5", "=SUM(D5:D)", num=WON, bold=True)
    b.save(outdir())
주소는 A1 표기. 값이 "="로 시작하면 수식, date는 날짜, True/False는 체크박스 값이다.
"""
import datetime as dt, re
from gkit import FONT, TONES, call, outdir, rgb, theme as _theme, use, write  # noqa: F401

WON, PCT, PCT1, DATE, MD, NUM1 = '#,##0', '0%', '0.0%', 'yyyy-mm-dd', 'm/d', '#,##0.0'
DELTA = '"▲" 0.0%;"▼" 0.0%;"–"'
cs = lambda h: {"rgbColor": rgb(h)}
STATUS = {"예정": "idle", "진행 중": "info", "완료": "good", "지연": "bad", "보류": "warn"}


def col(n):
    s = ""
    n += 1
    while n: n, r = divmod(n - 1, 26); s = chr(65 + r) + s
    return s


def cell(a1):
    m = re.fullmatch(r"\$?([A-Z]+)\$?(\d+)?", a1)
    c = 0
    for ch in m[1]: c = c * 26 + ord(ch) - 64
    return (int(m[2]) - 1 if m[2] else None), c - 1


def spark(data, kind="line", color="#1F5FBF", **o):
    """SPARKLINE 수식. 막대 진척률: spark("F5", "bar", max=1)."""
    opts = {"charttype": kind, **({"color1": color, "color2": "#E8EAED"} if kind == "bar" else {"color": color}), **o}
    return "SPARKLINE(" + data + ",{" + ";".join(f'"{k}",{v if isinstance(v, (int, float)) or str(v).startswith(("MAX", "(", "$")) else chr(34) + str(v) + chr(34)}' for k, v in opts.items()) + "})"


class Sheet:
    def __init__(self, book, sid, name, cols, rows, freeze, freeze_cols, tab, hidden):
        self.b, self.id, self.name, self.t = book, sid, name, book.t
        self.cols, self.rows, self.req, self.late = cols, rows, [], []
        grid = {"rowCount": rows, "columnCount": len(cols), "hideGridlines": True, "frozenRowCount": freeze, "frozenColumnCount": freeze_cols}
        self.props = {"sheetId": sid, "title": name, "gridProperties": grid, "tabColorStyle": cs(tab or self.t["accent"]), "hidden": hidden}
        for i, w in enumerate(cols):
            if i and w == cols[i - 1]: self.req[-1]["updateDimensionProperties"]["range"]["endIndex"] += 1; continue
            self.req.append({"updateDimensionProperties": {"range": {"sheetId": sid, "dimension": "COLUMNS", "startIndex": i, "endIndex": i + 1}, "properties": {"pixelSize": w}, "fields": "pixelSize"}})
        self.req.append({"updateDimensionProperties": {"range": {"sheetId": sid, "dimension": "ROWS", "startIndex": 0, "endIndex": rows}, "properties": {"pixelSize": 26}, "fields": "pixelSize"}})
        self.req.append({"repeatCell": {"range": {"sheetId": sid}, "cell": {"userEnteredFormat": {"textFormat": {"fontFamily": FONT, "fontSize": 10, "foregroundColorStyle": cs(self.t["ink"])}, "verticalAlignment": "MIDDLE"}},
                                        "fields": "userEnteredFormat(textFormat(fontFamily,fontSize,foregroundColorStyle),verticalAlignment)"}})

    def r(self, rng):
        a, _, z = rng.partition(":")
        (r0, c0), (r1, c1) = cell(a), cell(z or a)
        out = {"sheetId": self.id, "startColumnIndex": c0, "endColumnIndex": c1 + 1}
        if r0 is not None: out["startRowIndex"] = r0
        if r1 is not None: out["endRowIndex"] = r1 + 1
        return out

    def height(self, row, px, to=None):
        self.req.append({"updateDimensionProperties": {"range": {"sheetId": self.id, "dimension": "ROWS", "startIndex": row - 1, "endIndex": to or row}, "properties": {"pixelSize": px}, "fields": "pixelSize"}})

    @staticmethod
    def value(v):
        if v is None or v == "": return {}
        if isinstance(v, bool): x = {"boolValue": v}
        elif isinstance(v, (int, float)): x = {"numberValue": v}
        elif isinstance(v, dt.date): x = {"numberValue": (v - dt.date(1899, 12, 30)).days}
        else: x = {"formulaValue": v} if v.startswith("=") else {"stringValue": v}
        return {"userEnteredValue": x}

    def put(self, a1, values, **fmt):
        """값 하나나 2차원 목록. 서식을 함께 주면 그 범위에 입힌다."""
        if not isinstance(values, (list, tuple)): values = [[values]]
        r, c = cell(a1)
        self.req.append({"updateCells": {"start": {"sheetId": self.id, "rowIndex": r, "columnIndex": c}, "rows": [{"values": [self.value(v) for v in row]} for row in values], "fields": "userEnteredValue"}})
        if fmt: self.fmt(f"{col(c)}{r + 1}:{col(c + max(map(len, values)) - 1)}{r + len(values)}", **fmt)
        return self

    def fmt(self, rng, bold=None, size=None, color=None, bg=None, align=None, valign=None, num=None, wrap=None, pad=None, merge=False):
        f, tf = {}, {}
        if bold is not None: tf["bold"] = bold
        if size: tf["fontSize"] = size
        if color: tf["foregroundColorStyle"] = cs(self.t.get(color, color))
        if tf: f["textFormat"] = tf
        if bg: f["backgroundColorStyle"] = cs(self.t.get(bg, bg))
        if align: f["horizontalAlignment"] = {"l": "LEFT", "c": "CENTER", "r": "RIGHT"}[align]
        if valign: f["verticalAlignment"] = valign
        if num: f["numberFormat"] = {"type": "DATE" if re.search("[ymd]", re.sub('"[^"]*"', "", num)) else "PERCENT" if "%" in num else "NUMBER", "pattern": num}
        if wrap is not None: f["wrapStrategy"] = "WRAP" if wrap else "CLIP"
        if pad is not None: f["padding"] = {"left": pad, "right": pad, "top": 2, "bottom": 2}
        if f:
            fields = [f"textFormat.{k}" for k in tf] + [k for k in f if k != "textFormat"]
            self.req.append({"repeatCell": {"range": self.r(rng), "cell": {"userEnteredFormat": f}, "fields": "userEnteredFormat(" + ",".join(fields) + ")"}})
        if merge: self.req.append({"mergeCells": {"range": self.r(rng), "mergeType": "MERGE_ALL"}})
        return self

    def line(self, rng, top=None, bottom=None, inner=None, cols=None, color="line"):
        """선: top/bottom/inner(행 사이)/cols(열 사이)에 1(가늘게) 또는 2(굵게)."""
        b = lambda w: {"style": "SOLID_MEDIUM" if w == 2 else "SOLID", "colorStyle": cs(self.t["ink"] if w == 2 else self.t.get(color, color))}
        self.req.append({"updateBorders": {"range": self.r(rng), **{k: b(w) for k, w in (("top", top), ("bottom", bottom), ("innerHorizontal", inner), ("innerVertical", cols)) if w}}})
        return self

    # ── 부품 ────────────────────────────────────────────────────────────────────────────────
    def title(self, text, sub="", at="B1", span=None):
        """시트 제목과 한 줄 설명(1~2행)."""
        r, c = cell(at)
        self.height(r + 1, 42); self.height(r + 2, 24)
        self.put(at, text, bold=True, size=16, color="ink", wrap=False if span else None)
        self.put(f"{col(c)}{r + 2}", sub, size=9, color="muted")
        return self

    def section(self, a1, text, note="", end=None):
        """묶음 제목과 아래 굵은 선. note는 오른쪽 끝(end 열)에 놓인다."""
        r, c = cell(a1)
        self.put(a1, text, bold=True, size=11, color="ink")
        if note: self.put(f"{end}{r + 1}", note, size=8, color="muted", align="r")
        if end: self.line(f"{a1}:{end}{r + 1}", bottom=2)
        return self

    def grid(self, a1, head, rows, fmt=(), align="", name=None, types=None, total=False, blank=0, input_cols=()):
        """머리글이 있는 표. name을 주면 Sheets '표'(typed table)로 만들어 행을 이어 쓰면 서식·드롭다운이 따라온다.
        types: {머리글: 목록|{값: 색}|"=설정!A2:A"|"date"|"money"|"percent"|"check"}. blank는 비워 둘 여분 행 수. 마지막 데이터 행 번호를 돌려준다."""
        r, c = cell(a1)
        n, last = len(rows) + blank, col(c + len(head) - 1)
        self.put(a1, [list(head)] + [list(x) for x in rows])
        self.fmt(f"{a1}:{last}{r + 1}", bold=True, size=9, bg="soft", color="ink", valign="MIDDLE", wrap=True)
        self.height(r + 1, 30)
        self.line(f"{a1}:{last}{r + 1}", top=2, bottom=1, color="ink")
        for i in range(len(head)):
            area = f"{col(c + i)}{r + 2}:{col(c + i)}{self.rows if name else r + 1 + n}"  # 표는 이어 쓸 행까지 서식을 깔아 둔다
            f = fmt[i] if i < len(fmt) else None
            sample = next((x[i] for x in rows if i < len(x) and x[i] not in (None, "")), "")
            al = align[i] if i < len(align) else "r" if isinstance(sample, (int, float)) and not isinstance(sample, bool) or f and f not in (DATE, MD) else "c" if f or isinstance(sample, (bool, dt.date)) else "l"
            self.fmt(f"{col(c + i)}{r + 1}", align=al, pad=8)
            self.fmt(area, num=f, align=al, pad=8, color="accent" if head[i] in input_cols else None)
        self.line(f"{col(c)}{r + 2}:{last}{r + 1 + n}", inner=1, bottom=1)
        if total: self.fmt(f"{col(c)}{r + 1 + n}:{last}{r + 1 + n}", bold=True, bg="soft"); self.line(f"{col(c)}{r + 1 + n}:{last}{r + 1 + n}", top=1, bottom=2, color="ink")
        cols = []
        for i, h in enumerate(head):
            k = (types or {}).get(h)
            area = f"{col(c + i)}{r + 2}:{col(c + i)}{self.rows if name else r + 1 + n}"
            if isinstance(k, dict): self.dropdown(area, k, "ARROW").tones(area, k)  # 칩의 색은 API로 못 정한다: 화살표 드롭다운 + 조건부 서식
            elif k == "check": self.check(area)
            elif k and not isinstance(k, str) or isinstance(k, str) and k.startswith("="): self.dropdown(area, k)
            kind = {"date": "DATE", "money": "DOUBLE", "percent": "PERCENT", "check": "BOOLEAN"}.get(k if isinstance(k, str) else None)
            cols.append({"columnIndex": i, "columnName": h, **({"columnType": kind} if kind else {})})
        if name and self.b.tables:
            self.late.append({"addTable": {"table": {"name": name, "range": self.r(f"{a1}:{last}{r + 1 + n}"), "columnProperties": cols,
                                                     "rowsProperties": {"headerColorStyle": cs(self.t["soft"]), "firstBandColorStyle": cs("#FFFFFF"), "secondBandColorStyle": cs("#FFFFFF")}}}})
        return r + 1 + n

    def dropdown(self, rng, options, mode="CHIP", arrow=True):
        """목록 또는 "=설정!A2:A20" 범위에서 고르는 칩. 목록에 없는 값도 막지 않는다. 좁은 칸은 arrow=False(두 번 눌러 고르거나 바로 입력)."""
        cond = {"type": "ONE_OF_RANGE", "values": [{"userEnteredValue": options}]} if isinstance(options, str) else {"type": "ONE_OF_LIST", "values": [{"userEnteredValue": str(x)} for x in options]}
        self.late.append({"setDataValidation": {"range": self.r(rng), "rule": {"condition": cond, "showCustomUi": arrow, **({"customUiMode": mode} if self.b.chips else {}), "strict": False}}})
        return self

    def check(self, rng):
        self.late.append({"setDataValidation": {"range": self.r(rng), "rule": {"condition": {"type": "BOOLEAN"}, "showCustomUi": True}}})
        return self

    def input(self, a1, options=None, num=None):
        """사람이 고치는 칸: 옅은 노랑."""
        self.fmt(a1, bg="#FFF8DC", bold=True, align="c", color="accent", num=num)
        self.line(a1, top=1, bottom=1, color="#E3D08A")
        if options: self.dropdown(a1, options)
        return self

    def rule(self, rng, formula, bg=None, color=None, bold=None):
        """조건부 서식. 수식은 범위 왼쪽 위 칸 기준(=$F5="지연"). 먼저 쓴 규칙이 이긴다."""
        f = {}
        if bg: f["backgroundColorStyle"] = cs(self.t.get(bg, bg))
        if color or bold is not None: f["textFormat"] = {**({"foregroundColorStyle": cs(self.t.get(color, color))} if color else {}), **({"bold": bold} if bold is not None else {})}
        self.late.append({"addConditionalFormatRule": {"index": sum("addConditionalFormatRule" in x for x in self.late),
                                                       "rule": {"ranges": [self.r(rng)], "booleanRule": {"condition": {"type": "CUSTOM_FORMULA", "values": [{"userEnteredValue": formula}]}, "format": f}}}})
        return self

    def tones(self, rng, tones):
        """{값: good|warn|bad|info|idle} 상태 글자에 색."""
        a = rng.split(":")[0]
        for v, k in tones.items(): self.rule(rng, f'={a}="{v}"', bg=TONES[k][1], color=TONES[k][0], bold=True)
        return self

    def kpi(self, a1, label, value, note="", num=WON, note_num=None, trend=None, width=2, tone=None):
        """큰 숫자 카드(4행). a1이 왼쪽 위, width열을 합친다. trend는 SPARKLINE 범위."""
        r, c = cell(a1)
        a, z = col(c), col(c + width - 1)
        self.put(a1, label, size=9, color="muted", bold=True)
        self.put(f"{a}{r + 2}", value, bold=True, size=18, color=TONES[tone][0] if tone else "ink", num=num, align="l")
        self.height(r + 2, 38)
        self.fmt(f"{a}{r + 2}:{z}{r + 2}", merge=True)
        self.put(f"{a}{r + 3}", note, size=9, color="muted", num=note_num, align="l")
        if trend: self.put(f"{a}{r + 4}", "=" + spark(trend, "column", self.t["line"], lastcolor=self.t["accent"], ymin=0)); self.height(r + 4, 34); self.fmt(f"{a}{r + 4}:{z}{r + 4}", merge=True)
        self.line(f"{a}{r + 1}:{z}{r + 1}", top=2)
        self.line(f"{a}{r + 4}:{z}{r + 4}", bottom=1)
        return self

    def chart(self, a1, kind, title, domain, series, size=(520, 260), stacked=False, labels=None, legend=None, highlight=None, percent=False):
        """차트. domain·series는 "시트!A5:A16"(머리글 칸 포함). series: [(범위, 색[, "LINE"|"COLUMN"])]. kind: COLUMN BAR LINE AREA COMBO PIE."""
        r, c = cell(a1)
        src = lambda x: {"sourceRange": {"sources": [self.b.ref(x, self)]}}
        tf = lambda size, color="ink", bold=False: {"fontFamily": FONT, "fontSize": size, "bold": bold, "foregroundColorStyle": cs(self.t.get(color, color))}
        spec = {"title": title, "titleTextFormat": tf(11, bold=True), "fontName": FONT, "backgroundColorStyle": cs("#FFFFFF"), "hiddenDimensionStrategy": "SHOW_ALL", "altText": title}
        if kind == "PIE":
            spec["pieChart"] = {"domain": src(domain), "series": src(series[0][0]), "legendPosition": legend or "LABELED_LEGEND", "pieHole": .55}
        else:
            ss = []
            for i, s in enumerate(series):
                x = {"series": src(s[0]), "targetAxis": "BOTTOM_AXIS" if kind == "BAR" else "LEFT_AXIS", "colorStyle": cs(self.t.get(s[1], s[1]))}
                if kind == "COMBO": x["type"] = s[2] if len(s) > 2 else "COLUMN"
                if (kind == "COMBO" and x["type"] == "LINE") or kind == "LINE": x["lineStyle"] = {"width": 2, "type": "SOLID"}; x["pointStyle"] = {"size": 5, "shape": "CIRCLE"}
                if labels and i in labels: x["dataLabel"] = {"type": "DATA", "textFormat": tf(8), **({"placement": "INSIDE_BASE" if kind == "COMBO" else "OUTSIDE_END"} if not stacked and (kind in ("COLUMN", "BAR") or x.get("type") == "COLUMN") else {})}
                if highlight is not None: x["styleOverrides"] = [{"index": highlight, "colorStyle": cs(self.t["accent"])}]
                ss.append(x)
            axis = [{"position": "BOTTOM_AXIS", "format": tf(9, "muted")}, {"position": "LEFT_AXIS", "format": tf(9, "muted")}]
            spec["basicChart"] = {"chartType": kind, "headerCount": 1, "legendPosition": legend or ("TOP_LEGEND" if len(series) > 1 else "NO_LEGEND"), "axis": axis, "domains": [{"domain": src(domain)}], "series": ss,
                                  **({"stackedType": "PERCENT_STACKED" if percent else "STACKED"} if stacked else {})}
        self.b.charts += 1
        self.late.append({"addChart": {"chart": {"chartId": 1000 + self.b.charts, "spec": spec, "border": {"colorStyle": cs(self.t["line"])}, "position": {"overlayPosition": {"anchorCell": {"sheetId": self.id, "rowIndex": r, "columnIndex": c}, "widthPixels": size[0], "heightPixels": size[1]}}}}})
        return 1000 + self.b.charts

    def group(self, first, last):
        """행 묶기(접을 수 있음)."""
        self.late.append({"addDimensionGroup": {"range": {"sheetId": self.id, "dimension": "ROWS", "startIndex": first - 1, "endIndex": last}}})
        return self

    def protect(self, rng, why="수식 칸입니다. 고치면 요약이 어긋날 수 있습니다"):
        """수식 칸을 실수로 고칠 때 알려만 준다(막지 않음)."""
        self.late.append({"addProtectedRange": {"protectedRange": {"range": self.r(rng), "description": why, "warningOnly": True}}})
        return self


class Book:
    def __init__(self, title, theme="cobalt", plain=False, tables=None, chips=None, scheme=None, **colors):
        """Google이 요청을 거절하면: tables=False(--no-tables) '표' 없이 서식만, chips=False(--no-chips) 화살표 드롭다운, scheme=False(--no-scheme) 테마 없이, plain=True(--plain) 모두."""
        self.tables, self.chips, self.scheme = use("tables", tables, plain), use("chips", chips, plain), use("scheme", scheme, plain)
        self.title, self.t, self.sheets, self.names, self.charts = title, _theme(theme, **colors), [], [], 0

    def sheet(self, name, cols, rows=200, freeze=0, freeze_cols=0, tab=None, hidden=False):
        s = Sheet(self, len(self.sheets), name, cols, rows, freeze, freeze_cols, tab, hidden)
        self.sheets.append(s)
        return s

    def ref(self, x, here):
        name, _, rng = x.rpartition("!")
        s = next(q for q in self.sheets if q.name == name.strip("'")) if name else here
        return s.r(rng)

    def name(self, label, ref):
        """수식에 이름으로 쓰는 한 칸: name("기준일", "현황!M2"). 저장할 때 주소로 바뀐다(문서에 이름 범위를 만들지 않는다)."""
        sheet, _, a1 = ref.rpartition("!")
        self.names.append((label, sheet, re.sub(r"([A-Z]+)(\d+)", r"$\1$\2", a1)))

    def resolve(self, formula, here=None):
        """이름 → 주소. 조건부 서식(here)은 다른 시트를 바로 가리킬 수 없어 INDIRECT로 감싼다."""
        parts = re.split(r'("[^"]*")', formula)
        for i in range(0, len(parts), 2):
            for label, sheet, a1 in self.names:
                parts[i] = re.sub(rf"(?<![\w!$]){label}(?![\w!(])", lambda m: a1 if here == sheet else f"{sheet}!{a1}", parts[i])
            if here: parts[i] = re.sub(r"('[^']+'|[\w]+)!(\$[A-Z]+\$\d+(?::\$[A-Z]+\$\d+)?)", r'INDIRECT("\1!\2")', parts[i])
        return "".join(parts)

    def requests(self):
        t = self.t
        colors = dict(TEXT=t["ink"], BACKGROUND="#FFFFFF", ACCENT1=t["accent"], ACCENT2="#8C96A3", ACCENT3="#1E8A5A", ACCENT4="#D08A00", ACCENT5="#C0392B", ACCENT6="#6B7785", LINK=t["accent"])
        req = [] if not self.scheme else [{"updateSpreadsheetProperties": {"properties": {"spreadsheetTheme": {"primaryFontFamily": FONT, "themeColors": [{"colorType": k, "color": cs(v)} for k, v in colors.items()]}}, "fields": "spreadsheetTheme"}}]
        for s in self.sheets: req += s.req
        for s in self.sheets: req += s.late
        for r in req:
            for row in r.get("updateCells", {}).get("rows", []):
                for x in row["values"]:
                    v = x.get("userEnteredValue", {})
                    if "formulaValue" in v: v["formulaValue"] = self.resolve(v["formulaValue"])
            rule = r.get("addConditionalFormatRule", {}).get("rule")
            if rule:
                v = rule["booleanRule"]["condition"]["values"][0]
                v["userEnteredValue"] = self.resolve(v["userEnteredValue"], next(s.name for s in self.sheets if s.id == rule["ranges"][0]["sheetId"]))
        return req

    def save(self, folder, name=None):
        path = write(folder / ((name or re.sub(r"[^\w-]+", "_", self.title)) + ".json"), {"requests": self.requests()})
        create = write(path.with_name(path.stem + ".create.json"), {"properties": {"title": self.title, "locale": "ko_KR", "timeZone": "Asia/Seoul"}, "sheets": [{"properties": s.props} for s in self.sheets]})
        print(f"# {path} ({path.stat().st_size // 1024 + 1} KB)")
        print(call("sheets.spreadsheets.create", inputPath=str(create), fields="spreadsheetId"))
        print(call("sheets.spreadsheets.batch-update", params={"spreadsheetId": "<spreadsheetId>"}, inputPath=str(path), fields="spreadsheetId"))
        print("# https://docs.google.com/spreadsheets/d/<spreadsheetId>/edit")
        return path
