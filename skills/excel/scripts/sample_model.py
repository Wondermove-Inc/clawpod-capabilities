"""시나리오 손익·투자 모델: 보수·기준·낙관을 나란히 계산하고, 요약에서 하나를 골라 본다 (theme: ledger).

    python3 sample_model.py out.xlsx
구조: 요약(결론) ← 5개년 손익(선택한 시나리오) ← 모델(세 시나리오 동시 계산) ← 가정(파란 글자만 고친다).
가상의 회사와 숫자.
"""
import sys
from xlkit import *

SC = ["보수", "기준", "낙관"]
YEARS = [2026 + i for i in range(6)]  # 2026 = 투자 준비(0년차)
bk = Book("ledger", "공유주방 신사업 5개년 손익 모델", org="한들푸드 신사업추진단")
s = bk.sheet("요약", one_page=True, colw=14)
pl = bk.sheet("5개년 손익", one_page=True, colw=13)
a = bk.sheet("가정", cols=11, colw=[14, 14, 12, 14, 14, 14, 14, 13, 13, 13, 13])
m = bk.sheet("모델", cols=10, colw=[14, 12, *[15] * 6, 18, 2])

# ── 가정 ────────────────────────────────────────────────────────────────────────────────────────────────
a.title("주요 가정", sub="파란 글자만 고치면 모델·손익·요약이 모두 다시 계산됩니다", meta="2026-11-20 신사업추진단")
a.legend(model=True)
a.put(a.r, 1, "선택한 시나리오", "K 구역", span=2)
a.put(a.r, 4, '="요약 시트에서 고른 안: "&시나리오', span=3)
a.put(a.r, 7, f'=MATCH(시나리오,{{"{SC[0]}","{SC[1]}","{SC[2]}"}},0)', "K 숫자", bold=True)
a.put(a.r, 8, "← 1 보수, 2 기준, 3 낙관", "K 주석", span=4, indent=1)
bk.name_ref("시나리오번호", a.addr(a.r, 7))
a.r += 1
a.space(8)
N1, W = "#,##0", WON
A = {}


def assume(title, items):
    a.section(title)
    t = a.table([Col("항목", 2), Col("단위", align="center"), *[Col(x, style="K 입력", align="right") for x in SC], Col("적용", strong=True, align="right"), Col("근거", 4)],
                [[lab, unit, *vals, "=INDEX(E{r}:G{r},시나리오번호)", why] for _, lab, unit, vals, why, _ in items])
    for i, (key, _, _, _, _, fmt) in enumerate(items):
        for c in range(4):
            a.ws[t.cell(i, 2 + c, False).replace("$", "")].number_format = fmt
        A[key] = [t.cell(i, 2 + k) for k in range(3)]


assume("지점 확장 (연말 누적 지점 수)", [(f"n{y}", f"{y}년 말", "곳", v, w, N1) for y, v, w in (
    (2027, (3, 4, 5), "입지 계약 진행 4건 기준"), (2028, (5, 8, 11), "연 4곳 개설 역량(시공사 2곳)"), (2029, (7, 12, 16), "수도권 배달 밀집 상권 38곳 중"), (2030, (8, 14, 19), "광역시 진출 시작"), (2031, (8, 15, 21), "광역시 확대"))])
assume("매출", [("room", "지점당 주방 수", "실", (28, 28, 28), "표준 평면(전용 420㎡)", N1), ("fee", "주방당 월 이용료", "원", (1_950_000, 2_100_000, 2_200_000), "경쟁사 5곳 공시 요금 평균 208만 원", W),
                ("feeup", "이용료 인상률", "연", (.02, .03, .03), "최근 3년 상가 임대료 상승률 2.8%", PCT), ("occ", "성숙 지점 가동률", "%", (.75, .82, .88), "시범 지점 10개월 차 81%", PCT0),
                ("ramp", "첫해 지점 가동 수준", "%", (.45, .55, .65), "시범 지점 첫 6개월 평균", PCT0), ("open", "새 지점의 첫해 운영 기간", "년", (.5, .5, .5), "개점이 1년에 고르게 퍼진다고 봄", NUM1), ("side", "부가 수익(물류·광고)", "이용료 대비", (.08, .12, .15), "제휴 물류사 협의안", PCT0)])
