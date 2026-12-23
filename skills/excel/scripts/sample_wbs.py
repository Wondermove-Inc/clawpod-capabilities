"""프로젝트 일정표: 기준일 하나로 움직이는 WBS 간트와 현황 요약 (theme: works).

    python3 sample_wbs.py out.xlsx
날짜와 진척률만 고치면 막대·상태·지연 목록이 바뀐다. 간트는 그림이 아니라 날짜 조건부 서식이다. 가상의 프로젝트.
"""
import datetime as dt, sys
from xlkit import *

D = lambda m, d: dt.date(2026 if m > 8 else 2027, m, d)
PLAN = [("1", "착수·현황 분석", [("추진 조직 구성과 착수 보고", "박서연", D(10, 6), D(10, 14), 1), ("현행 전자결재 양식 조사(214종)", "이도현", D(10, 12), D(10, 30), 1), ("부서 인터뷰(9개 본부)", "이도현", D(10, 19), D(11, 6), 1), ("요구사항 정의서 확정", "박서연", D(11, 2), D(11, 13), 1)]),
        ("2", "제품 선정·계약", [("제안요청서 작성·공고", "최은호", D(11, 9), D(11, 20), 1), ("제안 평가와 시연", "최은호", D(11, 23), D(12, 4), 1), ("보안성 검토", "한지민", D(11, 30), D(12, 11), .7), ("우선협상과 계약", "최은호", D(12, 7), D(12, 18), .6)]),
        ("3", "구축·연동", [("운영 서버와 계정 환경 구성", "정우성", D(12, 14), D(12, 31), .3), ("인사정보 연동", "정우성", D(12, 21), D(1, 15), 0), ("전자결재 양식 이식(1차 120종)", "이도현", D(12, 16), D(1, 22), .02), ("회계 시스템 연동", "정우성", D(1, 11), D(2, 5), 0), ("모바일 앱 배포 준비", "한지민", D(1, 18), D(2, 5), 0)]),
        ("4", "자료 이관·시험", [("메일·문서 이관 모의 실행", "정우성", D(1, 25), D(2, 12), 0), ("통합 시험(시나리오 86건)", "한지민", D(2, 10), D(2, 26), 0), ("성능·보안 시험", "한지민", D(2, 22), D(3, 5), 0), ("본 이관", "정우성", D(3, 8), D(3, 19), 0)]),
        ("5", "교육·전환", [("관리자 교육(18명)", "박서연", D(3, 2), D(3, 9), 0), ("전 직원 교육(6회)", "박서연", D(3, 10), D(3, 26), 0), ("병행 운영", "전원", D(3, 22), D(4, 2), 0), ("정식 전환과 안정화", "전원", D(4, 5), D(4, 23), 0)])]
START, END = min(t[2] for p in PLAN for t in p[2]), max(t[3] for p in PLAN for t in p[2])
WEEKS = (END - START).days // 7 + 2  # 마지막 작업까지 다 보이는 주 수

bk = Book("works", "그룹웨어 교체 프로젝트", org="누리로지스틱스 정보전략팀")
s = bk.sheet("현황", one_page=True, colw=13)
g = bk.sheet("일정표", cols=8 + WEEKS, colw=[6, 31, 9, 8, 8, 7, 9, 10] + [3.3] * WEEKS, one_page=True)
hol = bk.sheet("휴일", cols=4, colw=[16, 20, 20, 16], landscape=False)
c = bk.calc()

hol.title("영업일 계산에서 빼는 날", compact=True)
hol.text("회사 휴무일을 아래에 이어 쓰면 영업일 수에 반영됩니다. 매년 관공서 공휴일 공고를 확인해 고쳐 주세요.", "K 주석", over=True)
h = hol.table([Col("날짜", fmt=DATE, style="K 입력", align="center"), Col("이름", 3)], [[D(10, 5), "개천절 대체공휴일"], [D(10, 9), "한글날"], [D(12, 25), "성탄절"], [D(1, 1), "신정"], [D(2, 8), "설 연휴"], [D(2, 9), "설 대체공휴일"], [D(3, 1), "삼일절"]])
bk.name_ref("휴일", f"휴일!$B${h.first}:$B${h.first + 40}")

