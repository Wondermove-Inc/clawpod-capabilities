"""임원용 대시보드: 원본 데이터 한 시트에서 요약·매장별·채널 추이까지 전부 수식으로 이어진 월례 보고 (theme: board).

    python3 sample_dashboard.py out.xlsx
기준월과 상권을 고르면 모든 숫자·문장·차트가 바뀐다. 데이터 표 아래에 행을 붙이면 새 달과 새 매장까지 반영된다.
가상의 회사와 숫자.
"""
import datetime as dt, random, sys
from xlkit import *

# ── 가상 원본 데이터: 2025-01 ~ 2026-09, 매장 12곳 × 채널 3개 ─────────────────────────────────────────────
random.seed(7)
STORES = [("여의도점", "오피스", 92, 1.10), ("판교점", "오피스", 84, 1.13), ("을지로점", "오피스", 71, 1.02), ("연남점", "관광", 78, 1.16),
          ("해운대점", "관광", 88, 1.07), ("전주한옥점", "관광", 57, 1.12), ("강남역점", "역세권", 95, 1.01), ("수원역점", "역세권", 66, 1.05),
          ("대전역점", "역세권", 61, 0.94), ("목동점", "주거", 63, 1.08), ("동탄점", "주거", 58, 1.21), ("송도점", "주거", 54, 0.97)]
SEASON = [.95, .92, 1.0, 1.03, 1.06, .99, .96, .97, 1.04, 1.07, 1.02, 1.12]
rows = []
for m in range(21):
    y, mo = 2025 + m // 12, m % 12 + 1
    for name, area, base, growth in STORES:
        total = base * 1e6 * SEASON[mo - 1] * growth ** (m / 12) * random.uniform(.97, 1.03)
        deliv = .20 + .005 * m + random.uniform(-.015, .015)
        for ch, share, ticket, var in (("매장", .80 - deliv, 11800, .345), ("포장", .20, 8900, .33), ("배달", deliv, 19600, .47)):
            sales = round(total * share, -3)
            fixed = round(base * 1e6 * .49 * 1.03 ** (m / 12) * share, -3)
            rows.append([dt.date(y, mo, 1), name, area, ch, round(sales / ticket / random.uniform(.98, 1.02)), sales, round(sales * var, -3), fixed])

bk = Book("board", "2026년 매장 실적 보고", org="온아침베이커리 경영기획팀")
s = bk.sheet("요약", one_page=True, colw=14)
st = bk.sheet("매장별", one_page=True, colw=14)
ch = bk.sheet("채널·추이", one_page=True, colw=14)
tg = bk.sheet("목표", cols=6, colw=[16, 12, 18, 18, 14, 14], landscape=False)
raw = bk.data("데이터", "실적", [Col("월", fmt=MONTH), "매장", "상권", "채널", Col("주문건수", fmt="#,##0"), Col("매출", fmt=WON), Col("변동비", fmt=WON), Col("고정비", fmt=WON)],
        rows, title="원본 데이터", note="매장 POS 월 마감 자료(부가세 제외, 원).")
c = bk.calc()

# ── 목표: 사람이 고치는 유일한 숫자 ───────────────────────────────────────────────────────────────────────
tg.title("2026년 월 목표", meta="2025-12-18 사업계획 확정본")
tg.legend()
goal = {n: round(b * g * 1.045, 0) * 1e6 for n, _, b, g in STORES}
t = tg.table([Col("매장", 2), Col("상권"), Col("월 매출 목표(원)", 1, WON, style="K 입력"), Col("연 환산(백만원)", 1, MILLION)],
             [[n, a, goal[n], "=E{r}*12"] for n, a, *_ in STORES], total=["합계", None, "=SUM(E{f}:E{l})", "=SUM(F{f}:F{l})"])
