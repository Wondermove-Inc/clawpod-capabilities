"""xlkit: 보고서 품질의 엑셀을 openpyxl로 만드는 부품 모음 (themes, cell styles, KPI strip, tables, native charts).

    import sys; sys.path.insert(0, "<skill>/scripts")
    from xlkit import *
    bk = Book("board", "2026년 3분기 매장 실적")
    s = bk.sheet("요약")                       # 12-column report grid, gridlines off, A4 landscape
    s.title("…"); s.message([...]); s.kpis([...]); s.table(...); s.chart(...); s.notes([...])
    d = bk.data("데이터", "실적", cols, rows)   # filterable table + names 실적_매출 … used by the formulas
    bk.save("out.xlsx")                        # writes, recalculates with GridCraft, lists error cells

A report sheet is a grid: `at` = first grid column (1-based), `span` = how many. Every method writes at the
cursor `s.r` and moves it down, so spacing is already right. For things side by side use `with s.beside():`.
"""
import datetime, json, math, os, re, shutil, subprocess, sys, tempfile, uuid, warnings, zipfile
from contextlib import contextmanager
from xml.sax.saxutils import escape, unescape

from openpyxl import Workbook, load_workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.chart import AreaChart, BarChart, LineChart
from openpyxl.chart.axis import ChartLines
from openpyxl.chart.data_source import AxDataSource, NumDataSource, NumRef, StrRef
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.legend import LegendEntry
from openpyxl.chart.marker import Marker
from openpyxl.chart.series import Series, SeriesLabel
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.chart.text import RichText
from openpyxl.drawing.line import LineProperties
from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, TwoCellAnchor
from openpyxl.drawing.text import CharacterProperties, Font as DFont, Paragraph, ParagraphProperties
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule, FormulaRule
from openpyxl.styles.numbers import is_date_format
from openpyxl.styles import Alignment, Border, Font, NamedStyle, PatternFill, Side
from openpyxl.utils import column_index_from_string, get_column_letter as L, quote_sheetname, range_boundaries
from openpyxl.utils.datetime import to_excel
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.hyperlink import Hyperlink
from openpyxl.worksheet.pagebreak import Break
from openpyxl.worksheet.properties import PageSetupProperties
from openpyxl.worksheet.table import Table, TableStyleInfo

FONT = "맑은 고딕"  # delivery font; Office on Windows and Mac maps it, previews need a substitute

# ── themes ───────────────────────────────────────────────────────────────────────────────────────────────
# title: rule = big headline on white + ink rule | band = dark filled band | center = 공문서식 가운데 제목
# head : line = no fill, ink rules | fill = dark header | tint = light header
_T = lambda **k: k
THEMES = {
    # 임원·이사회 보고: white, ink, one cobalt accent
    "board": _T(ink="1B1F24", sub="59626E", line="D5D9DE", soft="F3F5F7", dark="1B1F24", tint="E9EDF2", accent="1D5BBF",
                second="D9772B", mute="BEC6D0", series=["1D5BBF", "7FA3D9", "BEC6D0", "D9772B"], title="rule", head="line"),
    # 재무·예산·손익: ledger green
    "ledger": _T(ink="1C2B24", sub="54635B", line="CBD6CF", soft="EFF5F1", dark="1D4B38", tint="DDEAE2", accent="1F7A55",
                 second="B9812A", mute="B9C7BF", series=["1D4B38", "4E9A78", "A9CDBB", "D2A654"], title="band", head="fill"),
    # 공공기관·행정·거래 서식: navy, centred title, tinted header
    "civic": _T(ink="1D2433", sub="565F70", line="B9C1CF", soft="F1F4F9", dark="23407A", tint="DEE6F2", accent="23407A",
                second="1F8391", mute="B8C2D3", series=["23407A", "1F8391", "9DB2D4", "C9A24B"], title="center", head="tint"),
    # 프로젝트·운영·현장: warm graphite + rust
    "works": _T(ink="2B2622", sub="675E56", line="DBD4CC", soft="F7F3EE", dark="3A332D", tint="EDE6DD", accent="B84E16",
                second="3F6C7A", mute="CDC3B8", series=["3A332D", "B84E16", "DDA98A", "3F6C7A"], title="rule", head="fill"),
    # 인사·고객·브랜드: plum
    "plum": _T(ink="2A2030", sub="645A6B", line="DAD3DF", soft="F7F3F8", dark="55305C", tint="EADFED", accent="84407E",
               second="A8731C", mute="CBBFD0", series=["55305C", "A56BA0", "D7BCD5", "C79A45"], title="band", head="tint"),
}
GOOD, WARN, BAD = "1B7347", "9A5B00", "B9302A"      # text colours, all >= 4.5:1 on white and on their fills
GOOD_BG, WARN_BG, BAD_BG = "E4F3EA", "FDF1DA", "FBE8E6"
LABEL_SIZE, AXIS_SIZE = 1050, 1000                  # chart text in 1/100 pt: readable at 100% zoom beside 10 pt cells
INPUT_BG, INPUT_FG = "FFF8DC", "0000FF"

# ── number formats. Store plain 원; the format does the scaling ───────────────────────────────────────────
WON, THOUSAND, MILLION = "#,##0;-#,##0;-", "#,##0,;-#,##0,;-", "#,##0,,;-#,##0,,;-"
MILLION1 = "#,##0.0,,;-#,##0.0,,;-"
EOK = '0\\.00,,"억"'          # 1,234,567,890 → 12.35억 (no thousands separator: up to 9,999억)
PCT, PCT0, NUM1, MULT = "0.0%", "0%", "#,##0.0;-#,##0.0;-", '0.00"배"'
DATE, MONTH, MD = "yyyy-mm-dd", "yyyy-mm", "m/d"
UP_PCT = '"▲ "0.0%;"▼ "0.0%;"–"'                 # change rate
UP_PP = '"▲ "0.0%"p";"▼ "0.0%"p";"–"'         # difference of two rates → %p
UP_MIL = '"▲ "#,##0,,;"▼ "#,##0,,;"–"'


ADDRESS = re.compile(r"('(?:[^']|'')+'|[^\s'!=]+)!\$?[A-Z]{1,3}\$?\d+")


def _is_year(vals):
    """Whole numbers 1900–2100 only: shown as 2026, never 2,026."""
    vals = [v for v in vals if v is not None]
    return bool(vals) and all(type(v) is int and 1900 <= v <= 2100 for v in vals)


def _val(v):
    """Whatever pandas or numpy hands over → something Excel can store; NaN, NaT, NA and infinity → empty."""
    if v is None or type(v).__name__ in ("NAType", "NaTType"):
        return None
    if hasattr(v, "to_pydatetime"):
        v = v.to_pydatetime()
    elif type(v).__module__ == "numpy" and hasattr(v, "item"):
        v = v.item()
    if isinstance(v, float) and not math.isfinite(v):
        return None
    return ILLEGAL_CHARACTERS_RE.sub("", v) if isinstance(v, str) else v


def _unique(name, taken, limit=None, sep=""):
    """name, or name2, name3 … when it is taken (Excel compares without case)."""
    out, n = name[:limit], 1
    while out.lower() in {t.lower() for t in taken}:
        n += 1
        out = name[:limit and limit - len(f"{sep}{n}")] + f"{sep}{n}"
    return out


def _legal(name):
    """A name Excel accepts for tables and ranges: no spaces or symbols, not starting with a digit, not a cell address (Q1)."""
    n = re.sub(r"[^\w.]", "", name) or "표"
    return "표_" + n if n[0].isdigit() or n[0] == "." or re.fullmatch(r"[A-Za-z]{1,3}\d+|[Rr]\d*([Cc]\d*)?|[Cc]\d*", n) else n


def kw(text):
    """Excel width units a text needs: Hangul counts 2, everything else 1.1."""
    return sum(2 if ord(ch) > 0x1100 else 1.1 for ch in str(text))


def status(expr, good=1.0, warn=0.95, labels=("달성", "주의", "미달")):
    """Traffic light as text (works in print and for colour-blind readers); the table colours it."""
    g, w, b = labels
    return f'=IF({expr}>={good},"● {g}",IF({expr}>={warn},"● {w}","● {b}"))'


def hangul_amount(ref):
    """Formula text: 1234500 → 일백이십삼만사천오백, 0 → 영, negative → 마이너스 …. Every Excel (no NUMBERSTRING/DBNum), up to 999조."""
    t, out = f'TEXT(ABS({ref}),"0000000000000000")', []
    for g, big in enumerate(("조", "억", "만", "")):
        for i, u in enumerate(("천", "백", "십", "")):
            d = f"MID({t},{g * 4 + i + 1},1)"
            out.append(f'IF({d}="0","",MID("일이삼사오육칠팔구",{d},1)&"{u}")')
        if big:
            out.append(f'IF(MID({t},{g * 4 + 1},4)="0000","","{big}")')
    return f'IF(ROUND({ref},0)=0,"영",IF({ref}<0,"마이너스 ","")&{"&".join(out)})'


# formula pieces for Book.derive(); {열} is the source cell of the same row
def clean_text(x):
    return f'TRIM(SUBSTITUTE({x},CHAR(160)," "))'


def clean_num(x):
    """12,500원 · ₩12,500 · " 12500 " → 12500; unreadable → "확인"."""
    t = x
    for ch in (",", "원", "₩", "￦", " "):
        t = f'SUBSTITUTE({t},"{ch}","")'
    return f'IF(ISNUMBER({x}),{x},IFERROR(VALUE({t}),"확인"))'


def clean_date(x):
    """2026-11-03 · 2026.11.3. · 2026/11/03 · 20261103 · 2026년 11월 3일 → a date; unreadable → "확인"."""
    t = f'SUBSTITUTE({x}," ","")'
    for ch in (".", "/", "년", "월"):
        t = f'SUBSTITUTE({t},"{ch}","-")'
    t = f'SUBSTITUTE({t},"일","")'
    eight = lambda v: f"DATE(INT({v}/10000),MOD(INT({v}/100),100),MOD({v},100))"
    return (f'IF(ISNUMBER({x}),IF({x}>19000000,{eight(x)},{x}),IFERROR(IF(LEN(TRIM({x}))=8,{eight(f"VALUE({x})")},DATEVALUE(IF(RIGHT({t})="-",LEFT({t},LEN({t})-1),{t}))),"확인"))')


def clean_map(x, table):
    """Spelling table lookup: variant in the first column → standard name in the second; not listed → "미분류"."""
    return f'IFERROR(VLOOKUP({clean_text(x)},{table},2,FALSE),"미분류")'


class Col:
    """Table column. kind: None | "status" (traffic light) | "delta" (green up / red down; good="down" flips it).
    bar=True draws a flat in-cell bar behind the value, bar="only" hides the number. strong=True emphasises the column."""

    def __init__(self, head, span=1, fmt=None, align=None, kind=None, bar=False, bar_max=None, strong=False, good="up",
                 color=None, wrap=False, style=None):
        self.__dict__.update(locals())


def _past(cells, limit):
    """Expression: a warning while rows stand below the range the formulas read, else ""."""
    return f'IF(COUNTA({cells})>0,"● 확인: 수식이 읽는 {limit:,}행을 넘어 "&TEXT(COUNTA({cells}),"#,##0")&"행이 빠졌습니다","")'


class Ref:
    """Result of table()/data(): addresses for charts and formulas. data() and derive() add .capacity, .overflow (expression:
    how many rows stand below the prepared range) and .warning (expression: the sentence saying so, or "")."""

    def __init__(self, ws, first, last, letters, total=None, names=None):
        self.ws, self.first, self.last, self.letters, self.total, self.names = ws, first, last, letters, total, names or {}

    def __getitem__(self, head):
        """data()/derive(): defined name of a column, d["매출"] → "실적_매출"."""
        return self.names[head]

    def col(self, i):
        return f"{quote_sheetname(self.ws.title)}!${self.letters[i]}${self.first}:${self.letters[i]}${self.last}"

    def block(self):
        """The whole body, e.g. for VLOOKUP."""
        return f"{quote_sheetname(self.ws.title)}!${self.letters[0]}${self.first}:${self.letters[-1]}${self.last}"

    def cell(self, r, i, sheet=True):
        """r: 0-based body row, or "total"."""
        row = self.total if r == "total" else self.first + r
        return (f"{quote_sheetname(self.ws.title)}!" if sheet else "") + f"${self.letters[i]}${row}"


