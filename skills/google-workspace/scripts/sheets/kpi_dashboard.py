"""매출·KPI 대시보드: 기준 월을 고르면 숫자, 차트, 문장이 함께 바뀐다. python3 kpi_dashboard.py <출력 폴더>. 가상의 회사."""
import datetime as dt, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1]), "/workspace/skills/google-workspace/scripts"]
from gsheets import *

ORG, CH = "온누리상회 영업기획팀", ["자사몰", "오픈마켓", "매장"]  # 채널은 몇 개든 된다
MONTHS = [dt.date(y, m, 1) for y in (2025, 2026) for m in range(1, 13)][:23]  # 2026-11까지
SEASON = [.92, .88, .98, 1.0, 1.06, .97, .95, .93, 1.08, 1.05, 1.12, 1.15]
BASE = {"자사몰": (118, 1.021, 41), "오픈마켓": (164, 1.004, 33), "매장": (96, .997, 52)}  # 첫 달 매출(백만), 월 성장, 주문당 천 원
rows = []
for i, m in enumerate(MONTHS):
    for j, ch in enumerate(CH):
        a, g_, aov = BASE[ch]
        sales = round(a * g_ ** i * SEASON[m.month - 1] * (1 + ((i * 7 + j * 5) % 5 - 2) / 100), 1) * 1_000_000
        rows.append([m, ch, int(sales), round(sales / (aov * 1000 * (1 + i * .003))), int(sales * ([.09, .13, .02][j % 3] + (.02 if ch == "자사몰" and i > 19 else 0)))])
b = Book("매출 대시보드", theme="mono", accent="#1F5FBF", soft="#F3F5F8")
s = b.sheet("대시보드", cols=[24] + [86] * 12 + [24], rows=60)
d = b.sheet("데이터", cols=[100, 110, 130, 100, 120], rows=1000, freeze=4)
t = b.sheet("목표", cols=[100, 130], rows=60, freeze=4, tab="#9AA3AF")
N = len(CH)
SUM, GOAL, AD, ORD = (col(1 + N + i) for i in range(4))  # 계산 시트의 합계·목표·광고비율·주문 열
T0, T1 = 26, 26 + N  # 채널별 표의 첫 행과 합계 행
SHADES = ["accent", "#8FA0B8", "#CBD3DE", "#5B6E8C", "#B9A77F", "#7E9A84", "#C79A9A", "#A9A2C4"]
c = b.sheet("계산", cols=[90] * (5 + N), rows=40, hidden=True)
b.name("기준월", "대시보드!L2")

d.title("데이터", "매달 채널마다 한 줄씩 이어 붙입니다. 월은 그 달 1일로 적습니다. 단위: 원", at="A1")
d.grid("A4", ["월", "채널", "매출", "주문", "광고비"], rows, fmt=["yyyy-mm", None, WON, WON, WON], name="실적", types={"월": "date", "채널": CH, "매출": "money", "광고비": "money"})
t.title("월 목표", "", at="A1")
t.grid("A4", ["월", "매출 목표"], [[dt.date(2025, 12, 1), 462_000_000]] + [[dt.date(2026, m, 1), int((400 + 7 * m) * SEASON[m - 1]) * 1_000_000] for m in range(1, 13)], fmt=["yyyy-mm", WON], input_cols=("매출 목표",))