T = {k: f"목표!${col}${t.first}:${col}${t.last + 40}" for k, col in (("매장", "B"), ("상권", "D"), ("목표", "E"))}
rate = tg.table([Col("지표", 3), Col("목표", 1, PCT, style="K 입력"), Col("근거", 2)],
                [["영업이익률", .17, "사업계획"], ["배달 매출 비중 상한", .28, "수수료 부담 기준"], ["객단가 전년 대비", .03, "사업계획"]])
G = [rate.cell(i, 1) for i in range(3)]

# ── 계산: 기준월까지 12개월 ─────────────────────────────────────────────────────────────────────────────
F = lambda col, month="B{r}", extra="": f"SUMIFS(실적_{col},실적_월,{month},실적_상권,상권조건{extra})"
c.put(c.r, 1, "상권 조건"), c.put(c.r, 2, '=IF(상권="전체","*",상권)')
bk.name_ref("상권조건", c.addr(c.r, 2)); c.r += 2
goal_sum = f"SUMIFS({T['목표']},{T['상권']},상권조건)"
m = c.table([Col("월", fmt=MONTH), "표시", *[Col(h, fmt=WON) for h in ("매출", "월 목표", "변동비", "고정비", "주문", "매장", "포장", "배달", "전년 매출")], Col("이익률", fmt=PCT)],
            [[f"=EDATE(기준월,{i - 11})", '=TEXT(B{r},"yy.m")', "=" + F("매출"), "=" + goal_sum, "=" + F("변동비"), "=" + F("고정비"), "=" + F("주문건수"),
              *["=" + F("매출", extra=f',실적_채널,"{k}"') for k in ("매장", "포장", "배달")], "=" + F("매출", "EDATE(B{r},-12)"), "=IF(D{r}=0,0,(D{r}-F{r}-G{r})/D{r})"] for i in range(12)])
now = lambda i: m.cell(11, i)
py = c.table(["전년 같은 달", Col("매출", fmt=WON), Col("비용", fmt=WON), Col("주문", fmt=WON), Col("배달", fmt=WON)],
             [["=EDATE(기준월,-12)", "=" + F("매출"), "=" + F("변동비") + "+" + F("고정비"), "=" + F("주문건수"), "=" + F("매출", extra=',실적_채널,"배달"')]])
p = lambda i: py.cell(0, i)
c.ws[f"B{py.first}"].number_format = MONTH
mon = c.table([Col("선택 가능한 월", fmt='yyyy"년" m"월"')], [["=MIN(실적_월)" if i == 0 else f'=IF(B{{p}}="","",IF(EDATE(B{{p}},1)>MAX(실적_월),"",EDATE(B{{p}},1)))'.replace("{p}", str(c.r + i))] for i in range(36)])

rank = bk.ranking("실적_매장", 'IF(COUNTIFS(실적_매장,{k},실적_상권,상권조건)=0,"",SUMIFS(실적_매출,실적_매장,{k},실적_월,기준월))', top=12)

hit = c.table(["매장", Col("달성률", fmt=PCT)], [["=" + n, f'=IFERROR({v}/SUMIFS({T["목표"]},{T["매장"]},B{{r}}),"")'] for n, v in zip(rank.names, rank.values)])
weak = f"INDEX({hit.col(0)},MATCH(MIN({hit.col(1)}),{hit.col(1)},0))"  # 강조색은 1위가 아니라 도와야 할 매장에