# ── 일정표 ──────────────────────────────────────────────────────────────────────────────────────────────
g.title("그룹웨어 교체 일정표", sub='="기준일 "&TEXT(기준일,"yyyy-mm-dd")&" · 한 칸은 한 주 · 노란 칸(진척률)만 매주 고칩니다"', meta="누리로지스틱스 정보전략팀")
rows, sub, first = [], [], g.r + 2  # one group-header row above the table header
r = first
for no, phase, tasks in PLAN:
    a, b = r + 1, r + len(tasks)
    sub.append(r - first)
    rows.append([no, phase, None, f"=MIN(E{a}:E{b})", f"=MAX(F{a}:F{b})", f"=NETWORKDAYS(E{{r}},F{{r}},휴일)", f"=SUMPRODUCT(G{a}:G{b},H{a}:H{b})/SUM(G{a}:G{b})", None])
    for i, (name, who, d1, d2, p) in enumerate(tasks, 1):
        rows.append([f"{no}.{i}", name, who, d1, d2, "=NETWORKDAYS(E{r},F{r},휴일)", p, None])
    r = b + 1
PLANNED = "IF(기준일<E{r},0,NETWORKDAYS(E{r},MIN(기준일,F{r}),휴일)/G{r})"
for x in rows:
    x[7] = f'=IF(H{{r}}>=1,"● 완료",IF(기준일>F{{r}},"● 지연",IF(H{{r}}<{PLANNED}-0.15,"● 주의",IF(기준일>=E{{r}},"● 진행","○ 예정"))))'
t = g.table([Col("번호", align="left"), Col("작업"), Col("담당", align="center"), Col("시작", fmt=MD, align="center"), Col("종료", fmt=MD, align="center"), Col("영업일", fmt="0", align="center"), Col("진척률", fmt=PCT0, align="center"), Col("상태", kind="status")],
            rows, groups=[("", 3), ("계획", 3), ("실적", 2)], sub_rows=sub, row_h=20)
ws, H = g.ws, t.first - 1
for i in range(len(rows)):
    if i not in sub:
        x = ws.cell(t.first + i, 8)
        x.style, x.number_format, x.alignment = "K 입력", PCT0, Alignment(horizontal="center", vertical="center")
for w in range(WEEKS):
    col = 10 + w
    x = ws.cell(H, col, f"=$E${t.first}-WEEKDAY($E${t.first},3)" if w == 0 else f"={L(col - 1)}{H}+7")
    x.style, x.number_format, x.font = "K 표머리", "d", Font(name=FONT, size=8, color="FFFFFF")
    y = ws.cell(H - 1, col, f'=IF(OR({w}=0,MONTH({L(col)}{H})<>MONTH({L(col - 1)}{H})),TEXT({L(col)}{H},"m월"),"")' if w else f'=TEXT({L(col)}{H},"m월")')
    y.style, y.alignment, y.font = "K 표머리", Alignment(horizontal="center", vertical="center"), Font(name=FONT, size=8, color="FFFFFF")
    for rr in range(t.first, t.last + 1):
        ws.cell(rr, col).border = Border(bottom=Side(style="thin", color=bk.t["line"]))
area, W0 = f"J{t.first}:{L(9 + WEEKS)}{t.last}", f"J${H}"
f0, inwk = t.first, f"AND($E{t.first}<={W0}+6,$F{t.first}>={W0})"
fill = lambda color: PatternFill(bgColor=color, fill_type="solid")
for cond, style in ((f"AND(기준일>={W0},기준일<={W0}+6)", dict(border=Border(left=Side(style="thin", color=BAD)))),
                    (f'AND(ISERROR(FIND(".",$B{f0})),{inwk})', dict(fill=fill(bk.t["ink"]))),
                    (f"AND($H{f0}>0,$E{f0}<={W0}+6,$E{f0}+($F{f0}-$E{f0}+1)*$H{f0}-1>={W0})", dict(fill=fill("8C7F73"))),
                    (f'AND({inwk},ISNUMBER(SEARCH("지연",$I{f0})))', dict(fill=fill("D9776A"))),
                    (inwk, dict(fill=fill("E9C9B4")))):
    ws.conditional_formatting.add(area, FormulaRule(formula=[cond], **style))