class Book:
    def __init__(self, theme="board", title="", author="", org=""):
        self.t, self.name, self.org = THEMES[theme], title, org
        self.wb = Workbook()
        self.wb.remove(self.wb.active)
        self.wb.properties.title, self.wb.properties.creator = title, author or org
        self.sheets, self._bars, self._sparks = [], [], []
        self.wb._fonts[0] = self.wb._named_styles["Normal"].font = Font(name=FONT, size=10, color=self.t["ink"])
        self._styles()

    def _styles(self):
        t, hair = self.t, Side(style="thin", color=self.t["line"])
        hd = {"line": (None, t["ink"], Border(top=Side(style="medium", color=t["ink"]), bottom=Side(style="thin", color=t["ink"]))),
              "fill": (t["dark"], "FFFFFF", Border()),
              "tint": (t["tint"], t["ink"], Border(top=Side(style="medium", color=t["dark"]), bottom=Side(style="thin", color=t["dark"])))}[t["head"]]
        row = Border(bottom=hair)
        # name: size, bold, colour, fill, horizontal, border, indent
        self.spec = {
            "K 제목": (20, True, t["ink"], None, "left", None, 0), "K 부제": (10, False, t["sub"], None, "left", None, 0),
            "K 핵심": (12, True, t["ink"], None, "left", None, 1), "K 구역": (12, True, t["ink"], None, "left", None, 0),
            "K 표머리": (10, True, hd[1], hd[0], "center", hd[2], 0), "K 본문": (10, False, t["ink"], None, "left", row, 0),
            "K 숫자": (10, False, t["ink"], None, "right", row, 0),
            "K 합계": (10, True, t["ink"], t["soft"], "right", Border(top=Side(style="thin", color=t["ink"]), bottom=Side(style="medium", color=t["ink"])), 0),
            "K 강조": (10, True, t["accent"], None, "right", row, 0),
            "K 입력": (10, False, INPUT_FG, INPUT_BG, "right", Border(*(Side(style="thin", color="D8C98A"),) * 4), 0),
            "K 주석": (9, False, t["sub"], None, "left", None, 0), "K 링크": (9, False, t["accent"], None, "left", None, 0),
            "K 지표명": (10, False, t["sub"], None, "left", None, 1), "K 지표값": (22, True, t["ink"], None, "left", None, 1),
            "K 빈칸": (10, False, t["ink"], None, "left", None, 0)}
        for name, (sz, b, c, fill, h, bd, ind) in self.spec.items():
            st = NamedStyle(name=name, font=Font(name=FONT, size=sz, bold=b, color=c), alignment=Alignment(horizontal=h, vertical="center", indent=ind))
            if fill:
                st.fill = PatternFill("solid", fgColor=fill)
            if bd:
                st.border = bd
            self.wb.add_named_style(st)

    def sheet(self, name, cols=12, colw=11, landscape=True, tab=None, nav=True, one_page=False):
        """one_page: print on exactly one A4 page (dashboards, forms). Otherwise one page wide, any number long."""
        clean = _unique(re.sub(r"[\[\]:*?/\\]", " ", str(name)).strip("' ") or "시트", [x.ws.title for x in self.sheets], 31).strip()
        if clean != name:
            print(f'note: sheet name "{name}" → "{clean}" (Excel: 31 characters, no []:*?/\\, no repeats); use this name in formulas')
        s = Sheet(self, clean, cols, colw, landscape, nav)
        s.fit_height = int(one_page)
        if tab:
            s.ws.sheet_properties.tabColor = tab
        self.sheets.append(s)
        return s

    def name_ref(self, name, ref):
        self.wb.defined_names[name] = DefinedName(name, attr_text=ref)
        return name

    def data(self, sheet, table, cols, rows, title=None, note=None, capacity=None, freeze=0, tab=None, grow=True):
        """Filterable Excel table. Every column gets the name `<table>_<head>` (symbols dropped) covering `capacity` rows
        (default 10,000 or twice the data), so SUMIFS(실적_매출,실적_월,…) also counts rows appended later, by hand, by paste
        or by code. grow=False for logs and originals (no "append here" hint). freeze: columns to freeze."""
        cols, rows, seen = [c if isinstance(c, Col) else Col(c) for c in cols], [[_val(v) for v in r] for r in rows], []
        for c in cols:  # Excel tables need distinct headers
            c.source, c.head = c.head, _unique(str(c.head).strip() or "열", seen)
            seen.append(c.head)
        cap, wid = capacity or max(10000, 2 * len(rows)), []
        used = [t for x in self.wb for t in x.tables]
        table, asked = _unique(_legal(table), used), table
        for j, c in enumerate(cols):
            shown = [("0000-00-00" if hasattr(v, "year") else f"{v:,.0f}" if isinstance(v, (int, float)) and c.fmt != "0" else str(v)) for v in (r[j] for r in rows[:300]) if v is not None and not str(v).startswith("=")]
            wid.append(max(9, min(46, max([kw(c.head) + 4] + [kw(v) + 2 for v in shown]))))
        s = self.sheet(sheet, cols=len(cols), colw=wid, nav="back", tab=tab)
        ws = s.ws
        s.title(title or sheet, compact=True)
        if note:
            s.text(note, "K 주석")
        h = s.r + 2
        past = f"{quote_sheetname(s.ws.title)}!$B${h + cap + 1}:$B$1048576"
        hint = f"행을 표 바로 아래에 이어 붙이면 보고서 수식에 자동 반영됩니다(최대 {cap:,}행)." if grow else ""
        s.text(f'=IF(COUNTA({past})>0,{_past(past, cap)},"{hint}")', "K 주석")
        self.sheets[-1].lights(f"B{h - 2}")
        s.space(6)
        for j, c in enumerate(cols, 2):
            ws.cell(h, j, c.head).style = "K 표머리"
        ws.row_dimensions[h].height = 24
        styles, years = {}, {j for j in range(len(cols)) if not cols[j].fmt and _is_year([r[j] for r in rows])}
        for i, r in enumerate(rows, h + 1):
            for j, (v, c) in enumerate(zip(r, cols), 2):
                x = ws.cell(i, j, v)
                if x.data_type == "f":  # source text such as "=SUM" stays text
                    x.data_type = "s"
                if j not in styles:  # style once per column (from its first value), then share the id: fast for long data
                    v = next((q[j - 2] for q in rows if q[j - 2] is not None), None)
                    num = isinstance(v, (int, float)) or c.fmt in (WON, THOUSAND, MILLION, PCT)
                    x.style = c.style or ("K 숫자" if num else "K 본문")
                    x.number_format = "0" if j - 2 in years else c.fmt or (DATE if hasattr(v, "year") else "#,##0" if num else "General")
                    if c.align or hasattr(v, "year") or j - 2 in years:
                        x.alignment = Alignment(horizontal=c.align or "center", vertical="center")
                    styles[j] = x._style
                else:
                    x._style = styles[j]
        last = h + max(len(rows), 1)
        tb = Table(displayName=table, ref=f"B{h}:{L(len(cols) + 1)}{last}")
        tb.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=False)
        ws.add_table(tb)
        names = self._column_names(table, cols, ws, h, cap)
        if table != asked or any(c.head != c.source for c in cols) or len(set(names.values()) & {f"{table}_" + re.sub(r"[^\w]", "", c.source) for c in cols}) < len(cols):
            print(f'note: data("{sheet}") names in use: {", ".join(names.values())}')
        ws.freeze_panes = ws.cell(h + 1, 2 + freeze)
        ws.print_title_rows = f"{h}:{h}"
        s.r, s.helper = last + 1, True
        ref = Ref(ws, h + 1, last, [L(j) for j in range(2, len(cols) + 2)], names=names)
        ref.capacity, ref.overflow, ref.warning = cap, f"COUNTA({past})", _past(past, cap)
        return ref

    def _column_names(self, table, cols, ws, head, cap):
        """Defined name per column, distinct even when two headers differ only in symbols."""
        names = {}
        for j, c in enumerate(cols, 2):
            nm = _unique(f"{table}_" + re.sub(r"[^\w]", "", c.head), list(names.values()))
            names[c.head] = self.name_ref(nm, f"{quote_sheetname(ws.title)}!${L(j)}${head + 1}:${L(j)}${head + cap}")
        return names

    def derive(self, sheet, table, src, cols, key, skip=None, skip_label="중복", rows=None, note=None):
        """Live cleaning: one formula row per row of a data() sheet, so raw rows pasted later are cleaned by themselves.
        cols: [(Col or head, formula), …]. In formulas {열} is that source cell, or a column derived earlier; {열:all} the whole
        source column; {n} the row's number. key: source column that is empty in unused rows. skip: condition for rows to leave out,
        e.g. "MATCH({주문번호},{주문번호:all},0)<{n}" (repeats). The columns get names like data()'s: 정제_금액.
        rows: how many are prepared (default 5,000); put ref.overflow or ref.warning on the summary so nothing is left out silently."""
        cols = [(c if isinstance(c, Col) else Col(c), f) for c, f in cols]
        n, q = min(rows or 5000, src.capacity), quote_sheetname(src.ws.title)
        note = note or f"'{src.ws.title}'을 행마다 수식으로 정리한 표입니다({n:,}행까지). 고치지 않습니다."
        k = src.letters[list(src.names).index(key)]
        past = f"{q}!${k}${src.first + n}:${k}$1048576"
        s = self.calc(sheet, note=f'=IF(COUNTA({past})>0,{_past(past, n)},"{note}")')
        ws, h, table = s.ws, s.r, _legal(table)
        s.lights("B3")
        heads = [Col("처리"), *[c for c, _ in cols]]
        for j, c in enumerate(heads, 2):
            ws.cell(h, j, c.head).style = "K 표머리"
            ws.column_dimensions[L(j)].width = max(11, kw(c.head) + 4)
        letters = dict(zip(src.names, src.letters))
        own = {c.head: L(j) for j, c in enumerate(heads, 2)}
        base = {**{f"{{{k}:all}}": f"{q}!${v}${src.first}:${v}${src.first + n - 1}" for k, v in letters.items()}}

        def fill(f, i):
            f = re.sub(r"\{[^{}]+:all\}", lambda m: base[m[0]], f).replace("{n}", str(i + 1))
            return re.sub(r"\{([^{}]+)\}", lambda m: f"{q}!${letters[m[1]]}{src.first + i}" if m[1] in letters else f"${own[m[1]]}{h + 1 + i}", f)
        for i in range(n):
            r = h + 1 + i
            ws[f"B{r}"] = fill(f'=IF({{{key}}}="","",' + (f'IF({skip},"{skip_label}","사용"))' if skip else '"사용")'), i)
            for j, (c, f) in enumerate(cols, 3):
                x = ws.cell(r, j, f'=IF($B{r}<>"사용","",{fill(f, i)})')
                if c.fmt:
                    x.number_format = c.fmt
                if c.align or c.fmt in (DATE, MONTH):
                    x.alignment = Alignment(horizontal=c.align or "center")
        s.cols, s.r = len(heads), h + n + 1
        ws.freeze_panes = ws.cell(h + 1, 2)
        ref = Ref(ws, h + 1, h + n, [L(j) for j in range(2, len(heads) + 2)], names=self._column_names(table, heads, ws, h, n))
        ref.capacity, ref.overflow, ref.warning = n, f"COUNTA({past})", _past(past, n)
        return ref

    def monthly(self, sheet, table, groups, fields, start, values=None, months=60, carry=(), title=None, sub=None, meta=None):
        """Input form: one row per month, one block of `fields` per group (지점·팀·상품), filled in by hand every month.
        fields: names or Col(name, fmt=…). values: {group: [[field values of month 1], …]}. carry: fields that repeat the
        last typed value when left empty (임차료). Returns a Monthly: .now(), .window(), .cats() follow the latest complete month;
        .notice says which cell keeps a later month from counting (also shown above the form)."""
        fields = [f if isinstance(f, Col) else Col(f, fmt="#,##0") for f in fields]
        nf = len(fields)
        s = self.sheet(sheet, cols=1 + nf * len(groups), colw=[10] + [max(9, min(14, kw(f.head) + 3)) for f in fields] * len(groups))
        s.title(title or sheet, sub=sub or "노란 칸에 매달 한 줄씩 채웁니다" + (f". 비워 두면 앞 달 값을 쓰는 항목: {', '.join(carry)}" if carry else ""), meta=meta)
        note = s.r
        s.r += 1
        s.put(s.r, 1, None, "K 표머리")
        for k, g in enumerate(groups):
            s.put(s.r, 2 + k * nf, g, "K 표머리", span=nf)
        s.height(s.r, 22)
        h = s.r + 1
        for j, x in enumerate(["월"] + [f.head for f in fields] * len(groups), 1):
            s.put(h, j, x, "K 표머리", h="center", wrap=True)
        s.height(h, 24)
        filled = max((len(v) for v in (values or {}).values()), default=0)
        for i in range(months):
            r = h + 1 + i
            s.put(r, 1, datetime.date(start.year + (start.month - 1 + i) // 12, (start.month - 1 + i) % 12 + 1, 1), "K 본문", fmt=MONTH, h="center")
            for k, g in enumerate(groups):
                row = (values or {}).get(g, [])
                for j, f in enumerate(fields):
                    s.put(r, 2 + k * nf + j, _val(row[i][j]) if i < len(row) else None, "K 입력", fmt=f.fmt)
        ws = s.ws
        for k in range(1, len(groups)):  # a stronger line between groups
            for r in range(h - 1, h + 1 + months):
                s.border(r, 2 + k * nf, 1, left=("medium", self.t["sub"]))
        dv = DataValidation(type="decimal", operator="between", formula1="-1E+15", formula2="1E+15", allow_blank=True, errorStyle="warning", showErrorMessage=True, errorTitle="숫자 확인", error="숫자가 아닙니다. 그대로 넣을까요?")
        ws.add_data_validation(dv)
        dv.add(f"C{h + 1}:{L(1 + s.cols)}{h + months}")
        ws.freeze_panes = ws.cell(h + 1, 3)
        ws.print_title_rows = f"{h - 1}:{h}"
        ws.print_area = f"B2:{L(1 + s.cols)}{h + min(months, max(12, math.ceil(filled / 12) * 12))}"  # paper: whole years that hold data
        s.r = h + months + 1
        m = Monthly(self, s, _legal(table), groups, fields, h, months, carry)
        s.put(note, 1, f"={m.notice}", "K 주석", span=s.cols, bold=True)
        s.lights(f"B{note}")
        s.height(note, 20)
        return m

    def calc(self, name="계산", note="보고서 시트의 차트와 지표가 읽는 중간 계산입니다. 직접 고치지 않습니다."):
        """Sheet for helper tables that feed charts and KPIs. Goes last, grey tab, same table() calls."""
        s = self.sheet(name, cols=14, colw=13, tab="A6A6A6", nav="back")
        s.title(name, compact=True)
        s.text(note, "K 주석", over=True)
        s.r += 1
        s.helper = True
        return s

    def _chart_data(self):
        if not getattr(self, "cd", None):
            self.cd = self.calc("차트 데이터")
            self.cd.ws["B3"] = "차트가 읽는 값입니다(다른 시트 링크). #N/A는 자료가 없어 선을 끊은 자리입니다. 비어 보이는 칸은 차트 라벨을 숨기려고 표시 형식만 ;;;으로 둔 것이고 값은 들어 있습니다."
        return self.cd

    def ranking(self, names, value, top=10, capacity=100, sheet="순위 계산", fmt="#,##0"):
        """Live ranking: distinct names → value → rank → sorted. A new name in appended rows enters by itself.
        value: formula with {k} for the name, e.g. "SUMIFS(실적_매출,실적_매장,{k})". Result: .names and .values are cell
        addresses, best first, ready for table rows and for chart(kind="bar")."""
        s = next((x for x in self.sheets if x.ws.title == sheet), None)
        if not s:
            s = self.calc(sheet)
            s.free = 2
        ws, c, r0 = s.ws, s.free, 6
        s.free += 6
        s.cols = max(s.cols, s.free)
        s.r = max(s.r, r0 + capacity + 1)
        a, b, d, e, f = (L(c + i) for i in range(5))
        for i, x in enumerate(("항목", "값", "순위", "상위", "상위 값")):
            ws.cell(r0, c + i, x).style = "K 표머리"
            ws.column_dimensions[L(c + i)].width = 14
        lo, hi, sh = r0 + 1, r0 + capacity, quote_sheetname(sheet)
        for r in range(lo, hi + 1):
            ws[f"{a}{r}"] = f'=IFERROR(INDEX({names},MATCH(0,INDEX(COUNTIF({a}${r0}:{a}{r - 1},{names})+({names}=""),0),0)),"")'
            ws[f"{b}{r}"] = f'=IF({a}{r}="","",{value.replace("{k}", f"{a}{r}")})'
            ws[f"{d}{r}"] = f'=IF(ISNUMBER({b}{r}),RANK({b}{r},{b}${lo}:{b}${hi})+COUNTIF({b}${lo}:{b}{r},{b}{r})-1,"")'
            ws[f"{b}{r}"].number_format = fmt
        for i in range(top):
            for col, src in ((e, a), (f, b)):
                ws[f"{col}{lo + i}"] = f'=IFERROR(INDEX({src}${lo}:{src}${hi},MATCH({i + 1},{d}${lo}:{d}${hi},0)),"")'
                ws[f"{col}{lo + i}"].number_format = fmt
        out = lambda: None
        out.names, out.values = ([f"{sh}!${x}${lo + i}" for i in range(top)] for x in (e, f))
        return out

    # ── save ─────────────────────────────────────────────────────────────────────────────────────────────
    def save(self, path):
        back = [s for s in self.sheets if s.ws.sheet_properties.tabColor and s.ws.sheet_properties.tabColor.rgb == "00A6A6A6"]
        for s in self.sheets:
            if s.helper:  # xlsx_to_pdf.py leaves these out; the mark follows the sheet when it is renamed or moved
                s.ws.defined_names["_xlkit_helper"] = DefinedName("_xlkit_helper", attr_text="TRUE", hidden=True)
        self.sheets = [s for s in self.sheets if s not in back] + back  # helper sheets last
        self.wb._sheets = [s.ws for s in self.sheets]
        for s in self.sheets:
            s._finish()
        self.wb.active = 0
        self.wb.calculation.fullCalcOnLoad = True
        self.wb.save(path)
        self._extend(path)
        recalc(path)

    def _extend(self, path):
        """What openpyxl cannot write: flat data bars and native sparklines (Excel 2010+ extension parts)."""
        if not (self._bars or self._sparks):
            return
        x14 = 'xmlns:x14="http://schemas.microsoft.com/office/spreadsheetml/2009/9/main"'
        xm = 'xmlns:xm="http://schemas.microsoft.com/office/excel/2006/main"'
        tmp = path + ".tmp"
        with zipfile.ZipFile(path) as zi, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
            for it in zi.infolist():
                data = zi.read(it.filename)
                m = re.fullmatch(r"xl/worksheets/sheet(\d+)\.xml", it.filename)
                if m:
                    title = self.wb.worksheets[int(m[1]) - 1].title
                    x, ext = data.decode("utf-8"), ""
                    bars = [b for b in self._bars if b[0] == title]
                    rules = ""
                    # shortcut: no minLength/maxLength (Excel then draws 0 as a 10% stub), because GridCraft opens a warning box for them
                    for _, rng, color, mx in bars:
                        gid = "{" + str(uuid.uuid4()).upper() + "}"
                        x = re.sub(rf'(<conditionalFormatting sqref="{re.escape(rng)}">(?:(?!</conditionalFormatting>).)*?<cfRule type="dataBar"[^>]*>(?:(?!</cfRule>).)*</dataBar>)(</cfRule>)',
                                   rf'\1<extLst><ext {x14} uri="{{B025F937-C7B1-47D3-B67F-A62EFF666E3E}}"><x14:id>{gid}</x14:id></ext></extLst>\2', x, count=1, flags=re.S)
                        top = f'<x14:cfvo type="num"><xm:f>{mx}</xm:f></x14:cfvo>' if mx else '<x14:cfvo type="max"/>'
                        rules += (f'<x14:conditionalFormatting {xm}><x14:cfRule type="dataBar" id="{gid}"><x14:dataBar gradient="0" negativeBarColorSameAsPositive="1" axisPosition="none">'
                                  f'<x14:cfvo type="num"><xm:f>0</xm:f></x14:cfvo>{top}'
                                  f'</x14:dataBar></x14:cfRule><xm:sqref>{rng}</xm:sqref></x14:conditionalFormatting>')
                    if rules:
                        ext += f'<ext {x14} uri="{{78C0D931-6437-407d-A8EE-F0AAD7539E65}}"><x14:conditionalFormattings>{rules}</x14:conditionalFormattings></ext>'
                    groups = ""
                    for _, cell, src, kind, color in [p for p in self._sparks if p[0] == title]:
                        groups += (f'<x14:sparklineGroup {"" if kind == "line" else f"type=\"{kind}\" "}displayEmptyCellsAs="gap" last="1"><x14:colorSeries rgb="FF{self.t["mute"] if kind == "column" else color}"/>'
                                   f'<x14:colorLast rgb="FF{color}"/><x14:sparklines><x14:sparkline><xm:f>{escape(src)}</xm:f><xm:sqref>{cell}</xm:sqref></x14:sparkline></x14:sparklines></x14:sparklineGroup>')
                    if groups:
                        ext += f'<ext {x14} uri="{{05C60535-1F16-4fd2-B633-F4F36F0B64E0}}"><x14:sparklineGroups {xm}>{groups}</x14:sparklineGroups></ext>'
                    if ext:
                        x = x.replace("</worksheet>", f"<extLst>{ext}</extLst></worksheet>")
                    data = x.encode("utf-8")
                zo.writestr(it, data)
        os.replace(tmp, path)


class Monthly:
    """Reading side of Book.monthly(). A field may be an expression: "{매출}-{임차료}-{인건비}"."""

    def __init__(self, bk, s, table, groups, fields, head, months, carry):
        q, nf = quote_sheetname(s.ws.title), len(fields)
        self.months, self.names = months, {}
        c = bk.calc(f"{s.ws.title} 계산")
        cell = lambda k, j, i: f"{q}!${L(3 + k * nf + j)}{head + 1 + i}"
        need = [(k, j) for k in range(len(groups)) for j, f in enumerate(fields) if f.head not in carry]
        kept = [(k, j) for k in range(len(groups)) for j, f in enumerate(fields) if f.head in carry]
        t = c.table([Col("월", fmt=MONTH), Col("다 채움", fmt="0"), *[Col(f"{groups[k]} {fields[j].head}", fmt=fields[j].fmt) for k, j in kept]],
                    [[f"={q}!$B{head + 1 + i}", f"=IF({'+'.join(f'ISNUMBER({cell(k, j, i)})' for k, j in need)}={len(need)},1,0)",
                      *[f"=IF(ISNUMBER({cell(k, j, i)}),{cell(k, j, i)},{f'{L(4 + x)}{c.r + i}' if i else 0})" for x, (k, j) in enumerate(kept)]] for i in range(months)])
        c.section("입력이 끝난 달 수")
        c.put(c.r, 1, f"=IFERROR(MATCH(0,{t.col(1)},0)-1,{months})", "K 숫자", fmt="0")
        self.count = bk.name_ref(f"{table}_입력월수", c.addr(c.r, 1))
        c.r += 2
        self.month = bk.name_ref(f"{table}_월", t.col(0))
        for k, g in enumerate(groups):
            for j, f in enumerate(fields):
                ref = t.col(2 + kept.index((k, j))) if (k, j) in kept else f"{q}!${L(3 + k * nf + j)}${head + 1}:${L(3 + k * nf + j)}${head + months}"
                self.names[g, f.head] = bk.name_ref(_unique(_legal(f"{table}_{g}_{f.head}"), list(self.names.values())), ref)

        # what keeps the next month from counting: the first empty or non-numeric cell, once someone has typed past the last full month
        n, past = self.count, f"{q}!$C${head + months + 1}:${L(2 + nf * len(groups))}$1048576"
        c.section("다음 달 입력 상태")
        v = c.table([Col("칸", 2), "적힌 값", Col("숫자", fmt="0"), Col("뒤에 적은 칸", fmt="0")],
                    [[f"{groups[k]} {fields[j].head}", f'=INDEX({x},MIN({months},{n}+1))&""', f"=IF(ISNUMBER(INDEX({x},MIN({months},{n}+1))),1,0)",
                      f"=COUNTA({x})-IF({n}=0,0,COUNTA(INDEX({x},1):INDEX({x},MAX(1,{n}))))"] for k, j in need for x in [self.names[groups[k], fields[j].head]]])
        miss, bad = f"COUNTIF({v.col(2)},0)", f"MATCH(0,{v.col(2)},0)"
        month = lambda i: f'TEXT(INDEX({self.month},{i}),"m월")'
        c.section("안내 문장")
        c.put(c.r, 1, f'=IF(COUNT({past})>0,"● 확인: 준비한 {months}개월을 넘어 적은 칸 "&COUNT({past})&"개는 반영되지 않습니다",IF(OR({n}>={months},SUM({v.col(3)})=0),"",'
              f'"● 확인: "&{month(f"MIN({months},{n}+1)")}&" "&INDEX({v.col(0)},{bad})&IF({miss}>1," 외 "&({miss}-1)&"칸","")&IF(INDEX({v.col(1)},{bad})="",": 빈칸이라 ",": 숫자가 아니라서 ")'
              f'&IF({n}=0,"아직 반영한 달이 없습니다",{month(f"MAX(1,{n})")}&"까지만 반영했습니다")))', "K 본문", span=8)
        self.notice = c.addr(c.r, 1)
        c.r += 1

    def _at(self, group, field, idx):
        f = field if "{" in field else "{" + field + "}"
        return "(" + re.sub(r"\{([^{}]+)\}", lambda m: f"INDEX({self.names[group, m[1]]},{idx})", f) + ")"

    def now(self, group, field, back=0):
        """Expression (no "="): value in the latest complete month, or `back` months before it (#N/A while there is no such
        month: comparisons in kpis() and kind="delta" columns then print "자료 없음" or "–"; elsewhere wrap it in IFERROR)."""
        return self._at(group, field, f"IF({self.count}>{back},{self.count}-{back},NA())" if back else f"MAX(1,{self.count})")

    def label(self, fmt="yyyy년 m월"):
        return f'TEXT(INDEX({self.month},MAX(1,{self.count})),"{fmt}")'

    def cats(self, n=12):
        """Month labels for a chart: the n months ending with the latest one (the first n while there are fewer)."""
        return [f'=TEXT(INDEX({self.month},MAX(0,{self.count}-{n})+{i + 1}),"yy.m")' for i in range(n)]

    def window(self, group, field, n=12):
        """Matching values; months not filled in yet stay empty, so lines stop and bars wait."""
        return [f'=IF(MAX(0,{self.count}-{n})+{i + 1}>{self.count},"",{self._at(group, field, f"MAX(0,{self.count}-{n})+{i + 1}")})' for i in range(n)]


# ── existing files ───────────────────────────────────────────────────────────────────────────────────────
def _plain(data):
    """Part as text with the main namespace unprefixed: <x:c> (Open XML SDK, many ERP exports) → <c>. Same meaning in XML."""
    x = data.decode("utf-8")
    root = re.search(r"<(\w+):\w+[^>]*>", x) if re.match(r"(?:\ufeff)?\s*(?:<\?[^>]*\?>\s*)?<\w+:", x) else None
    if root and f"xmlns:{root[1]}=" in root[0] and " xmlns=" not in root[0]:
        x = x.replace(f"<{root[1]}:", "<").replace(f"</{root[1]}:", "</").replace(f"xmlns:{root[1]}=", "xmlns=", 1)
    return x


def _sheet_parts(z):
    """zip part name → sheet name."""
    rel, out = {}, {}
    for m in re.finditer(r"<Relationship [^>]*>", _plain(z.read("xl/_rels/workbook.xml.rels"))):
        rel[re.search(r'\bId="([^"]+)"', m[0])[1]] = re.search(r'\bTarget="([^"]+)"', m[0])[1]
    for m in re.finditer(r"<sheet [^>]*>", _plain(z.read("xl/workbook.xml"))):
        t = rel[re.search(r'\b\w+:id="([^"]+)"', m[0])[1]]
        out[t[1:] if t.startswith("/") else "xl/" + t] = unescape(re.search(r'\bname="([^"]*)"', m[0])[1], {"&quot;": '"', "&apos;": "'"})
    return out


def _date_style(styles, sid):
    """(styles.xml, index): cell style `sid`, or a copy of it that shows a date when it does not already."""
    m = re.search(r"(<cellXfs[^>]*>)(.*?)(</cellXfs>)", styles, re.S)
    xfs = re.findall(r"<xf\b[^>]*?/>|<xf\b.*?</xf>", m[2], re.S)
    old = xfs[sid]
    nid = re.search(r'\bnumFmtId="(\d+)"', old)
    code = re.search(rf'<numFmt\b(?=[^>]*numFmtId="{nid[1] if nid else 0}")[^>]*formatCode="([^"]*)"', styles)
    if nid and (14 <= int(nid[1]) <= 22 or 45 <= int(nid[1]) <= 47 or code and is_date_format(unescape(code[1], {"&quot;": '"'}))):
        return styles, sid
    new = re.sub(r'\s(?:numFmtId|applyNumberFormat)="\w*"', "", old).replace("<xf", '<xf numFmtId="14" applyNumberFormat="1"', 1)
    if new in xfs:
        return styles, xfs.index(new)
    head = re.sub(r'count="\d+"', f'count="{len(xfs) + 1}"', m[1])
    return styles[:m.start()] + head + m[2] + new + m[3] + styles[m.end():], len(xfs)


def edit(src, dst, cells):
    """Change cell contents of an existing workbook and nothing else: edit("a.xlsx", "b.xlsx", {"자료!C2": 100, "자료!E1": "=SUM(C2:C9)"}).
    Works on the file's own XML, so formats, pictures, grouped shapes, controls, charts, pivots and macros stay as they were.
    Values: number, text, date, bool, None (clear) or "=formula" (English function names). A new cell takes the look of the
    cell above it, dates get a date format. Then recalculates."""
    todo = {}
    for a, v in cells.items():
        sheet, ref = a.rsplit("!", 1)
        ref = ref.replace("$", "").upper()
        todo.setdefault(sheet.strip("'").replace("''", "'"), {})[int(re.search(r"\d+", ref)[0]), column_index_from_string(re.match(r"[A-Z]+", ref)[0])] = _val(v)
    with zipfile.ZipFile(src) as z:
        names, items = _sheet_parts(z), z.infolist()
        parts = {i.filename: z.read(i.filename) for i in items}
    epoch = load_workbook(src, read_only=True).epoch
    if set(todo) - set(names.values()):
        raise KeyError(f"no such sheet: {set(todo) - set(names.values())}; sheets are {list(names.values())}")

    def body(v):
        if v is None:
            return "", ""
        if isinstance(v, bool):
            return ' t="b"', f"<v>{int(v)}</v>"
        if isinstance(v, (int, float)):
            return "", f"<v>{v!r}</v>"
        if isinstance(v, (datetime.date, datetime.time)):
            return "", f"<v>{to_excel(v, epoch)}</v>"
        if v.startswith("="):
            return "", f"<f>{escape(v[1:])}</f>"
        return ' t="inlineStr"', f'<is><t xml:space="preserve">{escape(v)}</t></is>'
    cell = lambda row, ref: re.search(rf'<c\b[^>]*?\br="{ref}"[^>]*?(?:/>|>.*?</c>)', row, re.S)
    line = lambda x, rn: re.search(rf'<row\b[^>]*?\br="{rn}"[^>]*?(?:/>|>.*?</row>)', x, re.S)
    styles = _plain(parts["xl/styles.xml"])
    before = styles
    for part, sheet in names.items():
        x = _plain(parts[part]) if todo.get(sheet) else None
        for (rn, cn), v in sorted(todo.get(sheet, {}).items()):
            ref, (t, inner) = f"{L(cn)}{rn}", body(v)
            row = line(x, rn)
            if not row:
                x = re.sub(r"<sheetData\s*/>", "<sheetData></sheetData>", x)
                later = next((m.start() for m in re.finditer(r'<row\b[^>]*?\br="(\d+)"', x) if int(m[1]) > rn), x.index("</sheetData>"))
                x = x[:later] + f'<row r="{rn}"></row>' + x[later:]
                row = line(x, rn)
            r = re.sub(r"/>$", "></row>", row[0]) if row[0].endswith("/>") and "</row>" not in row[0] else row[0]
            c = cell(r, ref)
            if c and 't="shared"' in c[0] and " ref=" in c[0]:
                raise ValueError(f"{ref} holds the master of a shared formula; change it in GridCraft instead (gridcraft-cli run … cell.set)")
            sid = re.search(r'\bs="(\d+)"', c[0].split(">")[0]) if c else None
            if not c and v is not None and rn > 1:  # appended: same look as the cell above, unless that is a text header over a number
                up = cell((line(x, rn - 1) or [""])[0], f"{L(cn)}{rn - 1}")
                if up and (isinstance(v, str) or not re.search(r'\bt="(?:s|str|inlineStr)"', up[0].split(">")[0])):
                    sid = re.search(r'\bs="(\d+)"', up[0].split(">")[0])
            sid = int(sid[1]) if sid else 0
            if isinstance(v, datetime.date):
                styles, sid = _date_style(styles, sid)
            new = f'<c r="{ref}"' + (f' s="{sid}"' if sid else "") + t + (f">{inner}</c>" if inner else "/>")
            if c:
                r = r[:c.start()] + new + r[c.end():]
            else:
                at = next((m.start() for m in re.finditer(r'<c\b[^>]*?\br="([A-Z]+)\d+"', r) if column_index_from_string(m[1]) > cn), r.rindex("</row>"))
                r = r[:at] + new + r[at:]
            x = x[:row.start()] + r + x[row.end():]
        if x:
            parts[part] = x.encode("utf-8")
    if styles != before:
        parts["xl/styles.xml"] = styles.encode("utf-8")
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for it in items:
            if it.filename == "xl/calcChain.xml":  # Excel rebuilds it; a stale one triggers the repair prompt
                continue
            data = parts[it.filename]
            if it.filename in ("[Content_Types].xml", "xl/_rels/workbook.xml.rels"):
                data = re.sub(rb"<(?:\w+:)?(?:Override|Relationship) [^>]*calcChain[^>]*/>", b"", data)
            zo.writestr(it, data)
    return recalc(dst)


ERRORS = dict(Div0="#DIV/0!", NA="#N/A", Name="#NAME?", Ref="#REF!", Value="#VALUE!", Num="#NUM!", Null="#NULL!", GettingData="#GETTING_DATA")


def _calculate(path, folder):
    """{sheet: {"A1": (kind, value)}} as GridCraft computes the file; kind is Text, Number, Bool, Error or Empty."""
    out = subprocess.run(["gridcraft-cli", "convert", path, f"{folder}/v.json"], capture_output=True, text=True)
    if out.returncode:
        raise RuntimeError(out.stderr or out.stdout)
    with open(f"{folder}/v.json", encoding="utf-8") as f:
        sheets = json.load(f)["sheets"]
    letter, result = {}, {}
    for s in sheets:
        cells = result[s["name"]] = {}
        for band in s["cells"]["bands"].values():
            for r, row in band["rows"].items():
                for c, x in row.items():
                    v = x["value"]
                    kind, v = (v["t"], v.get("v")) if isinstance(v, dict) else ("Empty", None)
                    if kind == "Error":
                        v = ERRORS.get(v, f"#{str(v).upper()}!")
                    cells[(letter.get(c) or letter.setdefault(c, L(int(c) + 1))) + str(int(r) + 1)] = kind, v
    return result


def recalc(path):
    """Fill in the cached results of any .xlsx/.xlsm, in place, touching nothing else in the file.
    GridCraft calculates a copy; only the values come back, so pictures, shapes, pivots, sparklines and styles stay as
    they were. Without this, phones, mail previews and pandas show empty cells until Excel opens the file.
    Returns the list of cells holding an error."""
    if not shutil.which("gridcraft-cli"):
        print(f"{path}: not recalculated (gridcraft-cli not found); Excel calculates it on open")
        return []
    errors, kept, n, missed = [], [], 0, 0
    with tempfile.TemporaryDirectory() as d:
        vals, tmp = _calculate(path, d), f"{d}/o.xlsx"
        with zipfile.ZipFile(path) as zi, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
            names = _sheet_parts(zi)
            for it in zi.infolist():
                data = zi.read(it.filename)
                if re.fullmatch(r"xl/charts/chart\d+\.xml", it.filename):
                    data = _chart_cache(data.decode("utf-8"), vals).encode("utf-8")
                sheet = names.get(it.filename)
                if sheet in vals and re.search(rb"<(?:\w+:)?f[\s>/]", data):
                    x, cells, before = _plain(data), vals[sheet], n
                    spill = {f"{L(c)}{r}" for m in re.finditer(r'<f [^>]*t="array"[^>]*ref="([A-Z]+\d+:[A-Z]+\d+)"', x)
                             for c1, r1, c2, r2 in [range_boundaries(m[1])] for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)}

                    def fill(m):
                        nonlocal n
                        inner = m[2] or ""
                        ref = re.search(r'\br="([A-Z]+\d+)"', m[1])
                        if not ref or "<f" not in inner and ref[1] not in spill:
                            return m[0]
                        ref, f = ref[1], re.search(r"<f[^>]*/>|<f.*?</f>", inner, re.S)
                        n += bool(f)
                        kind, v = cells.get(ref, ("Empty", None))
                        if not f and kind == "Empty":  # GridCraft did not spread this array: leave what the file had
                            return m[0]
                        if kind == "Error":
                            old = re.search(r"<v>(.+?)</v>", inner, re.S)
                            if old and ' t="e"' not in m[1] and (v == "#NAME?" or f and "[" in f[0]):
                                kept.append(f"{sheet}!{ref}")  # a macro function or a linked file GridCraft cannot reach
                                return m[0]
                            if (sheet, v) != ("차트 데이터", "#N/A"):
                                errors.append(f"{sheet}!{ref}={v}")
                            # Excel stores 0 for a circular reference and knows only the classic errors as cached values
                            t, v = ("", 0) if v == "#CIRC!" else ("e", v if v in ERRORS.values() else "#VALUE!")
                        elif isinstance(v, bool):
                            t, v = "b", int(v)
                        elif kind == "Number":
                            t, v = "", int(v) if float(v).is_integer() and abs(v) < 1e15 else repr(v)
                        else:
                            t, v = "str", v or ""
                        attrs = re.sub(r'\s+t="\w+"', "", m[1])
                        return f"<c{attrs}" + (f' t="{t}"' if t else "") + f">{f[0] if f else ''}<v>{escape(str(v))}</v></c>"
                    x = re.sub(r"<c(\s[^>]*?)(?:/>|>(.*?)</c>)", fill, x, flags=re.S)
                    missed += len(re.findall(r"<f[\s>/]", x)) - (n - before)
                    data = x.encode("utf-8")
                zo.writestr(it, data)
        shutil.copyfile(tmp, path)
    print(f"{path}: {n} formulas calculated, {len(errors)} error cells" + (": " + ", ".join(errors[:40]) + (" …" if len(errors) > 40 else "") if errors else ""))
    if kept:
        print(f"  {len(kept)} cells kept their earlier value, because they use a macro function or another file (Excel recalculates them): {', '.join(kept[:20])}")
    if missed:
        print(f"  {missed} formulas could not be matched and have no fresh value")
    return errors


def _chart_cache(x, vals):
    """Put the current values into the chart's own copy of its data, which phone and mail previews draw from.
    A cache that already agrees is left as it is, so charts whose numbers did not move stay untouched."""
    def fill(m):
        try:
            points = [vals[sheet.strip("'").replace("''", "'")].get(ref.replace("$", ""), ("Empty", None)) for sheet, ref in (a.rsplit("!", 1) for a in _cells(unescape(m[3])))]
        except (KeyError, ValueError, TypeError):  # another workbook, a defined name, a whole column
            return m[0]
        p, num = m[1] or "", m[2] == "num"
        old = {int(i): unescape(v) for i, v in re.findall(r'<(?:\w+:)?pt idx="(\d+)"[^>]*>\s*<(?:\w+:)?v>([^<]*)<', m[4])}
        new = {}
        for i, (kind, v) in enumerate(points):
            if kind == "Number":  # as a label a number stands formatted ("26.9"): keep the text the file had
                new[i] = str(v) if num else old.get(i, str(int(v) if float(v).is_integer() else v))
            elif kind == "Text" and not num:
                new[i] = v
        same = old.keys() == new.keys() and all(old[i] == v or num and float(old[i]) == float(v) for i, v in new.items() if not num or re.fullmatch(r"[-+.\deE]+", old[i]))
        size = re.search(r'ptCount val="(\d+)"', m[4])
        if same and size and int(size[1]) == len(points):
            return m[0]
        pts = "".join(f'<{p}pt idx="{i}"><{p}v>{escape(v)}</{p}v></{p}pt>' for i, v in new.items())
        code = re.search(r"formatCode>([^<]*)<", m[4])
        head = f"<{p}formatCode>{code[1] if code else 'General'}</{p}formatCode>" if num else ""
        return f'<{p}{m[2]}Ref><{p}f>{m[3]}</{p}f><{p}{m[2]}Cache>{head}<{p}ptCount val="{len(points)}"/>{pts}</{p}{m[2]}Cache></{p}{m[2]}Ref>'
    return re.sub(r"<(\w+:)?(num|str)Ref><(?:\w+:)?f>([^<]*)</(?:\w+:)?f>(.*?)</(?:\w+:)?(?:num|str)Ref>", fill, x, flags=re.S)


class Sheet:
    def __init__(self, bk, name, cols, colw, landscape, nav):
        self.bk, self.t, self.cols, self.landscape, self.nav = bk, bk.t, cols, landscape, nav
        self.ws = ws = bk.wb.create_sheet(name)
        self.r, self.blocks, self.helper, self.long, self.fit_height = 2, [], False, None, 0
        ws.sheet_view.showGridLines = False
        ws.sheet_view.zoomScale = 100
        ws.sheet_format.defaultRowHeight, ws.sheet_format.customHeight = 18, True
        ws.column_dimensions["A"].width = 2
        widths = colw if isinstance(colw, (list, tuple)) else [colw] * cols
        for j, w in enumerate(widths, 2):
            ws.column_dimensions[L(j)].width = w

    # ── low level ────────────────────────────────────────────────────────────────────────────────────────
    def put(self, r, at, value=None, style="K 본문", span=1, rows=1, fmt=None, h=None, wrap=None, indent=None, v=None, shrink=None, **font):
        """One (merged) cell in grid coordinates. font: size= bold= color= fill= override the style."""
        ws, c0 = self.ws, at + 1
        sz, b, col, fill, sh, bd, ind = self.bk.spec[style]
        x = ws.cell(r, c0, _val(value))
        fill = font.pop("fill", fill)
        for rr in range(r, r + rows):
            for cc in range(c0, c0 + span):
                y = ws.cell(rr, cc)
                y.style = style
                if fill:
                    y.fill = PatternFill("solid", fgColor=fill)
        if font:
            x.font = Font(name=FONT, **{**dict(size=sz, bold=b, color=col), **font})
        if h or wrap or shrink or indent is not None or v:
            x.alignment = Alignment(shrink_to_fit=shrink and not wrap, horizontal=h or sh, vertical=v or "center", wrap_text=wrap, indent=ind if indent is None else indent)
        if fmt:
            x.number_format = fmt
        if span > 1 or rows > 1:
            ws.merge_cells(start_row=r, start_column=c0, end_row=r + rows - 1, end_column=c0 + span - 1)
        return x

    def height(self, r, h):
        self.ws.row_dimensions[r].height = h

    def border(self, r, at=1, span=None, **sides):
        """border(r, bottom=("medium","1B1F24")) on a run of cells, keeping their other sides."""
        for cc in range(at + 1, at + 1 + (span or self.cols)):
            x = self.ws.cell(r, cc)
            o = x.border
            x.border = Border(**{k: Side(style=sides[k][0], color=sides[k][1]) if k in sides else getattr(o, k) for k in ("left", "right", "top", "bottom")})

    def _w(self, at, span):
        return sum(self.ws.column_dimensions[L(c)].width for c in range(at + 1, at + 1 + span))

    def _emu(self, at):
        return int((self.ws.column_dimensions[L(at + 1)].width * 7 + 5) * 9525)

    def addr(self, r, at):
        return f"{quote_sheetname(self.ws.title)}!${L(at + 1)}${r}"

    @contextmanager
    def beside(self):
        """with s.beside() as b:  b.table(..., at=1, span=6); b.top(); b.chart(..., at=8, span=5)
        top() goes back to the starting row; afterwards the cursor is below the tallest block."""
        start, low = self.r, [self.r]

        def top():
            low.append(self.r)
            self.r = start
        self.top = top
        yield self
        low.append(self.r)
        self.r = max(low)

    def space(self, h=10):
        self.height(self.r, h)
        self.r += 1

    def page_break(self):
        self.ws.row_breaks.append(Break(id=self.r - 1))

    # ── components ───────────────────────────────────────────────────────────────────────────────────────
    def title(self, text, sub=None, meta=None, compact=False):
        """Title block in the theme's own manner. meta: right-aligned facts (기준일·부서·단위)."""
        t, r, n = self.t, self.r, self.cols
        lines = lambda span, size: math.ceil(kw(text) * size / 10 / (self._w(1, span) * 0.94))  # long titles wrap and the row grows
        if compact:
            self.put(r, 1, text, "K 제목", size=15)  # data sheets: text runs over the empty cells to the right
            self.height(r, 30)
            self.r += 1
            return
        side = max(3, n // 4) if meta else 0
        if t["title"] == "band":
            self.put(r, 1, text, "K 제목", span=n - side, color="FFFFFF", fill=t["dark"], indent=1, size=19, wrap=lines(n - side, 19) > 1)
            if side:
                self.put(r, n - side + 1, meta, "K 부제", span=side, color="FFFFFF", fill=t["dark"], h="right", indent=1)
            self.height(r, 12 + 32 * lines(n - side, 19))
            r += 1
            if sub:
                self.put(r, 1, sub, "K 부제", span=n, fill=t["tint"], color=t["ink"], indent=1)
                self.height(r, 24)
                r += 1
        elif t["title"] == "center":
            self.put(r, 1, text, "K 제목", span=n, h="center", size=20, wrap=lines(n, 20) > 1)
            self.height(r, 12 + 34 * lines(n, 20))
            self.border(r, top=("thick", t["dark"]), bottom=("thin", t["dark"]))
            r += 1
            if sub or meta:
                self.put(r, 1, sub, "K 부제", span=n - side or n)
                if side:
                    self.put(r, n - side + 1, meta, "K 부제", span=side, h="right")
                self.height(r, 24)
                r += 1
        else:
            self.put(r, 1, text, "K 제목", span=n, size=22, wrap=lines(n, 22) > 1)
            self.height(r, 2 + 36 * lines(n, 22))
            r += 1
            self.put(r, 1, sub, "K 부제", span=n - side or n)
            if side:
                self.put(r, n - side + 1, meta, "K 부제", span=side, h="right")
            self.height(r, 22)
            self.border(r, bottom=("medium", t["ink"]))
            r += 1
        self.r = r
        self.space(10)

    def text(self, value, style="K 본문", at=1, span=None, lines=None, over=False, **kw_):
        """Paragraph across the grid; row height follows the text length. over=True: one line running over empty cells."""
        span = span or self.cols - at + 1
        if over:
            self.put(self.r, at, value, style, **kw_)
            self.r += 1
            return
        size = kw_.get("size") or self.bk.spec[style][0]
        if not lines:
            lines = 1 if str(value).startswith("=") else math.ceil(kw(value) * size / 10.0 / (self._w(at, span) * 0.96))
        kw_.setdefault("wrap", True)
        self.put(self.r, at, value, style, span=span, **kw_)
        self.height(self.r, max(18, lines * size * 1.62 + 3))
        self.r += 1

    def message(self, lines, at=1, span=None):
        """The conclusion, first thing after the title. First line large, the rest are supporting facts.
        Lines may be formulas (="매출 "&TEXT(…)) so the sentence follows the numbers."""
        lines = [lines] if isinstance(lines, str) else lines
        for i, x in enumerate(lines):
            self.text(x, "K 핵심", at, span, size=14 if i == 0 else 10.5, bold=i == 0, fill=self.t["soft"],
                      color=self.t["ink"] if i == 0 else self.t["sub"], indent=1)
            self.height(self.r - 1, self.ws.row_dimensions[self.r - 1].height + (10 if i == 0 else 3))
        self.space(12)

    def section(self, text, note=None, at=1, span=None, rule=False):
        """Heading above a table or chart: write the finding, not the topic. note (단위·기간) sits right."""
        span = span or self.cols - at + 1
        side = min(span - 1, max(1, math.ceil(((24 if str(note).startswith("=") else kw(note)) + 2) / (self._w(at, span) / span)))) if note else 0
        long = not str(text).startswith("=") and kw(text) * 1.2 > self._w(at, span - side)
        self.put(self.r, at, text, "K 구역", span=span - side, wrap=long, shrink=True)
        if side:
            self.put(self.r, at + span - side, note, "K 주석", span=side, h="right", indent=0 if at + span > self.cols else 1)
        if rule:
            self.border(self.r, at, span, bottom=("thin", self.t["ink"]))
        self.height(self.r, max(44 if long else 26, self.ws.row_dimensions[self.r].height or 0))
        self.r += 1

    def kpis(self, items, at=1, span=None):
        """KPI strip. item: dict(label, value, fmt, deltas=[(caption, formula, fmt)] — coloured only when fmt has ▲▼, good="up"|"down", spark=range).
        Three to six items; the first one is the focal number. Same count of deltas on each keeps the rows level."""
        t, r = self.t, self.r
        w = (span or self.cols) // len(items)
        nd, sp = max(len(i.get("deltas", [])) for i in items), any(i.get("spark") for i in items)
        rows = 2 + nd + sp
        for k, it in enumerate(items):
            c = at + k * w
            self.put(r, c, it["label"], "K 지표명", span=w, shrink=True)
            self.put(r + 1, c, _safe(it["value"], "–"), "K 지표값", span=w, fmt=it.get("fmt"), shrink=True, color=t["accent"] if k == 0 else t["ink"])
            for d in range(nd):
                have = it.get("deltas", [])
                cap, fx, fm = (*(have[d] if d < len(have) else ()), None, None, None)[:3]
                x = self.put(r + 2 + d, c, _safe(fx, "자료 없음"), "K 지표명", fmt=fm or UP_PCT, bold=True, h="left")
                self.put(r + 2 + d, c + 1, cap, "K 지표명", span=w - 1, size=9, indent=0)
                if fx and "▲" in (fm or UP_PCT):
                    self.sign(x.coordinate, it.get("good", "up"))
            if sp:
                self.put(r + rows - 1, c, None, "K 빈칸", span=w)
                if it.get("spark"):
                    self.spark(r + rows - 1, c, it["spark"], "column")
            if k:
                for rr in range(r, r + rows):
                    self.border(rr, c, 1, left=("thin", t["line"]))
        self.border(r, at, w * len(items), top=("medium", t["ink"]))
        self.border(r + rows - 1, at, w * len(items), bottom=("thin", t["line"]))
        self.height(r, 24), self.height(r + 1, 36)
        for d in range(nd):
            self.height(r + 2 + d, 19)
        if sp:
            self.height(r + rows - 1, 30)
        self.r = r + rows
        self.space(14)

    def table(self, cols, rows, total=None, at=1, groups=None, highlight=None, row_h=21, indent_rows=(), sub_rows=()):
        """Designed table. cols: Col(...) list; rows: values or formulas, "{r}" becomes the row number.
        total: one more row in the 합계 style. groups: [("상위 머리글", number of cols), ...] over the header.
        highlight: 0-based rows to emphasise, or a formula with {r} for a live highlight. sub_rows: subtotal rows."""
        ws, t = self.ws, self.t
        cols = [c if isinstance(c, Col) else Col(c) for c in cols]
        rows = [[_val(v) for v in r] for r in rows] or [["자료 없음"]]
        info = []  # per column: alignment, default format (looked up once, so long tables stay fast)
        for j, k in enumerate(cols):
            v = [q[j] for q in rows if j < len(q) and q[j] is not None]
            date = bool(v) and hasattr(v[0], "year")
            al = k.align or ("center" if k.kind == "status" or date or _is_year(v) else "right" if k.fmt or k.kind == "delta" or v and isinstance(v[0], (int, float)) else "left")
            info.append((al, k.fmt or (DATE if date else "0" if _is_year(v) else None)))
        start, c = [], at
        for k in cols:
            start.append(c)
            c += k.span
        width = c - at
        if groups:
            i = 0
            for g, n in groups:
                sp = sum(k.span for k in cols[i:i + n])
                self.put(self.r, start[i], g or None, "K 표머리", span=sp)
                if g:
                    self.border(self.r, start[i], sp, bottom=("thin", t["line"]))
                i += n
            self.height(self.r, 21)
            self.r += 1
        h = self.r
        two = any("\n" in k.head for k in cols)
        for k, s0 in zip(cols, start):
            al = info[cols.index(k)][0]
            self.put(h, s0, k.head, "K 표머리", span=k.span, wrap=True, h=al, indent=1 if al == "left" else 0)
            if groups and t["head"] != "fill":
                self.border(h, s0, k.span, top=("thin", t["line"]))
        self.height(h, 36 if two else 25)
        first = h + 1
        body = list(rows) + ([total] if total else [])
        for i, row in enumerate(body):
            r, tot, lines = first + i, total is not None and i == len(rows), 1
            for j, (k, s0) in enumerate(zip(cols, start)):
                v = row[j] if j < len(row) else None
                if isinstance(v, str):
                    v = v.replace("{r}", str(r)).replace("{f}", str(first)).replace("{l}", str(first + len(rows) - 1))
                if k.kind == "delta":
                    v = _safe(v, "–")
                al = info[j][0]
                st = "K 합계" if tot else k.style or ("K 숫자" if al == "right" else "K 본문")
                o = {}
                if not tot and not k.style:
                    if i in sub_rows or (isinstance(highlight, (list, tuple)) and i in highlight):
                        o = dict(bold=True, fill=t["soft"])
                    if k.strong:
                        o["bold"] = True
                    if k.color:
                        o["color"] = k.color
                fmt = info[j][1] or ("#,##0" if al == "right" and not k.style and (type(v) is int or tot) else None)
                if isinstance(v, str) and not v.startswith("="):  # text we can measure: wrap and grow the row
                    lines = max(lines, math.ceil((kw(v) * 0.9 + 1) / self._w(s0, k.span)))
                self.put(r, s0, v, st, span=k.span, fmt=fmt, h=al, wrap=k.wrap or lines > 1 and isinstance(v, str) or None, shrink=True, indent=2 if j == 0 and i in indent_rows else 1 if al == "left" else 0, **o)
            self.height(r, max(row_h + 3 if tot else row_h, lines * 15 + 6 if lines > 1 else 0))
        last = first + len(rows) - 1
        end = last + (1 if total else 0)
        for k, s0 in zip(cols, start):
            a = f"{L(s0 + 1)}{first}"
            if k.kind == "status":
                self.lights(f"{a}:{L(s0 + 1)}{end}")
            if k.kind == "delta":
                self.sign(f"{a}:{L(s0 + 1)}{end}", k.good)
            if k.bar:
                self.bars(f"{a}:{L(s0 + 1)}{last}", mx=k.bar_max, only=k.bar == "only", color=k.color or (None if k.bar == "only" else t["tint"]))
        if isinstance(highlight, str):
            ws.conditional_formatting.add(f"{L(at + 1)}{first}:{L(at + width)}{last}", FormulaRule(
                formula=[highlight.replace("{r}", str(first))], font=Font(bold=True), fill=PatternFill(bgColor=t["tint"], fill_type="solid")))
        self.r = end + 1
        self.blocks.append((h - bool(groups) - 1, self.r))  # with the heading row above it
        self.long = f"{h - bool(groups)}:{h}" if len(body) > 24 else None  # _finish repeats this header when the table ends the sheet
        self.space(12)
        return Ref(ws, first, last, [L(s + 1) for s in start], last + 1 if total else None)

    # conditional formats
    def _cf(self, rng, formula, color, bg=None, bold=True):
        self.ws.conditional_formatting.add(rng, FormulaRule(formula=[formula], font=Font(color=color, bold=bold), fill=PatternFill(bgColor=bg, fill_type="solid") if bg else None))

    def sign(self, rng, good="up"):
        a = rng.split(":")[0]
        self._cf(rng, f"AND(ISNUMBER({a}),ROUND({a},4)>0)", GOOD if good == "up" else BAD)
        self._cf(rng, f"AND(ISNUMBER({a}),ROUND({a},4)<0)", BAD if good == "up" else GOOD)

    def lights(self, rng, good=("달성", "완료", "정상"), warn=("주의", "확인"), bad=("미달", "지연", "초과", "위험")):
        a = rng.split(":")[0]
        for words, fg, bg in ((bad, BAD, BAD_BG), (warn, WARN, WARN_BG), (good, GOOD, None)):
            self._cf(rng, f"OR({','.join(f'ISNUMBER(SEARCH(\"{w}\",{a}))' for w in words)})", fg, bg)

    def bars(self, rng, mx=None, only=False, color=None):
        color = color or self.t["mute"]
        self.ws.conditional_formatting.add(rng, DataBarRule("num", 0, "num" if mx else "max", mx, color="FF" + color, showValue=not only))
        self.bk._bars.append((self.ws.title, rng, color, mx))

    def heat(self, rng, color=None):
        """White → theme tint scale, for cross tables."""
        self.ws.conditional_formatting.add(rng, ColorScaleRule(start_type="min", start_color="FFFFFF", end_type="max", end_color=color or self.t["mute"]))

    def spark(self, r, at, src, kind="line", color=None):
        """Native sparkline (Excel 2010+); src like "'계산'!B5:M5"."""
        self.bk._sparks.append((self.ws.title, f"{L(at + 1)}{r}", src.replace("$", ""), kind, color or self.t["accent"]))

    # inputs
    def select(self, label, options, value, name=None, at=1, span=2, label_span=1, r=None):
        """Dropdown cell. options: list of texts, or a range/name holding them. Returns its address (or the name)."""
        r = r or self.r
        self.put(r, at, label, "K 지표명", span=label_span, h="right", indent=1)
        x = self.put(r, at + label_span, value, "K 입력", span=span, h="center", bold=True)
        if isinstance(options, (list, tuple)) and (len(",".join(options)) > 250 or any("," in o for o in options)):  # Excel's limit for typed lists
            c = self.bk.calc(f"목록 {label}")
            options = c.table([label], [[o] for o in options]).col(0)
        f = '"' + ",".join(options) + '"' if isinstance(options, (list, tuple)) else options
        dv = DataValidation(type="list", formula1=f, allow_blank=False, showErrorMessage=True, errorTitle="목록에서 선택", error="목록에 있는 값을 골라 주세요.")
        dv.promptTitle, dv.prompt, dv.showInputMessage = label[:32], "목록에서 고르면 전체가 다시 계산됩니다.", True
        self.ws.add_data_validation(dv)
        dv.add(x.coordinate)
        self.height(r, 24)
        ref = f"{quote_sheetname(self.ws.title)}!${L(at + label_span + 1)}${r}"
        return self.bk.name_ref(name, ref) if name else ref

    def legend(self, at=1, model=False):
        """Key for cell colours. model=True adds the modelling colours (blue input, black formula, green link)."""
        keys = [("입력", "K 입력", {}, "직접 고치는 칸")]
        if model:
            keys += [("1,234", "K 숫자", {}, "수식"), ("1,234", "K 숫자", {"color": "00703C"}, "다른 시트 연결")]
        for i, (a, st, o, b) in enumerate(keys):
            self.put(self.r, at + i * 3, a, st, h="center", **o)
            self.put(self.r, at + i * 3 + 1, b, "K 주석", span=2, indent=1)
        self.r += 1
        self.space(8)

    def notes(self, lines, at=1, span=None, title="주"):
        for i, x in enumerate(lines):
            self.text(f"{title}{i + 1}) {x}" if len(lines) > 1 else f"{title}) {x}", "K 주석", at, span)

    # ── charts ───────────────────────────────────────────────────────────────────────────────────────────
    def chart(self, cats, series, title=None, note=None, at=1, span=None, rows=13, kind="column", fmt="#,##0", axis_fmt=None, axis2_fmt=PCT0,
              cat_fmt=None, focus=None, labels="focus", ymin=None, ymax=None, y2min=None, y2max=None, step=None, gap=55, legend=None, value_axis=None):
        """Native, editable chart on the grid. title: the finding, written in the cells above the plot.
        kind: column | bar (horizontal, first item on top) | stacked | stacked100 | barstacked | line | area.
        cats: range address or list of texts/addresses; cat_fmt="yy.m" when they are dates.
        series: dicts {name: text or cell address, ref: range or list of values/addresses, role, type: "line" for a line over columns, axis: 2, fmt, labels}
          role: focus (accent) | mute (grey) | second | target (thin dark dashed line) | None (theme palette); color="RRGGBB" overrides
        focus: what the accent colour points at, live. Bars (one series): 0-based index (-1 = the last point that has a value) |
          "max" | "min" | a formula on {cat}, {v} or {i} (1-based), e.g. "{v}<0", "{cat}='계산'!B5". Several lines: the name of the
          series, or a cell address holding it; that line gets the accent and an end label, the others turn grey.
        labels: focus (series with role focus, or every bar when focus= is used) | all | none | last (last point that has a value).
        Empty cells are gaps: give "" or None, not 0, for months to come. A real 0 is labelled 0.
        The plotted values go to the sheet '차트 데이터' as links, so the chart stays traceable and follows the workbook."""
        t, bk, span = self.t, self.bk, span or self.cols - at + 1
        if title:
            self.section(title, note, at, span)
        cats, series = _cells(cats), [dict(q, ref=[_val(v) for v in _cells(q["ref"])]) for q in series]
        horizontal, stacked, n = kind.startswith("bar"), "stacked" in kind, len(cats)
        order = list(range(n))[::-1] if horizontal else list(range(n))
        is_line = lambda q: q.get("type", "line" if kind == "line" else "") == "line"
        lines, bars = [q for q in series if is_line(q) and q.get("role") != "target"], [q for q in series if not is_line(q)]
        spot = isinstance(focus, str) and len(lines) > 1 and not bars  # one of several lines
        split = focus is not None and len(bars) == 1  # points of one bar series
        if focus is not None and not spot and not split:
            if lines and not bars:
                labels = "last"
            else:
                print(f'note: chart "{title}": focus= works on one bar series or several lines, so it was left out here')
        for q in series:
            q["show"] = q.get("labels") or ("none" if q.get("role") == "target" else labels if labels in ("all", "none") or labels == "last" and is_line(q)
                                            else "all" if q.get("role") == "focus" or split and not is_line(q) else "none")
        # chart data block
        d = bk._chart_data()
        ws, c0, top = d.ws, 2, d.r
        ws.cell(top, c0, title if title and not str(title).startswith("=") else f"{self.ws.title} 차트").style = "K 구역"
        head, first = top + 1, top + 2
        last = first + n - 1
        ws.cell(head, c0, "항목").style = "K 표머리"
        link = lambda v: "=" + v if isinstance(v, str) and ADDRESS.fullmatch(v) else v
        for r, i in enumerate(order, first):
            v = str(cats[i]) if isinstance(cats[i], int) else link(_val(cats[i]))
            if cat_fmt and isinstance(v, str) and v.startswith("="):
                v = f'=TEXT({v[1:]},"{cat_fmt}")'
            ws.cell(r, c0, v).style = "K 본문"
        plot, col = [], c0 + 1

        def column(q, name, values, role, hidden=False, keep=False, **extra):
            """One column of the block; keep=True: only a source for other columns, not plotted."""
            nonlocal col
            f = q.get("fmt", axis2_fmt if q.get("axis") == 2 else fmt).split(";")[0]
            ws.cell(head, col, name).style = "K 표머리"
            for r, v in enumerate(values, first):
                x = ws.cell(r, col, v)
                x.style, x.number_format = "K 숫자", ";;;" if hidden else f"{f};-{f};" + ("" if role in ("mute", "focus") and split or not is_line(q) else f)
            ws.column_dimensions[L(col)].width = 14
            if not keep:
                plot.append({**q, "role": role, "head": f"{quote_sheetname(ws.title)}!${L(col)}${head}", "ref": f"{quote_sheetname(ws.title)}!${L(col)}${first}:${L(col)}${last}", **extra})
            col += 1
            return L(col - 1)
        formula = lambda v: v[1:] if isinstance(v, str) and v.startswith("=") else None
        src = lambda q: [link(q["ref"][i]) for i in order]
        raw = lambda q: [f'=IF({e}="","",{e})' if (e := formula(v)) else v for v in src(q)]
        gap_ = lambda q: [f'=IF({e}="",NA(),{e})' if (e := formula(v)) else v for v in src(q)]  # line: empty = gap
        # a real zero is plotted as 1E-9 so its label prints "0", while the 0 that only fills a stack prints nothing.
        # If every value is 0 it stays 0: otherwise the axis would zoom in on 1E-9 and draw full bars.
        zero = lambda c, r: f"IF({c}{r}=0,IF(SUMSQ({c}${first}:{c}${last})=0,0,1E-9),{c}{r})"
        rest = lambda c, r: f"{c}${head}:{c}{r - 1}" if horizontal else f"{c}{r + 1}:{c}${last + 1}"  # the points after row r
        tip = lambda c: [f"=IF(AND(ISNUMBER({c}{r}),COUNT({rest(c, r)})=0),{c}{r},NA())" for r in range(first, last + 1)]
        some = any(q["show"] != "none" for q in series) or spot

        def end_label(q, c, role):  # its own one-point series, first in the chart: viewers take the axis format from the first series
            plot_before = len(plot)
            column(q, "최근 값", tip(c), role, show="all", end=True)
            plot.insert(0 if not bars else plot_before, plot.pop())
        if spot:
            raws = [column(q, link(str(q["name"])), raw(q), None, hidden=True, keep=True) for q in lines]
            names, k = f"${raws[0]}${head}:${raws[-1]}${head}", L(col)
            want = focus if ADDRESS.fullmatch(focus) else focus[1:] if focus.startswith("=") else '"' + focus.replace('"', '""') + '"'
            ws.cell(head, col, "강조 번호").style = "K 표머리"
            ws.cell(first, col, f"=IFERROR(MATCH({want},{names},0),1)").style = "K 숫자"
            col += 1
            at_ = lambda r, i: f"INDEX(${raws[0]}{r}:${raws[-1]}{r},{i})"
            for j in range(1, len(lines)):  # the grey lines: every series but the chosen one, in order
                i = f"{j}+({j}>=${k}${first})"
                column(lines[0], f"=INDEX({names},{i})", [f'=IF({at_(r, i)}="",NA(),{at_(r, i)})' for r in range(first, last + 1)], "mute", hidden=True, show="none", color=_shade(t["mute"], (1, .74, .52)[(j - 1) % 3]))
            i = f"${k}${first}"
            c = column(lines[0], f"=INDEX({names},{i})", [f'=IF({at_(r, i)}="",NA(),{at_(r, i)})' for r in range(first, last + 1)], "focus", hidden=True, show="none", color=None)
            end_label(lines[0], c, "focus")
            lines = []
        for q in series:
            name = link(str(q["name"]))
            if split and q is bars[0]:
                a = column(q, name, raw(q), None, keep=True)
                rng = f"{a}${first}:{a}${last}"
                C = {"max": "{v}=MAX(%s)" % rng, "min": "{v}=MIN(%s)" % rng}.get(focus, focus)
                cond = lambda r, i: (f"COUNT({rest(a, r)})=0" if C == -1 else str(i == C % n).upper() if isinstance(C, int) else C.replace("{cat}", f"{L(c0)}{r}").replace("{v}", f"{a}{r}").replace("{i}", str(i + 1)))
                stacked, hide = True, some and q["show"] == "none"
                for nm, role, yes, no in (("그 외", "mute", "0", "{x}"), ("강조", "focus", "{x}", "0")):
                    column(q, nm, [f"=IF(ISNUMBER({a}{r}),IF({cond(r, i)},{yes},{no}),0)".replace("{x}", zero(a, r)) for r, i in enumerate(order, first)], role, hide)
                for r in range(first, last + 1):  # nothing but zeros: no bar carries a label, so the item name says it
                    x = ws.cell(r, c0)
                    e = formula(x.value) or '"' + str(x.value if x.value is not None else "").replace('"', '""') + '"'
                    x.value = f'={e}&IF(AND(ISNUMBER({a}{r}),SUMSQ({rng})=0),": 0","")'
            elif not is_line(q):
                vals = raw(q)
                if q["show"] == "all" and any(formula(v) or v == 0 for v in vals):
                    a = column(q, name, vals, None, keep=True)
                    vals = [f"=IF(ISNUMBER({a}{r}),{zero(a, r)},0)" for r in range(first, last + 1)]
                column(q, name, vals, q.get("role"), some and q["show"] == "none")
            elif q in lines or q.get("role") == "target":
                c = column(q, name, gap_(q), q.get("role"), some and q["show"] != "all", show="none" if q["show"] == "last" else q["show"])
                if q["show"] == "last":
                    end_label(q, c, q.get("role"))
        d.r = last + 2
        cat_ref = f"{quote_sheetname(ws.title)}!${L(c0)}${first}:${L(c0)}${last}"

        # drawing
        roles = {"focus": t["accent"], "mute": t["mute"], "second": t["second"], "target": t["ink"]}
        off = dict(showVal=False, showLegendKey=False, showCatName=False, showSerName=False, showPercent=False, showBubbleSize=False)
        made, colors = [0], {}

        def ser(q):
            k, line = made[0], is_line(q)
            made[0] += 1
            color = q.get("color") or roles.get(q["role"]) or colors.setdefault(str(q["name"]), t["series"][len(colors) % len(t["series"])])
            x = Series(idx=k, order=k)
            x.tx = SeriesLabel(strRef=StrRef(f=q["head"]))
            x.cat, x.val = AxDataSource(strRef=StrRef(f=cat_ref)), NumDataSource(numRef=NumRef(f=q["ref"]))
            if line:
                tgt = q["role"] == "target"
                x.spPr = GraphicalProperties(ln=LineProperties(solidFill=color, w=15875 if tgt else 28575, prstDash="sysDash" if tgt else None, cap="rnd"))
                x.marker = Marker("none") if tgt or n > 24 else Marker("circle", size=6, spPr=GraphicalProperties(solidFill=color, ln=LineProperties(solidFill="FFFFFF", w=9525)))
                x.smooth = False
            else:
                x.spPr = GraphicalProperties(solidFill=color, ln=LineProperties(solidFill="FFFFFF", w=6350) if stacked else LineProperties(noFill=True))
                if kind != "area":
                    x.invertIfNegative = False
            if q["show"] == "none":
                x.dLbls = DataLabelList(**off)
                return x
            f = q.get("fmt", axis2_fmt if q.get("axis") == 2 else fmt).split(";")[0]
            ink = color if line else ("FFFFFF" if _lum(color) < 0.55 else t["ink"]) if stacked else t["ink"]
            pos = "t" if line else None if kind == "area" else ("inEnd" if split else "ctr") if stacked else "outEnd"
            x.dLbls = DataLabelList(**dict(off, numFmt=f"{f};-{f};" + (f if line else ""), txPr=_rich(LABEL_SIZE, ink, True), dLblPos=pos, showVal=True))
            return x

        main = [q for q in plot if not is_line(q)]
        charts = []
        if main:
            c = AreaChart() if kind == "area" else BarChart()
            if kind != "area":
                c.type, c.gapWidth = "bar" if horizontal else "col", gap
                c.overlap = 100 if stacked else -5 if len(main) > 1 else None
            c.grouping = "percentStacked" if kind.endswith("100") else "stacked" if stacked else "standard" if kind == "area" else "clustered"
            c.series = [ser(q) for q in main]
            charts.append(c)
        for ax in (1, 2):
            group = [q for q in plot if is_line(q) and q.get("axis", 1) == ax]
            if group:
                c = LineChart()
                c.series = [ser(q) for q in group]
                if ax == 2:
                    c.y_axis.axId, c.y_axis.crosses = 200, "max"
                charts.append(c)
        c = charts[0]
        labelled = all(q["show"] == "all" or q["role"] == "target" for q in plot if q.get("axis", 1) == 1)
        for ch in charts:
            y2 = ch.y_axis.axId == 200
            ch.x_axis.delete, ch.y_axis.delete = False, not (value_axis if value_axis is not None else y2 or not labelled)
            ch.y_axis.number_format = axis2_fmt if y2 else axis_fmt or fmt
            ch.y_axis.majorGridlines = None if y2 or ch.y_axis.delete else ChartLines(spPr=GraphicalProperties(ln=LineProperties(solidFill=t["line"], w=6350)))
            ch.x_axis.txPr, ch.y_axis.txPr = _rich(AXIS_SIZE, t["ink"]), _rich(AXIS_SIZE, t["sub"])
            ch.x_axis.graphicalProperties = GraphicalProperties(ln=LineProperties(solidFill=t["sub"], w=9525))
            ch.y_axis.graphicalProperties = GraphicalProperties(ln=LineProperties(noFill=True))
            ch.x_axis.number_format, ch.x_axis.tickLblPos = "General", "low"
            ch.y_axis.scaling.min, ch.y_axis.scaling.max = (y2min, y2max) if y2 else (ymin, ymax)
            if step and not y2:
                ch.y_axis.majorUnit = step
            ch.x_axis.axPos, ch.y_axis.axPos = ("l", "b") if horizontal else ("b", "r" if y2 else "l")
        for extra in charts[1:]:
            c += extra
        c.title = None
        if legend if legend is not None else len(series) > 1:
            c.legend.position, c.legend.txPr, c.legend.overlay = "t", _rich(AXIS_SIZE, t["ink"]), False
            drawn = [q for q in plot if not is_line(q)] + [q for ax in (1, 2) for q in plot if is_line(q) and q.get("axis", 1) == ax]
            c.legend.legendEntry = [LegendEntry(idx=i, delete=True) for i, q in enumerate(drawn) if q.get("end")]
        else:
            c.legend = None
        _chartspace(c)
        self.long = None
        self.blocks.append((self.r - bool(title), self.r + rows))
        inner = at + span <= self.cols  # leave a gutter unless the chart ends at the page edge
        c.anchor = TwoCellAnchor(editAs="oneCell", _from=AnchorMarker(col=at, row=self.r - 1, colOff=0, rowOff=0), to=AnchorMarker(
            col=at + span - inner, row=self.r - 1 + rows, rowOff=0, colOff=(self._emu(at + span - 1) - 130000) * inner))
        self.ws.add_chart(c)
        self.r += rows
        self.space(12)
        return c

    # ── finishing ────────────────────────────────────────────────────────────────────────────────────────
    def _finish(self):
        """Navigation row, print setup, first view. Called by Book.save()."""
        ws, bk, t = self.ws, self.bk, self.t
        first = bk.sheets[0].ws.title
        self.height(1, 20 if self.nav else 8)
        vis = [s.ws.title for s in bk.sheets if s.ws.sheet_state == "visible"]
        if self.nav and len(vis) > 1:
            targets = [(f"← {first}", first)] if self.nav == "back" else [(n, n) for n in vis]
            c = 1
            for label, target in targets:
                sp = 1
                while self.nav != "back" and self._w(c, sp) < kw(label) + 3 and c + sp <= self.cols:
                    sp += 1
                if c + sp - 1 > self.cols:
                    break
                here = target == ws.title
                x = self.put(1, c, label, "K 링크", span=sp, bold=here, color=t["ink"] if here else t["accent"])
                if not here:
                    x.hyperlink = Hyperlink(ref=x.coordinate, location=f"{quote_sheetname(target)}!A1", display=label)
                    x.font = Font(name=FONT, size=9, color=t["accent"], underline="single")
                c += sp
        if not ws.freeze_panes and self.nav:
            ws.freeze_panes = "A2"
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.page_setup.orientation = "landscape" if self.landscape else "portrait"
        ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
        ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, self.fit_height
        ws.print_options.horizontalCentered = True
        if not self.fit_height:
            wide, tall = (762, 510) if self.landscape else (515, 757)  # A4 minus the margins below, in points
            scale = min(1, 0.97 * wide / (self._w(1, self.cols) * 5.25 + self.cols * 3.75))
            size = lambda a, b: sum(ws.row_dimensions[r].height or 18 for r in range(a, b))
            top, manual = 2, sorted(b.id + 1 for b in ws.row_breaks.brk)
            for a, b in sorted(self.blocks):  # what would straddle two pages starts on the next
                top = max([top] + [m for m in manual if m <= a + 2])  # a block starts at its spacing row
                while size(top, a) > tall / scale:
                    top += 1
                if a > top + 3 and size(top, b) > tall / scale and (size(a, b) <= tall / scale or size(top, a) + 110 > tall / scale):  # or only its header would fit
                    ws.row_breaks.append(Break(id=a - 1))
                    top = a
            if ws.row_breaks.brk:  # Excel ignores manual breaks under "fit to page", so give the scale itself
                ws.sheet_properties.pageSetUpPr.fitToPage = False
                ws.page_setup.scale = int(scale * 100)
        m = ws.page_margins
        m.left = m.right = 0.45
        m.top, m.bottom, m.header, m.footer = 0.5, 0.6, 0.25, 0.3
        if not ws.print_area:
            ws.print_area = f"B2:{L(self.cols + 1)}{max(self.r - 1, 3)}"
        if self.long and not ws.print_title_rows and not self.fit_height:
            ws.print_title_rows = self.long
        f = '&"' + FONT + ',Regular"&8 '
        ws.oddFooter.left.text, ws.oddFooter.center.text, ws.oddFooter.right.text = f + (bk.org or bk.name).replace("&", "&&"), f + "&P / &N", f + "&A"


# ── chart helpers ────────────────────────────────────────────────────────────────────────────────────────
def _safe(v, other):
    """A comparison with no base (no last year, no target) prints `other` instead of #DIV/0!."""
    return f'=IFERROR({v[1:]},"{other}")' if isinstance(v, str) and v.startswith("=") and not v.startswith("=IFERROR") else v


def _rich(size, color, bold=False):
    p = Paragraph(pPr=ParagraphProperties(defRPr=CharacterProperties(sz=size, b=bold, solidFill=color, latin=DFont(typeface=FONT), ea=DFont(typeface=FONT))), endParaRPr=CharacterProperties(lang="ko-KR"))
    p.r = []
    return RichText(p=[p])


def _shade(color, k):
    return "".join(f"{int(int(color[i:i + 2], 16) * k):02X}" for i in (0, 2, 4))


def _lum(h):
    return sum(int(h[i:i + 2], 16) * w for i, w in ((0, .299), (2, .587), (4, .114))) / 255


def _cells(ref):
    """'시트'!$B$5:$B$9 → list of single-cell addresses; lists pass through."""
    if not isinstance(ref, str):
        return list(ref)
    sheet, rng = ref.rsplit("!", 1)
    c1, r1, c2, r2 = range_boundaries(rng.replace("$", ""))
    return [f"{sheet}!${L(c)}${r}" for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)]


def _chartspace(chart):
    """Square corners, no frame, no automatic title, one font: settings openpyxl has no public switch for."""
    from openpyxl.xml.functions import Element
    write = chart._write
    chart.roundedCorners = False
    chart.graphical_properties = GraphicalProperties(noFill=True, ln=LineProperties(noFill=True))

    def patched():
        tree = write()
        ns = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
        c = tree.find("chart") if tree.find("chart") is not None else tree.find(ns + "chart")
        c.insert(0, Element("autoTitleDeleted", val="1"))
        for nf in tree.iter():
            if nf.tag.split("}")[-1] == "numFmt":
                nf.set("sourceLinked", "0")
        return tree
    chart._write = patched


def _selftest():
    with tempfile.TemporaryDirectory() as d:
        bk = Book("board", "t")
        s, v = bk.sheet("보고"), [1, 1234500, 28091800, 100010000]
        t = s.table(["금액", "한글"], [[n, f"={hangul_amount('B{r}')}"] for n in v])
        bk.data("자료", "표", ["이름", "값"], [["가", 1], ["나", 2]])
        r = bk.ranking("표_이름", "SUMIFS(표_값,표_이름,{k})", top=3)
        s.table(["1위", "합"], [["=" + r.names[0], "=" + r.values[0]]])
        bk.save(f"{d}/a.xlsx")
        q = lambda f, a: load_workbook(f, data_only=True)["보고"][a].value
        assert [q(f"{d}/a.xlsx", f"C{t.first + i}") for i in range(4)] == ["일", "일백이십삼만사천오백", "이천팔백구만일천팔백", "일억일만"]
        first = next(x.row for x in bk.wb["자료"]["B"] if x.value == "나") + 1
        edit(f"{d}/a.xlsx", f"{d}/b.xlsx", {f"자료!B{first}": "다", f"자료!C{first}": 9, "보고!B3": 20})  # appended row, changed cell
        assert (q(f"{d}/b.xlsx", f"B{t.last + 3}"), q(f"{d}/b.xlsx", f"C{t.last + 3}"), q(f"{d}/b.xlsx", "C3")) == ("다", 9, "이십"), "append/edit"
        print("ok")


if __name__ == "__main__":  # python3 xlkit.py recalc book.xlsx | selftest
    if sys.argv[1:2] == ["recalc"]:
        for name in sys.argv[2:]:
            recalc(name)
    elif sys.argv[1:] == ["selftest"]:
        _selftest()