# ── 1. 요약 ─────────────────────────────────────────────────────────────────────────────────────────────
s.title("9월 매장 실적 보고", sub="직영점 전체 · 매장·포장·배달 합산 · 부가세 제외", meta="온아침베이커리 경영기획팀")
s.ws["B2"] = '=TEXT(기준월,"yyyy년 m월")&" 매장 실적 보고"'
r = s.r
s.select("기준월", mon.col(0), "=MAX(실적_월)", "기준월", at=1, span=2, r=r)
s.ws["C%d" % r].number_format = 'yyyy"년" m"월"'
s.select("상권", ["전체", "오피스", "관광", "역세권", "주거"], "전체", "상권", at=5, span=2, r=r)
s.put(r, 9, f'=IF({raw.overflow}>0,{raw.warning},"노란 칸을 바꾸면 전체가 다시 계산됩니다")', "K 주석", span=4, h="right")
s.r += 1
s.space(8)
gap, profit = f"({now(2)}/{now(3)}-1)", now(11)
s.message([
    f'=IF(상권="전체","전체",상권&" 상권")&" 매출 "&TEXT({now(2)}/10^8,"0.00")&"억 원, 목표를 "&TEXT(ABS({gap}),"0.0%")&IF({gap}>=0," 넘겼습니다"," 밑돌았습니다")',
    f'="영업이익률은 "&TEXT({profit},"0.0%")&"로 목표보다 "&TEXT(ABS({profit}-{G[0]})*100,"0.0")&"%p "&IF({profit}>={G[0]},"높고","낮고")&", 배달 비중은 "&TEXT({now(9)}/{now(2)},"0.0%")&"로 상한 "&TEXT({G[1]},"0%")&IF({now(9)}/{now(2)}>{G[1]},"를 넘었습니다. 수수료 부담을 줄일 자사 앱 전환이 과제입니다."," 안에 있습니다.")'])
pm = f"({p(1)}-{p(2)})/{p(1)}"
s.kpis([
    dict(label="매출", value="=" + now(2), fmt=EOK, spark=m.col(2), deltas=[("목표 대비", "=" + gap, UP_PCT), ("전년 같은 달", f"={now(2)}/{p(1)}-1", UP_PCT)]),
    dict(label="영업이익률", value="=" + profit, fmt=PCT, spark=m.col(11), deltas=[("목표 대비", f"={profit}-{G[0]}", UP_PP), ("전년 같은 달", f"={profit}-{pm}", UP_PP)]),
    dict(label="객단가", value=f"={now(2)}/{now(6)}", fmt='#,##0"원"', deltas=[("목표 대비", f"={now(2)}/{now(6)}/({p(1)}/{p(3)}*(1+{G[2]}))-1", UP_PCT), ("전년 같은 달", f"={now(2)}/{now(6)}/({p(1)}/{p(3)})-1", UP_PCT)]),
    dict(label="배달 매출 비중", value=f"={now(9)}/{now(2)}", fmt=PCT, good="down", spark=m.col(9), deltas=[("상한 대비", f"={now(9)}/{now(2)}-{G[1]}", UP_PP), ("전년 같은 달", f"={now(9)}/{now(2)}-{p(4)}/{p(1)}", UP_PP)])])
with s.beside():
    s.chart(m.col(1), [dict(name="매출", ref=m.col(2)), dict(name="월 목표", ref=m.col(3), role="target", type="line")], focus=-1,
            title=f'="최근 12개월 중 월 목표(가로선)를 넘긴 달은 "&SUMPRODUCT(--({m.col(2)}>={m.col(3)}))&"번"', note="백만원", at=1, span=7, rows=11, fmt="#,##0,,", legend=False)
    s.top()
    s.chart(rank.names, [dict(name="매출", ref=rank.values)], focus="{cat}=" + weak, title=f'="목표에 가장 못 미친 매장: "&{weak}', note="백만원", at=8, span=5, rows=11, kind="bar", fmt="#,##0,,", gap=35)