ws.conditional_formatting.add(f"J{H}:{L(9 + WEEKS)}{H}", FormulaRule(formula=[f"AND(기준일>={W0},기준일<={W0}+6)"], fill=fill(BAD), font=Font(color="FFFFFF", bold=True)))
ws.freeze_panes = ws.cell(t.first, 4)
ws.print_title_rows = f"{H - 1}:{H}"
for i, (color, lab) in enumerate((("2B2622", "단계 전체"), ("8C7F73", "끝난 만큼"), ("E9C9B4", "남은 계획"), ("D9776A", "기한이 지난 몫"))):
    ws.cell(g.r, 10 + i * 7).fill = PatternFill("solid", fgColor=color)
    g.put(g.r, 10 + i * 7, lab, "K 주석", span=6, indent=0)
g.put(g.r, 1, "빨간 날짜 칸이 기준일이 든 주입니다. 단계 안쪽에 행을 끼워 넣고 위 행의 수식을 복사하면 작업을 늘릴 수 있습니다.", "K 주석", span=8, wrap=True)
g.height(g.r, 30)
g.r += 1

# ── 계산: 작업만 골라 상태별로 번호 매기기 (일정표 60행까지) ─────────────────────────────────────────────
T = lambda col: f"일정표!${col}${t.first}:${col}${t.first + 59}"
k = c.table([Col("행", fmt="0"), "번호", "작업", "담당", Col("종료", fmt=DATE), Col("영업일", fmt="0"), Col("진척률", fmt=PCT), Col("계획 진척", fmt=PCT), "상태", Col("작업 여부", fmt="0"), Col("늦은 순번", fmt="0"), Col("마감 순번", fmt="0")],
            [[i + 1, *[f'=INDEX({T(x)},B{{r}})&""' for x in "BCD"], f"=N(INDEX({T('F')},B{{r}}))", f"=N(INDEX({T('G')},B{{r}}))", f"=N(INDEX({T('H')},B{{r}}))",
              f"=IF(K{{r}}=0,0,IF(기준일<INDEX({T('E')},B{{r}}),0,NETWORKDAYS(INDEX({T('E')},B{{r}}),MIN(기준일,F{{r}}),휴일)/G{{r}}))", f'=INDEX({T("I")},B{{r}})&""', '=IF(AND(ISNUMBER(FIND(".",C{r})),G{r}>0),1,0)',
              '=IF(AND(K{r}=1,OR(ISNUMBER(SEARCH("지연",J{r})),ISNUMBER(SEARCH("주의",J{r})))),COUNT(L$%d:L{p})+1,"")', '=IF(AND(K{r}=1,H{r}<1,F{r}>=기준일,F{r}<=기준일+28),COUNT(M$%d:M{p})+1,"")'] for i in range(60)])
for i in range(60):  # 순번은 바로 위 행까지의 개수 + 1
    for col in "LM":
        x = c.ws[f"{col}{k.first + i}"]
        x.value = x.value.replace("%d", str(k.first - 1)).replace("{p}", str(k.first + i - 1))
K = lambda i: k.col(i)
late, soon = f"COUNT({K(10)})", f"COUNT({K(11)})"
total = lambda col: f"SUMPRODUCT({K(9)},{K(5)},{K(col)})/SUMPRODUCT({K(9)},{K(5)})"

# ── 현황 ────────────────────────────────────────────────────────────────────────────────────────────────
s.title("그룹웨어 교체 프로젝트 주간 현황", sub="2026-10-06 착수 · 2027-04-23 완료 목표 · 5단계 21개 작업", meta="누리로지스틱스 정보전략팀")
r = s.r
s.put(r, 1, "기준일", "K 지표명", h="right")
x = s.put(r, 2, D(12, 18), "K 입력", span=2, fmt=DATE, h="center", bold=True)
bk.name_ref("기준일", s.addr(r, 2))
s.put(r, 4, "매주 금요일 날짜를 넣습니다. =TODAY()를 넣으면 날마다 움직입니다.", "K 주석", span=9, indent=1)
s.height(r, 24)
s.r += 1
s.space(8)
s.message([f'="공정률 "&TEXT({total(6)},"0%")&", 계획보다 "&TEXT(ABS({total(6)}-{total(7)})*100,"0.0")&"%p "&IF({total(6)}<{total(7)},"뒤처져 있습니다","앞서 있습니다")',
           f'=IF({late}=0,"늦은 작업은 없습니다.","챙겨야 할 작업은 "&{late}&"건이고, 가장 먼저 볼 것은 \'"&INDEX({K(2)},MATCH(1,{K(10)},0))&"\'입니다.")'])
