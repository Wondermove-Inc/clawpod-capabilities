#!/usr/bin/env python3
"""Workbook that goes with a note: lists of quotations and clips, tables with live formulas, the videos and the sources. video.js runs it.

    python3 xlsx.py spec.json out.xlsx

A sheet: {name, title, note, inputs: [[이름, 값, "변수", 단위/설명, "서식"]…], head: […], rows: [[…]…], formats: ["", "#,##0"…],
widths: […], pick: 강조할 행 번호(0부터), total: true, source}. A cell that starts with "=" is a formula; {r} in it is its own row,
{first} and {last} the first and last row of the table, and an input is called by its 변수 name.
{"time": seconds, "url": …} is a real time value that opens the video there; {"image": file} puts a picture in the cell; wrap: rows as high as their text.
"""
import json, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).parent))
from yt import need  # installs what is missing

try:
    need("PIL", "Pillow")  # openpyxl looks for it once, when it is loaded
except RuntimeError:
    pass
need("openpyxl")
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.workbook.defined_name import DefinedName


def width(v):
    return sum(2 if ord(c) > 0x1100 else 1.05 for c in str(v))


def safe_names(sheets):
    """Input names that Excel would read as a cell (fx26, q1, R, C) or refuse (spaces, a leading digit) get another name, in the formulas too."""
    new, seen = {}, {}
    for s in sheets:
        for i in s.get("inputs") or []:
            old = str(i[2])
            name = re.sub(r"[^\w.]", "_", old)
            if re.fullmatch(r"[A-Za-z]{1,3}\d{1,7}|[RrCc]|[Rr]\d*[Cc]\d*|[Rr]\d+|[Cc]\d+", name) or re.match(r"[\d.]", name):
                name = f"in_{name}"
            if name != old:
                new[old] = name
                print(f"참고: 엑셀이 칸 주소로 읽거나 받지 않는 입력 이름 '{old}'을 '{name}'으로 바꿈(수식도 함께)")
            if name.lower() in seen:
                print(f"참고: 입력 이름 '{old}'이 두 번 쓰임: 수식은 뒤의 값을 읽으니 하나를 바꿀 것")
            seen[name.lower()] = 1
            i[2] = name
    if new:
        find = re.compile(r'"[^"]*"|(?<![\w.!$])(' + "|".join(sorted(map(re.escape, new), key=len, reverse=True)) + r")(?![\w.({!])")
        for s in sheets:
            s["rows"] = [[find.sub(lambda m: new[m[1]] if m[1] else m[0], v) if isinstance(v, str) and v.startswith("=") else v for v in row] for row in s["rows"]]


def picture(ws, file, r, c, wide=160):
    """A small copy of the picture, sitting in its cell."""
    import io
    from openpyxl.drawing.image import Image as Drawing
    from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, OneCellAnchor
    from openpyxl.drawing.xdr import XDRPositiveSize2D
    from openpyxl.utils.units import pixels_to_EMU as emu
    from PIL import Image
    im = Image.open(file).convert("RGB")
    im.thumbnail((wide * 2, 190))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=82)
    d, w, h = Drawing(buf), round(im.width / 2), round(im.height / 2)
    d.anchor = OneCellAnchor(_from=AnchorMarker(col=c - 1, colOff=emu(6), row=r - 1, rowOff=emu(5)), ext=XDRPositiveSize2D(emu(w), emu(h)))
    ws.add_image(d)


