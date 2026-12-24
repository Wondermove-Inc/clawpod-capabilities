"""표준 라이브러리만으로 XLSX를 읽고 쓴다 (classify.py 전용): 서식, 필터, 드롭다운, 조건부 서식, 네이티브 차트."""
import datetime as dt
import math
import os
import re
import zipfile
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape, quoteattr

FONT = "맑은 고딕"
M = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
BAD_XML = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'


def clean(text):
    return BAD_XML.sub("", str(text))


def letter(col):
    """1 → A"""
    out = ""
    while col:
        col, rest = divmod(col - 1, 26)
        out = chr(65 + rest) + out
    return out


def quote(sheet):
    return "'" + sheet.replace("'", "''") + "'"


def width_of(text):
    """엑셀 열 너비 단위: 한글 2칸, 나머지 1.1칸."""
    return sum(2 if ord(ch) > 0x1100 else 1.1 for ch in str(text))


def lines_of(text, width):
    return sum(max(1, -(-int(width_of(line)) // max(1, int(width - 1)))) for line in str(text).split("\n"))


# ── 읽기 ─────────────────────────────────────────────────────────────────────────────────────────────

BUILTIN = {1: "0", 2: "0.00", 3: "#,##0", 4: "#,##0.00", 9: "0%", 10: "0.00%", 37: "#,##0", 38: "#,##0", 39: "#,##0.00", 40: "#,##0.00", 41: "#,##0", 42: "#,##0", 43: "#,##0.00", 44: "#,##0.00", 49: "@"}
DATES, TIMES = {*range(14, 23), *range(27, 37), *range(50, 59)}, {18, 19, 20, 21, 45, 46, 47}


def _text(node):
    """<si>/<is>의 글자. 일본어 읽기(rPh)는 뺀다."""
    return "".join(t.text or "" for child in node if child.tag != M + "rPh" for t in child.iter(M + "t"))


def _date_kind(code):
    code = re.sub(r'"[^"]*"|\\.|\[(?!h|m|s)[^\]]*\]', "", code, flags=re.I)
    return "general" not in code.lower() and ("date" if re.search(r"[yd]", code, re.I) else "time" if re.search(r"[hs]", code, re.I) else "date" if "m" in code.lower() else None)


def sheet_names(path):
    with zipfile.ZipFile(path) as z:
        return [s.get("name") for s in ET.fromstring(z.read("xl/workbook.xml")).iter(M + "sheet")]


def read(path, sheet=None):
    """(행 목록, 열별 표시 형식, 계산 결과가 없는 수식 수, 숨긴 행 수). 행은 (엑셀 행 번호, {열 번호: 값}). 수식은 저장된 계산 결과로 읽는다."""
    with zipfile.ZipFile(path) as z:
        book = ET.fromstring(z.read("xl/workbook.xml"))
        base = dt.datetime(1899, 12, 30)
        for pr in book.iter(M + "workbookPr"):
            if pr.get("date1904") in ("1", "true"):
                base = dt.datetime(1904, 1, 1)
        rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
        sheets = [(s.get("name"), rels[s.get(R + "id")], s.get("state")) for s in book.iter(M + "sheet")]
        visible = [s for s in sheets if s[2] not in ("hidden", "veryHidden")] or sheets
        pick = next((s for s in sheets if s[0] == sheet), None) if sheet else visible[0]
        if pick is None:
            raise ValueError(f"‘{sheet}’ 시트가 없습니다. 있는 시트: {', '.join(s[0] for s in sheets)}")
        target = pick[1].lstrip("/") if pick[1].startswith("/") else "xl/" + pick[1]
        names = set(z.namelist())
        shared = [_text(si) for si in ET.fromstring(z.read("xl/sharedStrings.xml"))] if "xl/sharedStrings.xml" in names else []
        codes = []
        if "xl/styles.xml" in names:
            styles = ET.fromstring(z.read("xl/styles.xml"))
            custom = {int(n.get("numFmtId")): n.get("formatCode") or "" for n in styles.iter(M + "numFmt")}
            for xf in styles.find(M + "cellXfs") if styles.find(M + "cellXfs") is not None else ():
                n = int(xf.get("numFmtId") or 0)
                codes.append(_date_kind(custom[n]) or custom[n] if n in custom else "time" if n in TIMES else "date" if n in DATES else BUILTIN.get(n))
        rows, formats, merges, last, blank, hidden = {}, {}, [], 0, 0, 0
        with z.open(target) as f:
            for _, node in ET.iterparse(f):
                if node.tag == M + "mergeCell":
                    merges.append(node.get("ref"))
                if node.tag != M + "row":
                    continue
                last = int(node.get("r") or last + 1)
                cells, col = {}, 0
                for c in node.iter(M + "c"):
                    ref = re.match(r"[A-Z]+", c.get("r") or "")
                    col = _column(ref[0]) if ref else col + 1
                    kind, raw = c.get("t"), c.findtext(M + "v")
                    if kind == "inlineStr":
                        value = _text(c.find(M + "is")) if c.find(M + "is") is not None else None
                    elif not raw:
                        blank += c.find(M + "f") is not None
                        continue
                    elif kind == "s":
                        value = shared[int(raw)]
                    elif kind == "b":
                        value = raw == "1"
                    elif kind in ("str", "e"):
                        value = raw
                    elif kind == "d":
                        value = dt.datetime.fromisoformat(raw)
                    else:
                        value = float(raw)
                        value = int(value) if value.is_integer() and abs(value) < 1e15 else value
                        style = int(c.get("s") or 0)
                        code = codes[style] if style < len(codes) else None
                        if code == "time":  # 시각은 시각으로, 24시간이 넘는 시간은 글자로
                            minutes = round(value * 1440)
                            value = dt.time(*divmod(minutes, 60)) if 0 <= minutes < 1440 else f"{minutes // 60}:{minutes % 60:02}"
                        elif code == "date":
                            try:
                                value = base + dt.timedelta(seconds=round(value * 86400))
                            except OverflowError:
                                pass
                        elif code and col not in formats:
                            formats[col] = code
                    if value not in (None, ""):
                        cells[col] = value
                rows[last] = cells
                hidden += bool(cells) and node.get("hidden") in ("1", "true")
                node.clear()
        for ref in merges:  # 세로로 병합한 칸은 아래 행에도 같은 값으로 본다
            a = re.match(r"([A-Z]+)(\d+)(?::([A-Z]+)(\d+))?$", ref or "")
            if a and a[4]:
                top, col = int(a[2]), _column(a[1])
                if col in rows.get(top, {}):
                    for r in range(top + 1, int(a[4]) + 1):
                        if rows.get(r):
                            rows[r].setdefault(col, rows[top][col])
    return sorted(rows.items()), formats, blank, hidden


def _column(letters):
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n


# ── 쓰기 ─────────────────────────────────────────────────────────────────────────────────────────────

class F:
    """수식과 저장해 둘 계산 결과."""
    def __init__(self, formula, value):
        self.formula, self.value = formula, value


class Sheet:
    def __init__(self, book, name):
        self.book, self.name = book, name
        self.cells, self.widths, self.heights = {}, {}, {}
        self.merges, self.rules, self.lists, self.charts, self.hidden = [], [], [], [], set()
        self.freeze = self.filter = None
        self.landscape, self.repeat, self.one_page = True, None, False

    def put(self, row, col, value, **style):
        self.cells.setdefault(row, {})[col] = (value, self.book.style(**style))

    def merge(self, r1, c1, r2, c2, value=None, **style):
        for r in range(r1, r2 + 1):
            for c in range(c1, c2 + 1):
                self.put(r, c, value if (r, c) == (r1, c1) else None, **style)
        if (r1, c1) != (r2, c2):
            self.merges.append(f"{letter(c1)}{r1}:{letter(c2)}{r2}")

    def rule(self, ref, text, color, bg):
        """칸 값이 text와 같으면 색을 입힌다."""
        self.rules.append((ref, text, self.book.dxf(color, bg)))

    def xml(self, index):
        o = [HEAD, f'<worksheet xmlns="{M[1:-1]}" xmlns:r="{R[1:-1]}"><sheetPr><pageSetUpPr fitToPage="1"/></sheetPr>']
        o.append(f'<sheetViews><sheetView workbookViewId="0" showGridLines="0"{" tabSelected=\"1\"" if index == 0 else ""}>')
        if self.freeze:
            r, c = self.freeze  # 고정할 마지막 행, 열
            pane = "bottomRight" if r and c else "bottomLeft" if r else "topRight"
            o.append(f'<pane{f" xSplit=\"{c}\"" if c else ""}{f" ySplit=\"{r}\"" if r else ""} topLeftCell="{letter(c + 1)}{r + 1}" activePane="{pane}" state="frozen"/><selection pane="{pane}"/>')
        o.append('</sheetView></sheetViews><sheetFormatPr defaultRowHeight="17"/>')
        if self.widths:
            o.append("<cols>" + "".join(f'<col min="{c}" max="{c}" width="{w}" customWidth="1"{" hidden=\"1\"" if c in self.hidden else ""}/>' for c, w in sorted(self.widths.items())) + "</cols>")
        o.append("<sheetData>")
        for r in sorted(set(self.cells) | set(self.heights)):
            o.append(f'<row r="{r}"' + (f' ht="{min(409, self.heights[r])}" customHeight="1"' if r in self.heights else "") + ">")
            for c, (v, s) in sorted(self.cells.get(r, {}).items()):
                o.append(_cell(f"{letter(c)}{r}", v, s))
            o.append("</row>")
        o.append("</sheetData>")
        if self.filter:
            o.append(f'<autoFilter ref="{self.filter}"/>')
        if self.merges:
            o.append(f'<mergeCells count="{len(self.merges)}">' + "".join(f'<mergeCell ref="{m}"/>' for m in self.merges) + "</mergeCells>")
        for i, (ref, text, look) in enumerate(self.rules, 1):
            o.append(f'<conditionalFormatting sqref="{ref}"><cfRule type="cellIs" dxfId="{look}" priority="{i}" operator="equal"><formula>{escape(_str(text))}</formula></cfRule></conditionalFormatting>')
        if self.lists:
            o.append(f'<dataValidations count="{len(self.lists)}">' + "".join(
                f'<dataValidation type="list" errorStyle="warning" allowBlank="1" showInputMessage="1" showErrorMessage="1" sqref="{ref}"><formula1>{escape(src)}</formula1></dataValidation>'
                for ref, src in self.lists) + "</dataValidations>")
        o.append('<pageMargins left="0.4" right="0.4" top="0.5" bottom="0.6" header="0.3" footer="0.3"/>')
        o.append(f'<pageSetup paperSize="9" orientation="{"landscape" if self.landscape else "portrait"}" fitToWidth="1" fitToHeight="{int(self.one_page)}"/>')
        o.append('<headerFooter><oddFooter>&amp;C&amp;P / &amp;N</oddFooter></headerFooter>')
        if self.charts:
            o.append('<drawing r:id="rId1"/>')
        return "".join(o) + "</worksheet>"


def _str(text):
    return '"' + str(text).replace('"', '""') + '"'


def _cell(ref, v, s):
    if isinstance(v, F):
        kind = ' t="str"' if isinstance(v.value, str) else ""
        return f'<c r="{ref}" s="{s}"{kind}><f>{escape(clean(v.formula))}</f><v>{escape(clean(v.value))}</v></c>'
    if v is None or v == "":
        return f'<c r="{ref}" s="{s}"/>'
    if isinstance(v, bool):
        return f'<c r="{ref}" s="{s}" t="b"><v>{int(v)}</v></c>'
    if isinstance(v, (int, float)):
        return f'<c r="{ref}" s="{s}"><v>{v!r}</v></c>' if math.isfinite(v) else f'<c r="{ref}" s="{s}"/>'
    if isinstance(v, dt.time):
        return f'<c r="{ref}" s="{s}"><v>{(v.hour * 60 + v.minute) / 1440!r}</v></c>'
    if isinstance(v, (dt.datetime, dt.date)):
        v = v if isinstance(v, dt.datetime) else dt.datetime.combine(v, dt.time())
        return f'<c r="{ref}" s="{s}"><v>{(v - dt.datetime(1899, 12, 30)).total_seconds() / 86400!r}</v></c>'
    text = clean(v)
    if len(text) > 32000:  # 엑셀 한 칸의 한도는 32,767자
        text = text[:32000] + " …(잘림)"
    return f'<c r="{ref}" s="{s}" t="inlineStr"><is><t xml:space="preserve">{escape(text)}</t></is></c>'


class Book:
    def __init__(self):
        self.sheets, self.fonts, self.fills, self.borders, self.formats, self.xfs, self.dxfs = [], [], ['<fill><patternFill patternType="none"/></fill>', '<fill><patternFill patternType="gray125"/></fill>'], ["<border/>"], [], [], []
        self.style()

    def sheet(self, name):
        name, base, n = re.sub(r"[\\/*?:\[\]]", " ", clean(name)).strip("' ")[:28] or "시트", None, 1
        base = name
        while any(s.name.lower() == name.lower() for s in self.sheets):
            n += 1
            name = f"{base[:25]} {n}"
        self.sheets.append(Sheet(self, name))
        return self.sheets[-1]

    @staticmethod
    def _index(items, item):
        if item not in items:
            items.append(item)
        return items.index(item)

    def style(self, size=10, bold=False, color="1B1F24", bg=None, fmt=None, h=None, v="center", wrap=False, line=None, top=None):
        font = self._index(self.fonts, f'<font>{"<b/>" if bold else ""}<sz val="{size}"/><color rgb="FF{color}"/><name val="{FONT}"/><family val="3"/><charset val="129"/></font>')
        fill = self._index(self.fills, f'<fill><patternFill patternType="solid"><fgColor rgb="FF{bg}"/><bgColor indexed="64"/></patternFill></fill>') if bg else 0
        side = lambda tag, c: f'<{tag} style="thin"><color rgb="FF{c}"/></{tag}>' if c else f"<{tag}/>"
        border = self._index(self.borders, f"<border><left/><right/>{side('top', top)}{side('bottom', line)}<diagonal/></border>") if line or top else 0
        number = 164 + self._index(self.formats, fmt) if fmt else 0
        align = f'<alignment{f" horizontal=\"{h}\"" if h else ""} vertical="{v}"{" wrapText=\"1\"" if wrap else ""}{" indent=\"1\"" if h == "left" else ""}/>'
        return self._index(self.xfs, f'<xf numFmtId="{number}" fontId="{font}" fillId="{fill}" borderId="{border}" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">{align}</xf>')

    def dxf(self, color, bg):
        return self._index(self.dxfs, f'<dxf><font><color rgb="FF{color}"/></font><fill><patternFill><bgColor rgb="FF{bg}"/></patternFill></fill></dxf>')

    def save(self, path):
        bodies = [s.xml(i) for i, s in enumerate(self.sheets)]
        wrap = lambda tag, items: f'<{tag} count="{len(items)}">' + "".join(items) + f"</{tag}>"
        styles = (HEAD + f'<styleSheet xmlns="{M[1:-1]}">'
                  + (wrap("numFmts", [f"<numFmt numFmtId=\"{164 + i}\" formatCode={quoteattr(f)}/>" for i, f in enumerate(self.formats)]) if self.formats else "")
                  + wrap("fonts", self.fonts) + wrap("fills", self.fills) + wrap("borders", [b.replace("<border/>", "<border><left/><right/><top/><bottom/><diagonal/></border>") for b in self.borders])
                  + '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>' + wrap("cellXfs", self.xfs)
                  + '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>' + (wrap("dxfs", self.dxfs) if self.dxfs else "") + "</styleSheet>")
        names = [f'<definedName name="_xlnm._FilterDatabase" localSheetId="{i}" hidden="1">{escape(quote(s.name))}!{_absolute(s.filter)}</definedName>' for i, s in enumerate(self.sheets) if s.filter]
        names += [f'<definedName name="_xlnm.Print_Titles" localSheetId="{i}">{escape(quote(s.name))}!$1:${s.repeat}</definedName>' for i, s in enumerate(self.sheets) if s.repeat]
        ct = "application/vnd.openxmlformats-officedocument."
        types = [("/xl/workbook.xml", ct + "spreadsheetml.sheet.main+xml"), ("/xl/styles.xml", ct + "spreadsheetml.styles+xml")]
        rel, kind = HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">', R[1:-1] + "/"
        tmp, charts, drawings = f"{path}.tmp", 0, 0
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            for i, (s, body) in enumerate(zip(self.sheets, bodies), 1):
                z.writestr(f"xl/worksheets/sheet{i}.xml", body)
                types.append((f"/xl/worksheets/sheet{i}.xml", ct + "spreadsheetml.worksheet+xml"))
                if not s.charts:
                    continue
                drawings += 1
                z.writestr(f"xl/worksheets/_rels/sheet{i}.xml.rels", rel + f'<Relationship Id="rId1" Type="{kind}drawing" Target="../drawings/drawing{drawings}.xml"/></Relationships>')
                types.append((f"/xl/drawings/drawing{drawings}.xml", ct + "drawing+xml"))
                anchors, links = [], []
                for n, (box, xml, title, alt) in enumerate(s.charts, 1):
                    charts += 1
                    z.writestr(f"xl/charts/chart{charts}.xml", xml)
                    types.append((f"/xl/charts/chart{charts}.xml", ct + "drawingml.chart+xml"))
                    links.append(f'<Relationship Id="rId{n}" Type="{kind}chart" Target="../charts/chart{charts}.xml"/>')
                    (r1, c1, r2, c2) = box
                    anchors.append(
                        f"<xdr:twoCellAnchor><xdr:from><xdr:col>{c1 - 1}</xdr:col><xdr:colOff>{120000 if c1 > 2 else 0}</xdr:colOff><xdr:row>{r1 - 1}</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:from>"
                        f"<xdr:to><xdr:col>{c2}</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>{r2}</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:to>"
                        f'<xdr:graphicFrame macro=""><xdr:nvGraphicFramePr><xdr:cNvPr id="{n + 1}" name={quoteattr("차트 " + clean(title))} descr={quoteattr(clean(alt))}/><xdr:cNvGraphicFramePr/></xdr:nvGraphicFramePr>'
                        '<xdr:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></xdr:xfrm><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart">'
                        f'<c:chart xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" r:id="rId{n}"/></a:graphicData></a:graphic></xdr:graphicFrame><xdr:clientData/></xdr:twoCellAnchor>')
                z.writestr(f"xl/drawings/drawing{drawings}.xml", HEAD + f'<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="{R[1:-1]}">' + "".join(anchors) + "</xdr:wsDr>")
                z.writestr(f"xl/drawings/_rels/drawing{drawings}.xml.rels", rel + "".join(links) + "</Relationships>")
            z.writestr("xl/styles.xml", styles)
            z.writestr("xl/workbook.xml", HEAD + f'<workbook xmlns="{M[1:-1]}" xmlns:r="{R[1:-1]}"><bookViews><workbookView activeTab="0"/></bookViews><sheets>'
                       + "".join(f'<sheet name={quoteattr(s.name)} sheetId="{i}" r:id="rId{i}"/>' for i, s in enumerate(self.sheets, 1)) + "</sheets>"
                       + (f"<definedNames>{''.join(names)}</definedNames>" if names else "") + '<calcPr calcId="191029"/></workbook>')
            z.writestr("xl/_rels/workbook.xml.rels", rel + "".join(f'<Relationship Id="rId{i}" Type="{kind}worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(self.sheets) + 1))
                       + f'<Relationship Id="rId{len(self.sheets) + 1}" Type="{kind}styles" Target="styles.xml"/></Relationships>')
            z.writestr("_rels/.rels", rel + f'<Relationship Id="rId1" Type="{kind}officeDocument" Target="xl/workbook.xml"/></Relationships>')
            z.writestr("[Content_Types].xml", HEAD + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                       + "".join(f'<Override PartName="{p}" ContentType="{t}"/>' for p, t in types) + "</Types>")
        os.replace(tmp, path)


def _absolute(ref):
    return re.sub(r"([A-Z]+)(\d+)", r"$\1$\2", ref)


def chart(title, cats, series, kind="bar", stacked=False, percent=False, points=None, y_title=None, x_title=None):
    """네이티브 차트 XML. cats=(범위, 값들), series=[(이름, 범위, 값들, 색)], points={번호: 색}. kind: bar(가로 막대) | line."""
    rich = lambda size, color="444B55", bold=0: (f'<a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="{size}" b="{bold}"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
                                                 f'<a:latin typeface="{FONT}"/><a:ea typeface="{FONT}"/></a:defRPr></a:pPr>')
    text = lambda t, size, bold=0, color="1B1F24": f'<c:tx><c:rich>{rich(size, color, bold)}<a:r><a:rPr lang="ko-KR" sz="{size}" b="{bold}"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:latin typeface="{FONT}"/><a:ea typeface="{FONT}"/></a:rPr><a:t>{escape(clean(t))}</a:t></a:r></a:p></c:rich></c:tx><c:overlay val="0"/>'
    props = lambda size, color="444B55": f'<c:txPr>{rich(size, color)}<a:endParaRPr lang="ko-KR"/></a:p></c:txPr>'
    fill = lambda c: f'<c:spPr><a:solidFill><a:srgbClr val="{c}"/></a:solidFill></c:spPr>'
    code = "0%" if percent else "#,##0"
    out = []
    for i, (name, ref, values, color) in enumerate(series):
        s = f'<c:ser><c:idx val="{i}"/><c:order val="{i}"/><c:tx><c:v>{escape(clean(name))}</c:v></c:tx>'
        if kind == "line":
            s += f'<c:spPr><a:ln w="28575" cap="rnd"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:round/></a:ln></c:spPr><c:marker><c:symbol val="circle"/><c:size val="6"/>{fill(color)}</c:marker>'
        else:
            s += fill(color) + '<c:invertIfNegative val="0"/>'
            s += "".join(f'<c:dPt><c:idx val="{k}"/><c:invertIfNegative val="0"/><c:bubble3D val="0"/>{fill(c)}</c:dPt>' for k, c in sorted((points or {}).items()))
        if kind == "line":  # 표가 바로 옆에 있어 점마다 숫자를 달지 않는다
            s += '<c:dLbls><c:showLegendKey val="0"/><c:showVal val="0"/><c:showCatName val="0"/><c:showSerName val="0"/><c:showPercent val="0"/><c:showBubbleSize val="0"/></c:dLbls>'
        light = stacked and sum(int(color[k:k + 2], 16) * w for k, w in ((0, .3), (2, .59), (4, .11))) < 150
        # 0은 숫자를 숨긴다: 누적 막대에서 글자가 겹친다
        s += "" if kind == "line" else (f'<c:dLbls><c:numFmt formatCode="{code};;" sourceLinked="0"/><c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>{props(900, "FFFFFF" if light else "1B1F24")}'
              f'<c:dLblPos val="{"ctr" if stacked else "outEnd"}"/><c:showLegendKey val="0"/><c:showVal val="1"/><c:showCatName val="0"/><c:showSerName val="0"/><c:showPercent val="0"/><c:showBubbleSize val="0"/></c:dLbls>')
        s += f'<c:cat><c:strRef><c:f>{escape(cats[0])}</c:f><c:strCache><c:ptCount val="{len(cats[1])}"/>' + "".join(f'<c:pt idx="{k}"><c:v>{escape(clean(v))}</c:v></c:pt>' for k, v in enumerate(cats[1])) + "</c:strCache></c:strRef></c:cat>"
        s += f'<c:val><c:numRef><c:f>{escape(ref)}</c:f><c:numCache><c:formatCode>{code}</c:formatCode><c:ptCount val="{len(values)}"/>' + "".join(f'<c:pt idx="{k}"><c:v>{v}</c:v></c:pt>' for k, v in enumerate(values) if v is not None) + "</c:numCache></c:numRef></c:val>"
        out.append(s + ('<c:smooth val="0"/>' if kind == "line" else "") + "</c:ser>")
    axis_line = '<c:spPr><a:ln w="9525"><a:solidFill><a:srgbClr val="BFC5CD"/></a:solidFill></a:ln></c:spPr>'
    if kind == "line":
        plot = f'<c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/>{"".join(out)}<c:marker val="1"/><c:axId val="1001"/><c:axId val="1002"/></c:lineChart>'
        orient, places = "minMax", ("b", "l")
    else:
        plot = f'<c:barChart><c:barDir val="bar"/><c:grouping val="{"stacked" if stacked else "clustered"}"/><c:varyColors val="0"/>{"".join(out)}<c:gapWidth val="45"/>{"<c:overlap val=\"100\"/>" if stacked else ""}<c:axId val="1001"/><c:axId val="1002"/></c:barChart>'
        orient, places = "maxMin", ("l", "t")
    label = lambda t: f"<c:title>{text(t, 900, color='59626E')}</c:title>" if t else ""
    plot += (f'<c:catAx><c:axId val="1001"/><c:scaling><c:orientation val="{orient}"/></c:scaling><c:delete val="0"/><c:axPos val="{places[0]}"/>{label(x_title)}<c:numFmt formatCode="General" sourceLinked="0"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="low"/>{axis_line}{props(1000, "1B1F24")}<c:crossAx val="1002"/><c:crosses val="autoZero"/><c:auto val="1"/><c:lblAlgn val="ctr"/><c:lblOffset val="100"/><c:noMultiLvlLbl val="0"/></c:catAx>'
             f'<c:valAx><c:axId val="1002"/><c:scaling><c:orientation val="minMax"/>{"<c:max val=\"1\"/>" if percent else ""}<c:min val="0"/></c:scaling><c:delete val="{0 if kind == "line" else 1}"/><c:axPos val="{places[1]}"/>'
             + ('<c:majorGridlines><c:spPr><a:ln w="6350"><a:solidFill><a:srgbClr val="E3E6EA"/></a:solidFill></a:ln></c:spPr></c:majorGridlines>' if kind == "line" else "")
             + f'{label(y_title)}<c:numFmt formatCode="{code}" sourceLinked="0"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/><c:spPr><a:ln><a:noFill/></a:ln></c:spPr>{props(900)}<c:crossAx val="1001"/><c:crosses val="autoZero"/><c:crossBetween val="between"/>{"<c:majorUnit val=\"0.2\"/>" if percent else ""}</c:valAx>')
    legend = f'<c:legend><c:legendPos val="b"/><c:overlay val="0"/>{props(1000)}</c:legend>' if len(series) > 1 else ""
    return (HEAD + '<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><c:roundedCorners val="0"/>'
            f'<c:chart><c:title>{text(title, 1200, 1)}</c:title><c:autoTitleDeleted val="0"/><c:plotArea><c:layout/>{plot}<c:spPr><a:noFill/></c:spPr></c:plotArea>{legend}<c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart>'
            '<c:spPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:ln w="9525"><a:solidFill><a:srgbClr val="D5D9DE"/></a:solidFill></a:ln></c:spPr></c:chartSpace>')