AREAS = ["오피스", "관광", "역세권", "주거"]
A = lambda col, mo="기준월": f'SUMIFS(실적_{col},실적_월,{mo},실적_상권,$B{{r}})'
s.section('="목표를 못 채운 상권은 "&COUNTIF(H{a}:H{b},"<1")&"곳, 전년보다 줄어든 상권은 "&COUNTIF(I{a}:I{b},"<0")&"곳"'.replace("{a}", str(s.r + 2)).replace("{b}", str(s.r + 5)), "백만원 · 선택한 상권과 관계없이 전체 표시")
s.table([Col("상권", 2), Col("매출", 1, MILLION, strong=True), Col("비중", 2, PCT0, bar=True), Col("월 목표", 1, MILLION), Col("달성률", 1, PCT), Col("전년 대비", 1, UP_PCT, kind="delta"), Col("영업이익", 1, MILLION), Col("이익률", 1, PCT), Col("상태", 2, kind="status")],
        [[a, "=" + A("매출"), "=D{r}/SUMIFS(실적_매출,실적_월,기준월)", f"=SUMIFS({T['목표']},{T['상권']},$B{{r}})", "=D{r}/G{r}", "=D{r}/" + A("매출", "EDATE(기준월,-12)") + "-1",
          "=" + A("매출") + "-" + A("변동비") + "-" + A("고정비"), "=IF(D{r}=0,0,J{r}/D{r})", status("H{r}")] for a in AREAS],
        total=["합계", "=SUM(D{f}:D{l})", "=SUM(E{f}:E{l})", "=SUM(G{f}:G{l})", "=D{r}/G{r}", "=D{r}/SUMIFS(실적_매출,실적_월,EDATE(기준월,-12))-1", "=SUM(J{f}:J{l})", "=J{r}/D{r}", status("H{r}")])
s.notes(["달성 = 목표의 100% 이상, 주의 = 95% 이상, 미달 = 95% 미만. 영업이익은 매출에서 변동비(재료·수수료)와 고정비(인건비·임차료)를 뺀 값이며 본사 비용은 넣지 않았습니다."])

# ── 2. 매장별 ───────────────────────────────────────────────────────────────────────────────────────────
S = lambda col, mo="기준월", k="$C{r}": f"SUMIFS(실적_{col},실적_매장,{k},실적_월,{mo})"
hist = c.table(["매장", *[Col(f"{i}월", fmt=WON) for i in range(12)]], [["=" + n, *[f'={S("매출", f"$B${m.first + i}", "$B{r}")}' for i in range(12)]] for n in rank.names])
st.title("매장별 실적", sub='=TEXT(기준월,"yyyy년 m월")&" · 매출이 큰 순서 · 상권: "&상권', meta="단위: 백만원")
st.message([f'="목표를 채운 매장은 "&COUNTIF(H{{a}}:H{{b}},">=1")&"곳, 95%에 못 미친 매장은 "&COUNTIF(H{{a}}:H{{b}},"<0.95")&"곳입니다"'.replace("{a}", str(st.r + 5)).replace("{b}", str(st.r + 16)),
            "달성률과 이익률이 함께 낮은 매장부터 점장 면담과 인력 배치 조정을 검토합니다."])
blank = lambda x: f'=IF($C{{r}}="","",{x})'
tb = st.table([Col("순위", align="center"), Col("매장", 2, strong=True), Col("상권"), Col("매출", 1, MILLION, strong=True), Col("월 목표", 1, MILLION), Col("달성률", 1, PCT), Col("전년 대비", 1, UP_PCT, kind="delta"),
               Col("이익률", 1, PCT), Col("배달 비중", 1, PCT), Col("추이"), Col("상태", 1, kind="status")],
              [[i + 1, "=" + n, blank("INDEX(실적_상권,MATCH($C{r},실적_매장,0))"), blank(S("매출")), blank(f"SUMIFS({T['목표']},{T['매장']},$C{{r}})"), '=IF(N(G{r})=0,"",F{r}/G{r})',
                f'=IFERROR(F{{r}}/{S("매출", "EDATE(기준월,-12)")}-1,"")', f'=IFERROR((F{{r}}-{S("변동비")}-{S("고정비")})/F{{r}},"")', f'=IFERROR({S("매출")[:-1]},실적_채널,"배달")/F{{r}},"")', None,
                '=IF(H{r}="","목표 없음",IF(H{r}>=1,"● 달성",IF(H{r}>=0.95,"● 주의","● 미달")))'] for i, n in enumerate(rank.names)],
              total=[None, "합계(그 외 포함)", None, "=" + now(2), "=" + now(3), "=F{r}/G{r}", f"=F{{r}}/{p(1)}-1", "=" + now(11), f"={now(9)}/{now(2)}", None, status("H{r}")], row_h=24)
