"""매달 채우는 지점별 장부: 입력 한 장에 한 달 한 줄, 요약과 차트는 입력이 끝난 달까지 저절로 따라온다 (theme: ledger).

    python3 sample_monthly.py out.xlsx
작은 회사가 가장 자주 찾는 형태. 지점 대신 팀·상품·강사를 넣어도 같다. 강조색은 늘 손봐야 할 지점에 간다. 가상의 숫자.
"""
import datetime as dt, sys
from xlkit import *

G, F = ["성수점", "신촌점", "노원점"], ["매출", "이용자", "임차료", "인건비", "기타 비용"]
rent, sales = [420, 510, 280], [[1980, 1930, 1905, 1840, 1790, 1725, 1690, 1640], [1720, 1765, 1810, 1870, 1865, 1920, 1985, 2040], [905, 930, 980, 1010, 1040, 1015, 1060, 1085]]
visit = [[1650, 1600, 1570, 1510, 1460, 1395, 1350, 1300], [1430, 1470, 1500, 1560, 1550, 1610, 1660, 1705], [820, 845, 880, 905, 930, 910, 950, 975]]
pay, etc = [610, 560, 330], [210, 190, 120]
values = {g: [[sales[k][m], visit[k][m], rent[k] if m == 0 else None, pay[k] + 5 * (m // 3), etc[k] + (m * 7) % 23] for m in range(8)] for k, g in enumerate(G)}

bk = Book("ledger", "스터디카페 월간 장부", org="온빛스터디 운영팀")
s = bk.sheet("요약", one_page=True, colw=13)
m = bk.monthly("입력", "장부", G, F, dt.date(2026, 1, 1), values, carry=["임차료"], title="월별 입력", meta="금액 단위: 만원")
P = "{매출}-{임차료}-{인건비}-{기타 비용}"  # 손익: 입력 항목으로 쓴 식

# 지점별 지금 상태 → 가장 나빠진 지점이 '손볼 곳'
c = bk.calc()
t = c.table(["지점", "손익", "석 달 전 손익", "변화", Col("손익률", fmt=PCT)], [[g, "=" + m.now(g, P), f'=IFERROR({m.now(g, P, 3)},"")', '=IF(D{r}="","",C{r}-D{r})', f'=IFERROR(C{{r}}/{m.now(g, "매출")},"")'] for g in G])
old = f"COUNT({t.col(3)})>0"  # 석 달 전 자료가 있는가: 없으면 변화 대신 이번 달 손익이 가장 낮은 지점
c.put(c.r, 1, "손볼 곳"), c.put(c.r, 2, f"=INDEX({t.col(0)},IF({old},MATCH(MIN({t.col(3)}),{t.col(3)},0),MATCH(MIN({t.col(1)}),{t.col(1)},0)))")
bad = c.addr(c.r, 2)
c.r += 1
at = f"MATCH({bad},{t.col(0)},0)"

s.title("스터디카페 월간 점검", sub=f'={m.label()}&" 마감 기준 · 직영 3개 지점"', meta="단위: 만원")
low = f"MIN({t.col(3)})"
s.message([f'=IF({m.count}=0,"아직 모든 칸이 채워진 달이 없습니다",IF({old},IF({low}<0,{bad}&" 손익이 석 달 새 "&TEXT(-{low},"#,##0")&"만 원 줄었습니다","석 달 전보다 손익이 줄어든 지점은 없습니다"),{bad}&" 손익이 "&TEXT(MIN({t.col(1)}),"#,##0")&"만 원으로 가장 낮습니다"))',
           f'="세 지점 합계 손익은 "&TEXT(SUM({t.col(1)}),"#,##0")&"만 원"&IF({old},", 석 달 전보다 "&TEXT(SUM({t.col(3)}),"+#,##0;-#,##0;0")&"만 원입니다. ","입니다. ")&{bad}&IF(INDEX({t.col(4)},{at})="","의 이번 달 매출은 없습니다.","의 이번 달 손익률은 "&TEXT(INDEX({t.col(4)},{at}),"0.0%")&"입니다.")',
           f'=IF({m.notice}="","입력은 "&{m.label("m월")}&"까지 빠짐없이 들어왔습니다.",{m.notice})'])
s.lights(f"B{s.r - 2}")
total = lambda f, back=0: "(" + "+".join(m.now(g, f, back) for g in G) + ")"
vs = lambda f: [("지난달 대비", f"={total(f)}/{total(f, 1)}-1", UP_PCT)]
s.kpis([dict(label="매출", value="=" + total("매출"), fmt="#,##0", deltas=vs("매출")), dict(label="손익", value="=" + total(P), fmt="#,##0;-#,##0", deltas=vs(P)),
        dict(label="이용자(명)", value="=" + total("이용자"), fmt="#,##0", deltas=vs("이용자"))])
with s.beside():
    s.chart(m.cats(), [dict(name=g, ref=m.window(g, P)) for g in G], kind="line", focus=bad, title=f'="지점별 손익: 진한 선이 "&{bad}', note="만원", at=1, span=6, rows=12)
    s.top()
    s.chart(m.cats(), [dict(name=g, ref=m.window(g, "이용자")) for g in G], kind="line", focus=bad, title="지점별 이용자", note="명", at=7, span=6, rows=12)
s.section(f'={m.label("m월")}&" 지점별 실적"', "만원 · 바탕색이 손볼 지점")
s.table([Col("지점", 2, strong=True), Col("매출", 1, "#,##0"), Col("지난달 대비", 1, UP_PCT, kind="delta"), Col("이용자", 1, "#,##0"), Col("1인당 매출(원)", 2, "#,##0"), Col("비용", 1, "#,##0"), Col("손익", 1, "#,##0;-#,##0", strong=True), Col("석 달 변화", 1, "+#,##0;-#,##0;0", kind="delta"), Col("손익률", 1, PCT), Col("상태", 1, kind="status")],
        [[g, "=" + m.now(g, "매출"), f"=D{{r}}/{m.now(g, '매출', 1)}-1", "=" + m.now(g, "이용자"), '=IFERROR(D{r}*10000/F{r},"–")', "=D{r}-J{r}", "=" + m.now(g, P), f'=IF({t.cell(k, 3)}="","–",{t.cell(k, 3)})', '=IFERROR(J{r}/D{r},"–")', '=IF(J{r}<0,"● 위험",IF(K{r}<-50,"● 주의","● 정상"))'] for k, g in enumerate(G)],
        total=["합계", "=SUM(D{f}:D{l})", f"=D{{r}}/{total('매출', 1)}-1", "=SUM(F{f}:F{l})", '=IFERROR(D{r}*10000/F{r},"–")', "=SUM(I{f}:I{l})", "=SUM(J{f}:J{l})", '=IF(COUNT(K{f}:K{l})=0,"–",SUM(K{f}:K{l}))', '=IFERROR(J{r}/D{r},"–")', None], highlight=f"$B{{r}}={bad}")
s.notes(["모든 지점의 매출·이용자·인건비·기타 비용을 채운 달까지만 반영합니다. 임차료는 비워 두면 앞 달 금액을 씁니다.", "위험 = 이번 달 적자, 주의 = 석 달 새 손익이 50만 원 넘게 감소. 손익은 부가세와 대표자 급여를 빼기 전입니다."])

bk.save(sys.argv[1])
