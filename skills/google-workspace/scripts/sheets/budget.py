"""예산·지출 관리: 지출을 한 줄씩 쓰면 항목별 집행률과 월별 차트가 바뀐다. python3 budget.py <출력 폴더>. 가상의 회사."""
import datetime as dt, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1]), "/workspace/skills/google-workspace/scripts"]
from gsheets import *

YEAR = 2026
PLAN = {"소프트웨어 구독": [180] * 12, "교육·도서": [60, 60, 120, 60, 60, 120, 60, 60, 120, 60, 60, 60], "회의·다과": [40] * 12, "외주 디자인": [0, 200, 200, 0, 300, 300, 0, 200, 200, 300, 300, 200],
        "출장·교통": [50, 50, 80, 50, 50, 80, 50, 50, 80, 80, 80, 50], "비품": [100, 30, 30, 30, 30, 100, 30, 30, 30, 30, 30, 30]}  # 만 원
ITEMS, PAY = list(PLAN), ["법인카드", "계좌이체", "개인 정산"]
RATIO = {"소프트웨어 구독": [1.0, 1.0, 1.0, 1.02, 1.02, 1.02, 1.05, 1.05, 1.05, 1.08, 1.08, 1.08], "교육·도서": [.4, .7, .8, .5, .6, .9, .3, .2, .8, .6, .9, .2], "회의·다과": [.9, 1.0, 1.1, .8, 1.0, 1.2, .7, .6, 1.1, 1.2, 1.3, .9],
         "외주 디자인": [0, .9, 1.1, 0, 1.0, 1.15, 0, 1.0, 1.2, 1.1, 1.2, .6], "출장·교통": [.6, .9, 1.1, .7, .8, 1.0, .5, .4, .9, 1.0, .9, .3], "비품": [.9, .5, .3, .8, .2, 1.1, .4, 0, .6, .9, .5, .4]}
WHAT = {"소프트웨어 구독": ("디자인·협업 도구 정기 결제", "클라우드웍스"), "교육·도서": ("직무 교육 수강료", "배움나루"), "회의·다과": ("주간 회의 다과", "온아침베이커리"), "외주 디자인": ("상세 페이지 디자인", "한빛스튜디오"), "출장·교통": ("거래처 방문 교통비", "개별 정산"), "비품": ("사무용품 구입", "문구나라")}
rows = [[dt.date(YEAR, m + 1, 4 + 3 * i), it, WHAT[it][0], WHAT[it][1], round(PLAN[it][m] * RATIO[it][m]) * 10000, PAY[(m + i) % 3 if it == "출장·교통" else i % 2], not (m == 11 and i > 3)]
        for m in range(12) for i, it in enumerate(ITEMS) if PLAN[it][m] * RATIO[it][m]]

b = Book("마케팅팀 예산·지출 2026", theme="pine")
s = b.sheet("요약", cols=[24, 150] + [96] * 9 + [24], rows=60)
g = b.sheet("지출 내역", cols=[100, 130, 260, 150, 120, 100, 70], rows=600, freeze=4)
p = b.sheet("예산", cols=[150] + [82] * 12 + [100], rows=30, freeze=4, freeze_cols=1, tab="#9AA3AF")
c = b.sheet("계산", cols=[80, 100, 100], rows=20, hidden=True)
b.name("기준월", "요약!K2")

p.title("월별 예산", "연초에 정한 금액입니다. 강조색 숫자를 고치면 요약이 바뀝니다. 단위: 원", at="A1")
n = len(ITEMS)
p.grid("A4", ["항목"] + [f"{m}월" for m in range(1, 13)] + ["합계"], [[k] + [v * 10000 for v in PLAN[k]] + [f"=SUM(B{5 + i}:M{5 + i})"] for i, k in enumerate(ITEMS)] + [["합계"] + [f"=SUM({col(c)}5:{col(c)}{4 + n})" for c in range(1, 14)]],
       fmt=[None] + [WON] * 13, total=True)
p.fmt(f"B5:M{4 + n}", color="accent")

g.title("지출 내역", "쓴 날마다 한 줄씩 이어 적습니다. 항목은 목록에서 고릅니다. 단위: 원", at="A1")
g.grid("A4", ["날짜", "항목", "내용", "거래처", "금액", "결제", "증빙"], rows, fmt=[DATE, None, None, None, WON], align="clllrcc", name="지출",
       types={"날짜": "date", "항목": f"=예산!$A$5:$A${4 + n}", "금액": "money", "결제": PAY, "증빙": "check"})