s.kpis([dict(label="전체 공정률", value="=" + total(6), fmt=PCT, deltas=[("계획 대비", f"={total(6)}-{total(7)}", UP_PP)]),
        dict(label="끝난 작업", value=f"=SUMPRODUCT({K(9)}*({K(6)}>=1))", fmt=f'0"건"', deltas=[("전체 중", f"=SUMPRODUCT({K(9)}*({K(6)}>=1))/SUM({K(9)})", PCT0)]),
        dict(label="지연·주의 작업", value=f"={late}", fmt='0"건"', deltas=[("이 중 기한 지남", f'=SUMPRODUCT({K(9)}*({K(6)}<1)*({K(4)}<기준일))', '0"건"')], good="down"),
        dict(label="완료까지 남은 영업일", value=f"=MAX(0,NETWORKDAYS(기준일,MAX({K(4)}),휴일)-1)", fmt='#,##0"일"', deltas=[("완료 예정일", f"=MAX({K(4)})", DATE)])])
with s.beside():
    s.section('="계획보다 가장 처진 단계는 "&INDEX(B{a}:B{b},MATCH(MIN(G{a}:G{b}),G{a}:G{b},0))'.replace("{a}", str(s.r + 2)).replace("{b}", str(s.r + 6)), at=1, span=7)
    P = [t.first + i for i in sub]
    q = "일정표!$%s$%d"
    s.table([Col("단계", 2, strong=True), Col("종료", 1, MD, align="center"), Col("실적", 1, PCT0), Col("계획", 1, PCT0), Col("차이", 1, UP_PP, kind="delta"), Col("상태", 1, kind="status")],
            [["=" + q % ("C", p), "=" + q % ("F", p), "=" + q % ("H", p), "=" + PLANNED.replace("E{r}", q % ("E", p)).replace("F{r}", q % ("F", p)).replace("G{r}", q % ("G", p)), "=E{r}-F{r}", "=" + q % ("I", p)] for p in P], row_h=27)
    s.top()
    s.chart([f"{i + 1}단계" for i in range(5)], [dict(name="계획", ref=[f"{s.addr(s.r + 2 + i, 5)}" for i in range(5)], role="mute", labels="all"), dict(name="실적", ref=[f"{s.addr(s.r + 2 + i, 4)}" for i in range(5)], role="focus")],
            title="실적(진한 막대)과 계획", at=9, span=4, rows=8, kind="bar", fmt="0%", ymin=0, ymax=1, gap=40)
with s.beside():
    pickrow = lambda n, i, col: f'=IFERROR(INDEX({K(i)},MATCH({n},{K(col)},0)),"")'
    s.section("먼저 챙길 작업", f'="지연·주의 "&{late}&"건"&IF({late}>5," 중 5건 (나머지는 일정표)","")', at=1, span=7)
    s.table([Col("번호", align="left"), Col("작업", 3), Col("담당", align="center"), Col("종료", 1, MD, align="center"), Col("상태", kind="status")], [[pickrow(n, i, 10) for i in (1, 2, 3, 4, 8)] for n in range(1, 6)])
    s.top()
    s.section("4주 안에 끝낼 작업", f'={soon}&"건"&IF({soon}>5," 중 5건","")', at=9, span=4)
    s.table([Col("작업", 2), Col("담당", align="center"), Col("종료", 1, MD, align="center")], [[pickrow(n, i, 11) for i in (2, 3, 4)] for n in range(1, 6)], at=9)
s.notes(["공정률은 작업별 진척률을 영업일 수로 가중한 값입니다. 지연 = 기한이 지났는데 끝나지 않음, 주의 = 계획 진척보다 15%p 넘게 늦음."])

bk.save(sys.argv[1])