a.page_break()
assume("비용과 투자", [("rent", "지점당 월 임차료", "원", (16_500_000, 16_000_000, 16_000_000), "계약 진행 4건 평균 1,590만 원", W), ("pay", "지점당 월 인건비", "원", (8_300_000, 8_000_000, 8_000_000), "운영 2명 상주", W),
                ("costup", "임차료·인건비 상승률", "연", (.035, .03, .03), "최저임금·임대차 협의", PCT), ("util", "수도광열·관리비", "매출 대비", (.13, .12, .115), "시범 지점 실적 12.1%", PCT),
                ("hq", "본사 고정비", "원/년", (500_000_000,) * 3, "인력 6명과 시스템", W), ("hqn", "지점당 본사 지원비", "원/년", (40_000_000,) * 3, "지점 관리·마케팅", W), ("prep", "준비 연도 본사비 비율", "%", (.5, .5, .5), "2026년 하반기부터 인력 투입", PCT0),
                ("capex", "지점당 초기 투자", "원", (560_000_000, 520_000_000, 500_000_000), "시공 견적 2곳 평균", W), ("life", "내용연수", "년", (6, 6, 6), "세법상 시설장치 범위", N1),
                ("tax", "법인세율", "%", (.209,) * 3, "지방소득세 포함", PCT), ("wacc", "할인율", "%", (.11, .10, .10), "재무팀 신사업 기준", PCT), ("exit", "잔존가치 배수", "EBITDA 배", (3, 4, 5), "외식 플랫폼 거래 사례 하단", NUM1)])

# ── 모델: 같은 수식을 시나리오마다 한 블록씩 ─────────────────────────────────────────────────────────────
LINES = [("지점 수(연말)", N1), ("환산 운영 지점", NUM1), ("이용료 매출", W), ("부가 수익", W), ("매출", W), ("임차료", W), ("인건비", W), ("수도광열·관리비", W), ("본사비", W), ("EBITDA", W), ("감가상각비", W), ("영업이익", W),
         ("법인세", W), ("초기 투자", W), ("잉여현금흐름", W), ("누적 현금흐름", W), ("잔존가치 포함 현금흐름", W)]
IDX = {n: i for i, (n, _) in enumerate(LINES)}
m.title("시나리오별 계산", sub="세 블록의 수식은 똑같고 가정 열만 다릅니다", meta="단위: 원")
M, RES = [], []
for k, name in enumerate(SC):
    g = lambda key: A[key][k]
    m.section(f"{name} 시나리오")
    f = m.r + 1  # first body row
    R = lambda n, c: f"{c}{f + IDX[n]}"
    rows = [[n] for n, _ in LINES]
    for j, y in enumerate(YEARS):
        c, p = L(4 + j), L(3 + j)
        if j == 0:  # 준비 연도: 본사비 절반만
            v = [0, 0, 0, 0, 0, 0, 0, 0, f"={g('hq')}*{g('prep')}", f"=-{R('본사비', c)}", 0, f"={R('EBITDA', c)}", 0, 0, f"={R('EBITDA', c)}", f"={R('잉여현금흐름', c)}", f"={R('잉여현금흐름', c)}"]
        else:
            prev, new, up = R("지점 수(연말)", p), f"({R('지점 수(연말)', c)}-{R('지점 수(연말)', p)})", f"^({c}${f - 1}-2027)"
            v = [f"={g(f'n{y}')}", f"={prev}+{new}*{g('open')}",
                 f"={g('room')}*{g('fee')}*(1+{g('feeup')}){up}*12*{g('occ')}*({prev}+{new}*{g('open')}*{g('ramp')})", f"={R('이용료 매출', c)}*{g('side')}", f"={R('이용료 매출', c)}+{R('부가 수익', c)}",
                 *[f"={g(x)}*12*(1+{g('costup')}){up}*{R('환산 운영 지점', c)}" for x in ("rent", "pay")], f"={R('매출', c)}*{g('util')}", f"={g('hq')}+{g('hqn')}*{R('환산 운영 지점', c)}",
                 f"={R('매출', c)}-SUM({R('임차료', c)}:{R('본사비', c)})", f"=SUM($D{f + IDX['초기 투자']}:{R('초기 투자', c)})/{g('life')}", f"={R('EBITDA', c)}-{R('감가상각비', c)}",
                 f"=MAX(0,{R('영업이익', c)})*{g('tax')}", f"={new}*{g('capex')}", f"={R('EBITDA', c)}-{R('법인세', c)}-{R('초기 투자', c)}",
                 f"={R('누적 현금흐름', p)}+{R('잉여현금흐름', c)}", f"={R('잉여현금흐름', c)}" + (f"+{R('EBITDA', c)}*{g('exit')}" if j == 5 else "")]
        for r, x in zip(rows, v):
            r.append(x)
    for r, (n, fm) in zip(rows, LINES):
        r.append(None if n in ("지점 수(연말)", "환산 운영 지점", "누적 현금흐름") else f"=SUM(D{{r}}:I{{r}})")
    t = m.table([Col("항목", 2), *[Col(str(y), fmt=WON) for y in YEARS], Col("합계", fmt=WON)], rows, sub_rows=(4, 9, 11, 14), row_h=19)
    for j, y in enumerate(YEARS):  # 연도는 계산에 쓰므로 숫자로 둔다
        x = m.ws.cell(t.first - 1, 4 + j, y)
        x.number_format = "0"
    for i in (0, 1):
        for j in range(6):
            m.ws.cell(t.first + i, 4 + j).number_format = LINES[i][1]
    M.append(t)
    cf = f"{t.cell(16, 1)}:{t.cell(16, 6, False)}"
    cum = f"{t.cell(15, 1)}:{t.cell(15, 6, False)}"
    e = lambda n, j: t.cell(IDX[n], j)
    x = m.table([Col("투자 지표", 2), *[Col(h, align="right") for h in ("순현재가치", "내부수익률", "현금 회수 시점", "최대 자금 소요", "2031 이익률")]],
                [["잔존가치 포함", f"={e('잔존가치 포함 현금흐름', 1)}+NPV({g('wacc')},{e('잔존가치 포함 현금흐름', 2)}:{t.cell(16, 6, False)})", f'=IFERROR(IRR({cf}),IFERROR(IRR({cf},-0.3),"산출 불가"))',
                  f'=IF({t.cell(15, 6)}<0,"5년 내 미회수",INDEX({t.cell(-1, 1)}:{t.cell(-1, 6, False)},MATCH(TRUE,INDEX({cum}>=0,0),0))&"년")', f"=-MIN({cum})", f"={e('영업이익', 6)}/{e('매출', 6)}"]])
    for i, fm in enumerate((WON, PCT, "General", WON, PCT)):
        c = m.ws[x.cell(0, i + 1, False).replace("$", "")]
        c.number_format, c.alignment = fm, Alignment(horizontal="right", vertical="center")
    RES.append(x)
    if k < 2:
        m.page_break()