for i in range(12):
    st.spark(tb.first + i, 11, hist.cell(i, 1) + ":" + hist.cell(i, 12, False))
st.notes(["순위표는 매출 상위 12곳입니다. 데이터에 새 매장이 생기면 순위에 들어오고, 12곳을 넘으면 나머지는 합계에만 포함됩니다.", "새 매장의 목표는 '목표' 시트 표 아래 빈 줄에 추가합니다."])

vr = lambda k: f'(SUMIFS(실적_변동비,실적_월,기준월,실적_채널,"{k}")/SUMIFS(실적_매출,실적_월,기준월,실적_채널,"{k}"))'

# ── 3. 채널·추이 ────────────────────────────────────────────────────────────────────────────────────────
ch.title("채널 구성과 월별 추이", sub='=TEXT(EDATE(기준월,-11),"yyyy년 m월")&" ~ "&TEXT(기준월,"yyyy년 m월")&" · 상권: "&상권', meta="단위: 백만원")
ch.message([f'=IFERROR("배달 비중은 1년 사이 "&TEXT({m.cell(0, 9)}/{m.cell(0, 2)},"0.0%")&"에서 "&TEXT({now(9)}/{now(2)},"0.0%")&"로 바뀌었습니다","1년 전 자료가 없어 채널 변화를 견줄 수 없습니다")',
            f'="배달은 수수료 때문에 변동비율이 "&TEXT({vr("배달")},"0%")&"로 매장 판매 "&TEXT({vr("매장")},"0%")&"보다 높습니다. 같은 매출이라도 이익이 덜 남습니다."'])
with ch.beside():
    ch.chart(m.col(1), [dict(name=k, ref=m.col(i), color=col) for k, i, col in (("매장", 7, "9AA7B8"), ("포장", 8, "D3DAE3"), ("배달", 9, bk.t["accent"]))], title="채널별 매출: 파란색이 배달", note="백만원", at=1, span=7, rows=13, kind="stacked", fmt="#,##0,,", labels="all")
    ch.top()
    ch.chart(m.col(1), [dict(name="영업이익률", ref=m.col(11), role="focus", type="line", labels="all", fmt="0.0%")], title=f'="영업이익률 "&TEXT({m.cell(0, 11)},"0.0%")&" → "&TEXT({now(11)},"0.0%")', note="%", at=8, span=5, rows=13, kind="line", fmt="0.0%", ymin=0, value_axis=False)
ch.section("월별 상세", "백만원")
ch.table([Col("월", 1, MONTH, align="left"), *[Col(h, 1, MILLION) for h in ("매출", "월 목표")], Col("달성률", 1, PCT), *[Col(h, 1, MILLION) for h in ("매장", "포장", "배달")], Col("배달 비중", 1, PCT), Col("변동비", 1, MILLION), Col("고정비", 1, MILLION), Col("영업이익", 1, MILLION, strong=True), Col("이익률", 1, PCT)],
         [["=" + m.cell(i, 0), "=" + m.cell(i, 2), "=" + m.cell(i, 3), "=IF(D{r}=0,0,C{r}/D{r})", *["=" + m.cell(i, k) for k in (7, 8, 9)], "=IF(C{r}=0,0,H{r}/C{r})", "=" + m.cell(i, 4), "=" + m.cell(i, 5), "=C{r}-J{r}-K{r}", "=IF(C{r}=0,0,L{r}/C{r})"] for i in range(12)],
         total=["12개월", "=SUM(C{f}:C{l})", "=SUM(D{f}:D{l})", "=C{r}/D{r}", *[f"=SUM({x}{{f}}:{x}{{l}})" for x in "FGH"], "=H{r}/C{r}", *[f"=SUM({x}{{f}}:{x}{{l}})" for x in "JKL"], "=L{r}/C{r}"], row_h=19, highlight=[11])
ch.notes(["2025년 달에도 2026년 월 목표를 그대로 견주었습니다(2025년 목표 자료 없음)."])

bk.save(sys.argv[1])