def build(spec, out):
    safe_names(spec["sheets"])
    T, wb = spec["theme"], Workbook()
    wb.remove(wb.active)
    face = lambda **o: Font(name="맑은 고딕", **{"size": 10, "color": T["ink"], **o})
    fill, line = lambda c: PatternFill("solid", fgColor=c), lambda c, w="thin": Side(style=w, color=c)
    marks = {s["id"]: s["n"] for s in spec["sources"]}
    text = lambda v: re.sub(r"\[@([\w-]+)\]", lambda m: f"[{marks[m[1]]}]" if m[1] in marks else "", v).replace("**", "") if isinstance(v, str) else v

    def sheet(name, title, note, widths):
        short = re.sub(r"\s+", " ", re.sub(r"[\[\]:*?/\\']", " ", name)).strip()[:31].strip() or "표"
        if short != name:
            print(f"참고: 시트 이름 '{name}'을 '{short}'(으)로 줄임(31자, 쓸 수 없는 글자)")
        base, k = short, 2
        while short.lower() in (t.lower() for t in wb.sheetnames):
            short, k = f"{base[:28]} {k}", k + 1
        ws = wb.create_sheet(short)
        ws.sheet_view.showGridLines = False
        ws.column_dimensions["A"].width = 2.5
        for i, w in enumerate(widths, 2):
            ws.column_dimensions[L(i)].width = w
        ws["B2"], ws["B2"].font = text(title or name), face(size=16, bold=True)
        ws.row_dimensions[2].height = 28
        if note:
            ws["B3"], ws["B3"].font = text(note), face(color=T["sub"])
        ws.page_setup.orientation, ws.page_setup.paperSize = "landscape", 9
        ws.page_setup.fitToWidth, ws.page_setup.fitToHeight, ws.sheet_properties.pageSetUpPr.fitToPage = 1, 0, True
        return ws

    for s in spec["sheets"]:
        head, rows, n = s["head"], s["rows"], len(s["head"])
        inputs = s.get("inputs") or []
        auto = [min(34, max([9, width(head[i]) * 0.62 + 4 if len(str(head[i])) > 9 else width(head[i]) + 4] + [width(text(r[i])) * 1.08 + 2 for r in rows if i < len(r) and not str(r[i]).startswith("=")])) for i in range(n)]
        if inputs:
            auto[0] = max(auto[0], *(width(i[0]) * 1.08 + 2 for i in inputs))
        ws, r = sheet(s["name"], s.get("title"), s.get("note"), s.get("widths") or auto), 5
        if inputs:
            ws.cell(r, 2, "입력값: 파란 칸을 바꾸면 아래가 다시 계산됩니다").font = face(bold=True, color=T["accent"])
            for label, value, var, *more in inputs:
                r += 1
                ws.cell(r, 2, text(label)).font = face()
                c = ws.cell(r, 3, value)
                c.font, c.fill, c.number_format = face(bold=True, color="1F4FBF"), fill("EAF1FD"), (more[1] if len(more) > 1 else "General")
                c.border = Border(bottom=line("9DB7EA"))
                ws.cell(r, 4, text(more[0]) if more else None).font = face(color=T["sub"], size=9)
                wb.defined_names[var] = DefinedName(var, attr_text=f"'{ws.title}'!$C${r}")
            r += 2
        top = r
        for i, h in enumerate(head, 2):
            c = ws.cell(r, i, text(h))
            c.font, c.fill = face(bold=True, color="FFFFFF"), fill(T["accent"])
            c.alignment = Alignment(horizontal="left" if i == 2 and not s.get("wrap") else "center", vertical="center", wrap_text=True)
        ws.row_dimensions[r].height = 32
        first, last = r + 1, r + len(rows)
        for j, row in enumerate(rows):
            r += 1
            strong, end = j == s.get("pick"), s.get("total") and j == len(rows) - 1
            for i, v in enumerate(row):
                if isinstance(v, dict) and "image" in v:
                    picture(ws, v["image"], r, i + 2)
                    ws.cell(r, i + 2).border = Border(top=line(T["rule"]), bottom=line(T["ink"] if j == len(rows) - 1 else T["rule"]))
                    continue
                stamp = v if isinstance(v, dict) else None
                v = int(stamp["time"]) / 86400 if stamp else text(v)
                if isinstance(v, str) and v.startswith("="):
                    v = v.replace("{r}", str(r)).replace("{first}", str(first)).replace("{last}", str(last - 1 if end else last))  # a total does not add itself
                c = ws.cell(r, i + 2, v)
                number = isinstance(v, (int, float)) or str(v).startswith("=")
                c.font, c.alignment = face(bold=bool(strong or end)), Alignment(horizontal="right" if number else "left", vertical="center", wrap_text=not number)
                c.number_format = (s.get("formats") or [])[i] if number and i < len(s.get("formats") or []) and s["formats"][i] else ("#,##0" if number else "General")
                c.border = Border(top=line(T["ink"] if end else T["rule"]), bottom=line(T["ink"] if j == len(rows) - 1 else T["rule"]))
                if stamp:
                    c.number_format = "[h]:mm:ss" if stamp["time"] >= 3600 else "m:ss"
                    if stamp.get("url"):
                        c.hyperlink, c.font = stamp["url"], face(color="1F4FBF", bold=True, underline="single")
                if strong:
                    c.fill = fill(T["pale"])
                if s.get("wrap"):
                    c.alignment = Alignment(horizontal="center", vertical="center") if number else Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
            if s.get("wrap"):
                need = max([1] + [sum(max(1, -(-width(p) // max(4, (ws.column_dimensions[L(i + 2)].width or 9) - 3))) for p in str(text(v)).split("\n")) for i, v in enumerate(row) if isinstance(v, str) and not v.startswith("=")])
                ws.row_dimensions[r].height = max(80 if any(isinstance(v, dict) and "image" in v for v in row) else 24, need * 15 + 10)
                continue
            ws.row_dimensions[r].height = 22 if all(width(v) <= (ws.column_dimensions[L(i + 2)].width or 9) for i, v in enumerate(row) if isinstance(v, str) and not v.startswith("=")) else 36
        if s.get("source"):
            ws.cell(r + 1, 2, text(s["source"])).font = face(size=9, color=T["sub"])
        ws.freeze_panes = ws.cell(top + 1, 3) if len(rows) > 12 else None
        ws.print_title_rows = f"{top}:{top}"

    if spec.get("videos"):
        ws = sheet("영상", "영상", "말한 그대로 적은 칸에서 [ ] 안은 자막이 잘못 적은 말을 바로잡은 것입니다" if spec.get("mended") else None, [12, 60, 24, 14, 10, 24, 48])
        for i, h in enumerate(["이름", "제목", "채널", "올린 날", "길이", "대본", "링크"], 2):
            c = ws.cell(5, i, h)
            c.font, c.fill, c.alignment = face(bold=True, color="FFFFFF"), fill(T["accent"]), Alignment(vertical="center")
        for j, s in enumerate(spec["videos"], 6):
            for i, v in enumerate([s["tag"], s["title"], s.get("channel"), s.get("date"), (s.get("length") or 0) / 86400, s.get("caption"), s.get("url")], 2):
                c = ws.cell(j, i, v)
                c.font, c.alignment, c.border = face(), Alignment(vertical="center", horizontal="left", wrap_text=True), Border(bottom=line(T["rule"]))
                if i == 6:
                    c.number_format = "[h]:mm:ss" if (s.get("length") or 0) >= 3600 else "m:ss"
                if i == 8 and v:
                    c.hyperlink, c.font = v, face(color="1F4FBF", size=9)
            ws.row_dimensions[j].height = 18 * max(1, -(-width(s["title"] or "") // 56))
    if spec["sources"]:
        ws = sheet("출처", "출처", "번호는 보고서의 출처 번호와 같습니다", [6, 24, 58, 16, 8, 14, 60])
        for i, h in enumerate(["번호", "기관", "제목", "날짜", "등급", "열람", "링크"], 2):
            c = ws.cell(5, i, h)
            c.font, c.fill, c.alignment = face(bold=True, color="FFFFFF"), fill(T["accent"]), Alignment(vertical="center")
        for j, s in enumerate(spec["sources"], 6):
            for i, key in enumerate(["n", "org", "title", "date", "grade", "seen", "url"], 2):
                c = ws.cell(j, i, s.get(key))
                c.font, c.alignment, c.border = face(), Alignment(vertical="center", horizontal="left", wrap_text=key in ("org", "title", "date")), Border(bottom=line(T["rule"]))
                if key == "url" and str(s.get(key, "")).startswith("http") and len(s["url"]) < 2000:
                    c.hyperlink, c.font = s["url"], face(color="1F4FBF", size=9)
            ws.row_dimensions[j].height = 18 * max(1, -(-width(s.get("title") or "") // 54), -(-width(s.get("org") or "") // 22), -(-width(s.get("date") or "") // 14))
        ws.freeze_panes = "B6"
    wb.save(out)


def results(path):
    """Put GridCraft's results into the formula cells, so phones and previews show numbers, not blanks."""
    if not shutil.which("gridcraft-cli"):
        return print("참고: gridcraft-cli가 없어 수식 결과는 엑셀에서 열 때 계산됨")
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["gridcraft-cli", "convert", path, f"{d}/v.json"], check=True, capture_output=True)
        values = {}
        for s in json.loads(Path(f"{d}/v.json").read_text())["sheets"]:
            values[s["name"]] = {f"{L(int(c) + 1)}{int(r) + 1}": x["value"] for b in s["cells"]["bands"].values() for r, row in b["rows"].items() for c, x in row.items()}
        from openpyxl import load_workbook
        names, bad = load_workbook(path).sheetnames, []
        with zipfile.ZipFile(path) as zi, zipfile.ZipFile(f"{d}/o.xlsx", "w", zipfile.ZIP_DEFLATED) as zo:
            for it in zi.infolist():
                data = zi.read(it.filename)
                m = re.fullmatch(r"xl/worksheets/sheet(\d+)\.xml", it.filename)
                if m:
                    name = names[int(m[1]) - 1]

                    def put(c):
                        v = values[name].get(c[1])
                        v = v if isinstance(v, dict) else {}
                        if v.get("t") == "Number":
                            return f'<c r="{c[1]}"{c[2]}>{c[3]}<v>{v["v"]!r}</v></c>'
                        if v.get("t") == "Text":
                            return f'<c r="{c[1]}"{c[2]} t="str">{c[3]}<v>{escape(v["v"])}</v></c>'
                        bad.append(f"{name}!{c[1]}")
                        return c[0]
                    data = re.sub(r'<c r="([A-Z]+\d+)"([^>]*?)>(<f>.*?</f>)<v\s*/?>(?:</v>)?</c>', put, data.decode("utf-8"), flags=re.S).encode("utf-8")
                zo.writestr(it, data)
        shutil.copyfile(f"{d}/o.xlsx", path)
    if bad:
        print(f"참고: 수식이 계산되지 않는 칸: {', '.join(bad[:12])}")


if __name__ == "__main__":
    build(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), sys.argv[2])
    results(sys.argv[2])
    print(sys.argv[2])
