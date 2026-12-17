"""Verified Korean example: 2027 사업계획 KPI workbook (assumptions → monthly P&L → KPI summary + combo chart).

Run:  python3 scripts/example_kpi_ko.py kpi.xlsx   then recalculate and check it as SKILL.md says.
Amounts are stored in 원 and shown in 백만원 with `#,##0,,`; every input carries its source.
"""
import sys
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.properties import PageSetupProperties

FONT = "Malgun Gothic"  # delivery font; the preview renderer may substitute it
NAVY, TEAL, GREY = "1F3864", "2E86AB", "BFBFBF"
EOK = "#,##0,,"  # 원 → 백만원 display
f = lambda **k: Font(name=FONT, **k)
hdr_font, hdr_fill = f(bold=True, color="FFFFFF"), PatternFill("solid", fgColor=NAVY)
box = Border(*(Side(style="thin", color=GREY),) * 4)


def width(ws, col, texts):  # Korean needs ~2 width units per character
    ws.column_dimensions[col].width = max(len(str(t)) for t in texts) * 2 + 2


def a4_landscape(ws, title_rows):
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = "landscape"
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.print_title_rows = title_rows


def title(ws, text, span):
    ws["A1"] = text
    ws["A1"].font = f(bold=True, size=14)
    ws.merge_cells(f"A1:{span}1")  # merged so no viewer clips it


def header(ws, row, labels):
    for j, t in enumerate(labels, 1):
        c = ws.cell(row, j, t)
        c.font, c.fill, c.border = hdr_font, hdr_fill, box
        c.alignment = Alignment(horizontal="left" if j == 1 else "center", vertical="center")


wb = Workbook()

# 가정: inputs in blue on yellow, one per row, with a source
a = wb.active
a.title = "가정"
title(a, "2027년 사업계획 주요 가정", "C")
header(a, 3, ["항목", "값", "출처"])
inputs = [("기준 월 매출(원)", 1_250_000_000, "#,##0", "2026년 12월 실적, 재무팀 제공"),
          ("월 매출 성장률", 0.025, "0.0%", "2027 경영계획 목표"),
          ("매출원가율", 0.58, "0.0%", "2026년 1~11월 평균"),
          ("판관비(월, 원)", 310_000_000, "#,##0", "2026년 하반기 평균"),
          ("법인세율", 0.209, "0.0%", "지방세 포함 실효세율")]
for i, (k, v, nf, src) in enumerate(inputs, 4):
    a.cell(i, 1, k).font = f()
    c = a.cell(i, 2, v)
    c.font, c.fill, c.number_format = f(color="0000FF"), PatternFill("solid", fgColor="FFFF00"), nf
    a.cell(i, 3, src).font = f()
    for j in (1, 2, 3):
        a.cell(i, j).border = box
width(a, "A", [r[0] for r in inputs]); a.column_dimensions["B"].width = 16; width(a, "C", [r[3] for r in inputs])
a.freeze_panes = "A4"
a4_landscape(a, "3:3")

# 월별 손익 (formulas only; inputs are referenced, never typed in)
p = wb.create_sheet("월별 손익")
title(p, "2027년 월별 손익 계획 (단위: 백만원)", "N")
header(p, 3, ["구분"] + [f"{m}월" for m in range(1, 13)] + ["연간 합계"])
labels = ["매출액", "매출원가", "매출총이익", "판관비", "영업이익", "영업이익률"]
for i, lab in enumerate(labels, 4):
    p.cell(i, 1, lab).font = f(bold=lab in ("매출총이익", "영업이익"))
    p.cell(i, 1).border = box
for j in range(2, 14):
    c, prev = L(j), L(j - 1)
    p[f"{c}4"] = "=가정!$B$4" if j == 2 else f"={prev}4*(1+가정!$B$5)"
    p[f"{c}5"] = f"={c}4*가정!$B$6"
    p[f"{c}6"] = f"={c}4-{c}5"
    p[f"{c}7"] = "=가정!$B$7"
    p[f"{c}8"] = f"={c}6-{c}7"
    p[f"{c}9"] = f"=IF({c}4=0,0,{c}8/{c}4)"