pick = lambda line, j: f"CHOOSE(시나리오번호,{','.join(M[k].cell(IDX[line], j) for k in range(3))})"
res = lambda i: f"CHOOSE(시나리오번호,{','.join(RES[k].cell(0, i) for k in range(3))})"

# ── 5개년 손익 (선택한 시나리오) ─────────────────────────────────────────────────────────────────────────
pl.title("5개년 손익계산서", sub='="선택한 시나리오: "&시나리오', meta="단위: 백만원")
show = [("지점 수(연말, 곳)", "지점 수(연말)"), ("매출", "매출"), ("이용료 매출", "이용료 매출"), ("부가 수익", "부가 수익"), ("영업비용", None), ("임차료", "임차료"), ("인건비", "인건비"), ("수도광열·관리비", "수도광열·관리비"), ("본사비", "본사비"),
        ("EBITDA", "EBITDA"), ("감가상각비", "감가상각비"), ("영업이익", "영업이익"), ("영업이익률", None), ("잉여현금흐름", "잉여현금흐름"), ("누적 현금흐름", "누적 현금흐름")]
f0 = pl.r + 1
rows = []
for i, (lab, src) in enumerate(show):
    r = [lab]
    for j in range(1, 7):
        c = L(5 + j)
        r.append(f"={pick(src, j)}" if src else f"=SUM({c}{f0 + 5}:{c}{f0 + 8})" if lab == "영업비용" else f'=IF({c}{f0 + 1}=0,"-",{c}{f0 + 11}/{c}{f0 + 1})')
    r.append({"지점 수(연말, 곳)": None, "누적 현금흐름": None, "영업이익률": f"=L{f0 + 11}/L{f0 + 1}"}.get(lab, "=SUM(F{r}:K{r})"))
    rows.append(r)
MM = "#,##0,,_);(#,##0,,);-_)"
P = pl.table([Col("구분", 4), *[Col(f"{y}년", fmt=MM) for y in YEARS], Col("합계", 2, MM, strong=True)], rows, sub_rows=(1, 9, 11), indent_rows=(2, 3, 5, 6, 7, 8), row_h=22)
for j in range(5, 13):
    pl.ws.cell(f0, j).number_format, pl.ws.cell(f0 + 12, j).number_format = N1, "0.0%_);(0.0%);-_)"
pl.notes(["괄호는 음수입니다. 2026년은 준비 기간이라 본사비 일부만 반영했고, 새로 여는 지점은 첫해에 반년만 운영한다고 보았습니다('가정' 시트에서 바꿉니다).", "금융비용과 보증금은 넣지 않았습니다. 확정되면 '가정'에 행을 추가해 반영해야 합니다."])