D = lambda c: f"'지출 내역'!${c}$5:${c}$600"
upto = f'{D("A")},"<="&EOMONTH(DATE({YEAR},기준월,1),0)'
s.title("예산과 지출", f'="{YEAR}년 1월 ~ "&기준월&"월 · 마케팅팀 · 단위: 원"')
s.put("J2", "기준 월", size=9, color="muted", align="r").put("K2", 12).input("K2", list(range(1, 13)), '0"월"')
T, tot = 23, 23 + n  # 항목 표의 첫 행과 합계 행
s.fmt("B4:K4", bg="soft")
s.height(4, 48); s.height(3, 12); s.height(5, 14)
CARDS = (("B", 2, "기간 예산", f"=C{tot}", f'="연간 예산 "&TEXT(예산!N{5 + n},"#,##0")', WON), ("D", 2, "지출", f"=D{tot}", f'="기간 예산의 "&TEXT(F{tot},"0.0%")', WON),
         ("F", 3, "남은 기간 예산", f"=E{tot}", "기간 예산에서 지출을 뺀 값", '#,##0;"초과 "#,##0'), ("I", 3, "증빙 없는 지출", f'=COUNTIFS({D("G")},FALSE,{D("E")},">0")', "영수증을 받으면 체크합니다", '0"건"'))
for a, w, lab, f, note, num in CARDS: s.kpi(f"{a}6", lab, f, note, num, width=w)
s.put("B4", f'="예산의 "&TEXT(D{tot}/C{tot},"0%")&"를 썼습니다. "&IF(COUNTIF(F{T}:F{tot - 1},">1")=0,"넘긴 항목은 없습니다","가장 많이 넘긴 항목은 \'"&INDEX(B{T}:B{tot - 1},MATCH(MAX(F{T}:F{tot - 1}),F{T}:F{tot - 1},0))&"\'입니다")', bold=True, size=13)
s.height(9, 8); s.height(10, 14)
s.chart("B11", "COMBO", "월별 지출(막대)과 예산(선), 만 원", "계산!A1:A13", [("계산!B1:B13", "accent"), ("계산!C1:C13", "#9AA3AF", "LINE")], size=(1012, 240))
s.section("B21", "항목별 집행", "집행률이 100%를 넘으면 붉게 표시", end="K")
s.put("B22", [["항목", "예산", "지출", "남음", "집행률", "", "", "", "이번 달", "지난달"]], size=9, bold=True, color="muted").fmt("C22:F22", align="r").fmt("J22:K22", align="r")
mon = lambda k, m: f'SUMIFS({D("E")},{D("B")},{k},{D("A")},">="&DATE({YEAR},{m},1),{D("A")},"<="&EOMONTH(DATE({YEAR},{m},1),0))'
for i in range(n + 1):
    r, k = T + i, f"$B{T + i}"
    if i < n: s.put(f"B{r}", [[f"=예산!A{5 + i}", f"=SUM(예산!B{5 + i}:INDEX(예산!B{5 + i}:M{5 + i},기준월))", f'=SUMIFS({D("E")},{D("B")},{k},{upto})', f"=C{r}-D{r}", f"=IFERROR(D{r}/C{r},0)", "=" + spark(f"F{r}", "bar", b.t["accent"], max=1.3), None, None, "=" + mon(k, "기준월"), f'=IF(기준월=1,0,{mon(k, "기준월-1")})']])
    else: s.put(f"B{r}", [["합계"] + [f"=SUM({c}{T}:{c}{r - 1})" for c in "CDE"] + [f"=IFERROR(D{r}/C{r},0)", "=" + spark(f"F{r}", "bar", b.t["ink"], max=1.3), None, None, f"=SUM(J{T}:J{r - 1})", f"=SUM(K{T}:K{r - 1})"]])
    s.fmt(f"G{r}:I{r}", merge=True)
s.fmt(f"C{T}:E{tot}", num='#,##0;"▲"#,##0;"–"', align="r").fmt(f"F{T}:F{tot}", num=PCT, bold=True, align="r").fmt(f"J{T}:K{tot}", num='#,##0;-#,##0;"–"', align="r").fmt(f"B{T}:B{tot}", bold=True).fmt(f"B{tot}:K{tot}", bold=True, bg="soft")
s.line(f"B{T}:K{tot - 1}", inner=1).line(f"B{tot}:K{tot}", top=1, bottom=2, color="ink")
s.rule(f"E{T}:F{tot}", f"=$F{T}>1", color="#A8261D", bold=True)

c.put("A1", [["월", "지출", "예산"]] + [[f"{m}월", f'=IF({m}>기준월,0,SUMIFS({D("E")},{D("A")},">="&DATE({YEAR},{m},1),{D("A")},"<="&EOMONTH(DATE({YEAR},{m},1),0))/10000)', f"=예산!{col(m)}{5 + n}/10000"] for m in range(1, 13)]).fmt("B2:C13", num=WON)
b.save(outdir(), "budget")