for r in range(4, 9):
    p[f"N{r}"] = f"=SUM(B{r}:M{r})"
p["N9"] = "=IF(N4=0,0,N8/N4)"
for r in range(4, 10):
    for j in range(2, 15):
        c = p.cell(r, j)
        c.font = f(color="008000") if r in (4, 7) and j < 14 else f(bold=j == 14)
        c.number_format = "0.0%" if r == 9 else f"{EOK};({EOK});-"
        c.alignment, c.border = Alignment(horizontal="right"), box
width(p, "A", labels)
for j in range(2, 15):
    p.column_dimensions[L(j)].width = 9
p.column_dimensions["N"].width = 11
p["A11"] = "주: 녹색 글자는 가정 시트 연결값, 나머지는 수식. 입력값은 가정 시트의 파란 글자만 바꾼다."
p["A11"].font = f(color="808080")
p.merge_cells("A11:N11")
p.freeze_panes = "B4"
a4_landscape(p, "3:3")

# Combo chart: 매출액 columns + 영업이익률 line on a secondary axis; the cell above names it, so no chart title
p["A13"] = "월별 매출액(백만원)과 영업이익률"
p["A13"].font = f(bold=True, size=12)
p.merge_cells("A13:N13")
bar = BarChart()
bar.type, bar.title, bar.style = "col", None, 10
bar.add_data(Reference(p, min_col=1, max_col=13, min_row=4, max_row=4), from_rows=True, titles_from_data=True)
bar.set_categories(Reference(p, min_col=2, max_col=13, min_row=3))
bar.series[0].graphicalProperties.solidFill = NAVY
bar.y_axis.number_format, bar.y_axis.title = EOK, "백만원"
line = LineChart()
line.add_data(Reference(p, min_col=1, max_col=13, min_row=9, max_row=9), from_rows=True, titles_from_data=True)
line.series[0].graphicalProperties.line.solidFill = TEAL
line.series[0].graphicalProperties.line.width = 28575
line.y_axis.axId, line.y_axis.crosses, line.y_axis.number_format = 200, "max", "0%"
line.y_axis.majorGridlines = None
for ax in (bar.x_axis, bar.y_axis, line.y_axis):
    ax.delete = False  # openpyxl ≥3.1 hides axes unless told otherwise
bar += line
bar.legend.position = "b"
bar.width, bar.height = 24, 9
p.add_chart(bar, "A14")

# KPI 요약 first
k = wb.create_sheet("KPI 요약", 0)
title(k, "2027년 사업계획 KPI 요약", "C")
header(k, 3, ["지표", "값", "산식"])
kpis = [("연간 매출액(백만원)", "='월별 손익'!N4", EOK, "월별 손익 N4"),
        ("연간 영업이익(백만원)", "='월별 손익'!N8", EOK, "월별 손익 N8"),
        ("영업이익률", "='월별 손익'!N9", "0.0%", "영업이익 ÷ 매출액"),
        ("세후 순이익(백만원)", "='월별 손익'!N8*(1-가정!B8)", EOK, "영업이익 × (1 − 법인세율)"),
        ("12월 매출 ÷ 1월 매출", "='월별 손익'!M4/'월별 손익'!B4", '0.00"배"', "성장 배수")]
for i, (lab, fx, nf, note) in enumerate(kpis, 4):
    k.cell(i, 1, lab).font = f(bold=True)
    c = k.cell(i, 2, fx)
    c.font, c.number_format, c.alignment = f(color="008000"), nf, Alignment(horizontal="right")
    k.cell(i, 3, note).font = f(color="595959")
    for j in (1, 2, 3):
        k.cell(i, j).border = box
width(k, "A", [r[0] for r in kpis]); k.column_dimensions["B"].width = 14; width(k, "C", [r[3] for r in kpis])
k.freeze_panes = "A4"
a4_landscape(k, "3:3")

wb.save(sys.argv[1])
print("saved", sys.argv[1])