# ── 요약 ────────────────────────────────────────────────────────────────────────────────────────────────
s.title("공유주방 신사업 5개년 손익 전망", sub="2027~2031년 · 지점 임대형 · 세금 반영, 금융비용 제외", meta="한들푸드 신사업추진단 · 2026-11-20")
r = s.r
s.select("시나리오", SC, "기준", "시나리오", r=r)
s.put(r, 4, '="지금 보는 값: "&시나리오&" · 세 안은 아래 표에서 비교합니다"', "K 주석", span=9, h="right")
s.r += 1
s.space(8)
s.message([f'=시나리오&"안의 순현재가치(잔존가치 포함)는 "&TEXT({res(1)}/10^8,"#,##0.0")&"억 원, 누적 현금은 "&IF(ISNUMBER(SEARCH("미회수",{res(3)})),"5년 안에 회수되지 않습니다",{res(3)}&"에 플러스로 돌아섭니다")',
           f'="가장 깊은 자금 소요는 "&TEXT({res(4)}/10^8,"#,##0.0")&"억 원입니다. 보수안에서는 "&TEXT({RES[0].cell(0, 4)}/10^8,"#,##0.0")&"억 원이므로 조달 한도는 보수안에 맞추는 것이 안전합니다."'])
s.kpis([dict(label="순현재가치(잔존가치 포함)", value=f"={res(1)}/10^8", fmt='#,##0.0"억"', deltas=[("기준안 대비(억)", f"=({res(1)}-{RES[1].cell(0, 1)})/10^8", '"▲ "#,##0.0;"▼ "#,##0.0;"같음"')]),
        dict(label="내부수익률", value=f"={res(2)}", fmt=PCT, deltas=[("할인율 대비", f"={res(2)}-CHOOSE(시나리오번호,{','.join(A['wacc'])})", UP_PP)]),
        dict(label="2031년 매출", value=f"={pick('매출', 6)}/10^8", fmt='#,##0.0"억"', deltas=[("기준안 대비", f"={pick('매출', 6)}/{M[1].cell(IDX['매출'], 6)}-1", '"▲ "0.0%;"▼ "0.0%;"같음"')]),
        dict(label="최대 자금 소요", value=f"={res(4)}/10^8", fmt='#,##0.0"억"', good="down", deltas=[("기준안 대비(억)", f"=({res(4)}-{RES[1].cell(0, 4)})/10^8", '"▲ "#,##0.0;"▼ "#,##0.0;"같음"')])])
yrs = [f"{y}" for y in YEARS]
with s.beside():
    s.chart(yrs, [dict(name="매출", ref=[P.cell(1, j) for j in range(1, 7)], role="mute", labels="all"), dict(name="EBITDA", ref=[P.cell(9, j) for j in range(1, 7)], role="focus")],
            title=f'="매출은 2031년 "&TEXT({pick("매출", 6)}/10^8,"#,##0")&"억 원, EBITDA는 "&TEXT({pick("EBITDA", 6)}/10^8,"#,##0")&"억 원"', note="백만원", at=1, span=6, rows=11, fmt="#,##0,,")
    s.top()
    s.chart(yrs, [dict(name="누적 현금흐름", ref=[P.cell(14, j) for j in range(1, 7)])], focus="min", title=f'="누적 현금은 "&(MATCH(MIN({P.cell(14, 1)}:{P.cell(14, 6, False)}),{P.cell(14, 1)}:{P.cell(14, 6, False)},0)+2025)&"년에 가장 깊습니다"', note="백만원", at=7, span=6, rows=11, fmt="#,##0,,")
s.section(f'="순현재가치는 보수 "&TEXT({RES[0].cell(0, 1)}/10^8,"#,##0")&"억, 기준 "&TEXT({RES[1].cell(0, 1)}/10^8,"#,##0")&"억, 낙관 "&TEXT({RES[2].cell(0, 1)}/10^8,"#,##0")&"억: 확장 속도와 가동률이 가릅니다"', "억 원 · 선택한 안은 바탕색으로 표시")
s.table([Col("시나리오", 2, strong=True), Col("2031년 지점", 1, '#,##0"곳"'), Col("2031년 매출", 1, "#,##0.0"), Col("2031 영업이익률", 2, PCT), Col("순현재가치", 2, "#,##0.0;(#,##0.0);-", strong=True), Col("내부수익률", 1, PCT), Col("최대 자금 소요", 2, "#,##0.0"), Col("현금 회수", 1, align="right")],
        [[n, f"={M[k].cell(0, 6)}", f"={M[k].cell(4, 6)}/10^8", f"={RES[k].cell(0, 5)}", f"={RES[k].cell(0, 1)}/10^8", f"={RES[k].cell(0, 2)}", f"={RES[k].cell(0, 4)}/10^8", f"={RES[k].cell(0, 3)}"] for k, n in enumerate(SC)], highlight="$B{r}=시나리오")
s.notes(["잔존가치는 2031년 EBITDA에 배수(보수 3, 기준 4, 낙관 5)를 곱한 값입니다. 현금 회수 시점과 최대 자금 소요에는 잔존가치를 넣지 않았습니다."])

bk.save(sys.argv[1])