X = lambda k: f"데이터!${k}$5:${k}$1000"
sm = lambda k, m, ch=None: f'SUMIFS({X(k)},{X("A")},{m}' + (f',{X("B")},{ch}' if ch else "") + ")"
c.put("A1", [["월", *CH, "합계", "목표", "광고비 비율", "주문"]] + [[f"=EDATE(기준월,{i - 11})", *[f"={sm('C', f'$A{i + 2}', f'{col(1 + j)}$1')}/1000000" for j in range(N)], f"=SUM(B{i + 2}:{col(N)}{i + 2})", f"=IFERROR(INDEX(목표!$B$5:$B$60,MATCH($A{i + 2},목표!$A$5:$A$60,0))/1000000,0)", f"=IFERROR({sm('E', f'$A{i + 2}')}/{sm('C', f'$A{i + 2}')},0)", f"={sm('D', f'$A{i + 2}')}"] for i in range(12)])
c.fmt("A2:A13", num='yy"."m').fmt(f"B2:{GOAL}13", num=WON)
now, prev, year = "기준월", "EDATE(기준월,-1)", "EDATE(기준월,-12)"
s.title("매출 대시보드", '=YEAR(기준월)&"년 "&MONTH(기준월)&"월"&" · ' + ORG + ' · 단위: 백만 원"')
s.put("K2", "기준 월", size=9, color="muted", align="r").put("L2", dt.date(2026, 11, 1)).input("L2", num='yyyy"년" m"월"').fmt("L2:M2", merge=True)
goal = "IFERROR(INDEX(목표!$B$5:$B$60,MATCH(기준월,목표!$A$5:$A$60,0)),0)"
s.put("B4", f'="매출 "&TEXT({sm("C", now)}/100000000,"0.0")&"억 원, 목표의 "&TEXT(IFERROR({sm("C", now)}/{goal},0),"0.0%")&". 작년보다 가장 많이 는 채널은 "&INDEX(B{T0}:B{T1 - 1},MATCH(MAX(H{T0}:H{T1 - 1}),H{T0}:H{T1 - 1},0))&"입니다"', size=13, bold=True).fmt("B4:M4", bg="soft")
s.height(3, 12); s.height(4, 48); s.height(5, 14)
yoy = lambda k: f'=IFERROR("작년보다 "&TEXT({sm(k, now)}/{sm(k, year)}-1,"+0.0%;-0.0%"),"작년 자료 없음")'
for a, lab, f, note, num, tr in (("B", "매출", f"={sm('C', now)}/1000000", yoy("C"), WON, f"계산!{SUM}2:{SUM}13"), ("E", "목표 달성률", f"=IFERROR({sm('C', now)}/{goal},0)", f'="목표 "&TEXT({goal}/1000000,"#,##0")&"백만 원"', PCT1, None),
                                 ("H", "주문", f"={sm('D', now)}", yoy("D"), WON, f"계산!{ORD}2:{ORD}13"), ("K", "광고비 비율", f"=IFERROR({sm('E', now)}/{sm('C', now)},0)", f'="지난달 "&TEXT(IFERROR({sm("E", prev)}/{sm("C", prev)},0),"0.0%")', PCT1, f"계산!{AD}2:{AD}13")):
    s.kpi(f"{a}6", lab, f, note, num, width=3, trend=tr)
s.put("E9", "=" + spark("E7", "bar", b.t["accent"], max=1.1)).fmt("E9:G9", merge=True); s.height(9, 34)
s.height(10, 16)
s.chart("B11", "COMBO", "최근 12개월 매출(막대)과 목표(선)", "계산!A1:A13", [(f"계산!{SUM}1:{SUM}13", "#B8C4D6"), (f"계산!{GOAL}1:{GOAL}13", "ink", "LINE")], size=(596, 300), labels=[0], highlight=11)
s.chart("I11", "COLUMN", "채널별 매출", "계산!A1:A13", [(f"계산!{col(1 + j)}1:{col(1 + j)}13", SHADES[j % len(SHADES)]) for j in range(N)], size=(430, 300), stacked=True)
s.height(23, 14)
s.section("B24", "채널별 성과", "백만 원", end="M")
s.put("B25", [["채널", "", "매출", "비중", "지난달", "작년 같은 달", "작년 대비", "광고비 비율", "주문당 금액(원)", "", "최근 12개월", ""]], size=9, bold=True, color="muted").fmt("D25:K25", align="r")
for i in range(N + 1):
    r = T0 + i; ch = f"$B{r}" if i < N else None
    v = lambda k, m: sm(k, m, ch)
    s.put(f"B{r}", [[f"=계산!{col(1 + i)}1" if i < N else "합계", None, f"={v('C', now)}/1000000", f"=IFERROR(D{r}/$D${T1},0)", f"={v('C', prev)}/1000000", f"={v('C', year)}/1000000", f"=IFERROR(D{r}/G{r}-1,0)", f"=IFERROR({v('E', now)}/{v('C', now)},0)", f"=IFERROR({v('C', now)}/{v('D', now)},0)", None, "=" + spark(f"계산!{col(1 + i)}2:{col(1 + i)}13", "line", b.t["accent"], linewidth=2)]])
    s.fmt(f"L{r}:M{r}", merge=True); s.height(r, 32)
s.fmt(f"B{T0}:B{T1}", bold=True).fmt(f"D{T0}:D{T1}", num=WON, bold=True, align="r").fmt(f"E{T0}:E{T1}", num=PCT1, align="r").fmt(f"F{T0}:G{T1}", num=WON, align="r").fmt(f"H{T0}:H{T1}", num=DELTA, align="r", bold=True).fmt(f"I{T0}:I{T1}", num=PCT1, align="r").fmt(f"J{T0}:J{T1}", num=WON, align="r")
s.line(f"B{T0}:M{T1 - 1}", inner=1).fmt(f"B{T1}:M{T1}", bg="soft", bold=True).line(f"B{T1}:M{T1}", top=1, bottom=2, color="ink")
s.rule(f"H{T0}:H{T1}", f"=H{T0}<0", color="#A8261D").rule(f"H{T0}:H{T1}", f"=H{T0}>0", color="#1E6B45")
s.put(f"B{T1 + 1}", "자료: '데이터' 시트. 광고비 비율 = 광고비 ÷ 매출.", size=8, color="muted")
b.save(outdir(), "kpi_dashboard")
