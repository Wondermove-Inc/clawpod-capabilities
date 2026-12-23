"""프로젝트 일정·할 일: 할 일 표(담당·상태 드롭다운)와 주 단위 간트, 저절로 바뀌는 현황.
위쪽의 이름·단계·사람·할 일만 바꾸면 된다: 표 크기, 간트 길이, 현황은 거기서 나온다. 시작일을 모르면 None.
 python3 project_tracker.py <출력 폴더>. 가상의 회사."""
import datetime as dt, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1]), "/workspace/skills/google-workspace/scripts"]
from gsheets import *

D = lambda m, d: dt.date(2026 if m > 8 else 2027, m, d)
NAME = "그룹웨어 교체"
STAGES = ["착수·분석", "선정·계약", "구축·연동", "이관·시험", "교육·전환"]
PEOPLE = ["박서연", "이도현", "정우성", "한지민", "최은호"]
TASKS = [  # 단계, 할 일, 담당, 시작, 마감, 진척, 상태, 비고
    [0, "추진 조직 구성과 착수 보고", "박서연", D(10, 6), D(10, 14), 1, "완료", ""],
    [0, "전자결재 양식 조사(214종)", "이도현", D(10, 12), D(10, 30), 1, "완료", "최근 3년 사용 120종"],
    [0, "요구사항 정의서 확정", "박서연", D(11, 2), D(11, 13), 1, "완료", "9개 본부 서명"],
    [1, "제안요청서 공고와 평가", "최은호", D(11, 9), D(12, 4), 1, "완료", ""],
    [1, "보안성 검토", "한지민", D(11, 30), D(12, 11), .7, "지연", "자료 보완 요청 1건 남음"],
    [1, "우선협상과 계약", "최은호", D(12, 7), D(12, 22), .6, "진행 중", "보안성 검토 결과 필요"],
    [2, "운영 서버와 계정 환경 구성", "정우성", D(12, 14), D(12, 31), .3, "진행 중", ""],
    [2, "결재 양식 이전(120종)", "이도현", D(12, 16), D(1, 22), .05, "진행 중", "현재 6종"],
    [2, "인사정보 연동", "정우성", D(12, 21), D(1, 15), 0, "예정", ""],
    [2, "회계 시스템 연동", "정우성", D(1, 11), D(2, 5), 0, "예정", "회계팀 담당자 확인"],
    [3, "메일·문서 이관 모의 실행", "정우성", D(1, 25), D(2, 12), 0, "예정", ""],
    [3, "통합 시험(시나리오 86건)", "한지민", D(2, 10), D(2, 26), 0, "예정", ""],
    [3, "본 이관", "정우성", D(3, 8), D(3, 19), 0, "예정", "주말 작업"],
    [4, "관리자 교육(18명)", "박서연", D(3, 2), D(3, 9), 0, "예정", ""],
    [4, "전 직원 교육(6회)", "박서연", D(3, 10), D(3, 26), 0, "예정", ""],
    [4, "정식 전환과 안정화", "박서연", D(4, 5), D(4, 23), 0, "예정", ""]]
FIRST, ROWS = 5, 200
days = [d for t in TASKS for d in t[3:5] if d] or [dt.date.today()]
WEEKS = max(12, (max(days) - min(days)).days // 7 + 3)
S, P = len(STAGES), len(PEOPLE)
SPARE = 5  # 나중에 더할 단계·사람 자리

b = Book(f"{NAME} 일정표", theme="cobalt")
A0 = 13; A1 = A0 + S - 1          # 현황: 단계별 진척 행
L0 = A1 + 3; L1 = L0 + 4          # 먼저 챙길 일 행
P0 = L1 + 5; P1 = P0 + P - 1      # 담당자별 행
s = b.sheet("현황", cols=[24] + [82] * 12 + [24], rows=P1 + 20)
g = b.sheet("할 일", cols=[max(92, 14 * max(map(len, STAGES)) + 40), 236, max(74, 14 * max(map(len, PEOPLE)) + 34), 84, 84, 66, 92, 200] + [24] * WEEKS, rows=ROWS, freeze=4, freeze_cols=2)
o = b.sheet("설정", cols=[140, 24, 140, 24, 120, 180], rows=max(S, P) + SPARE + 10, tab="#9AA3AF")
b.name("오늘", "현황!M2")

# ── 설정 ────────────────────────────────────────────────────────────────────────────────────
o.title("설정", "이름을 고치면 드롭다운과 현황이 함께 바뀝니다. 더할 때는 현황 표의 마지막 행도 아래로 복사합니다", at="A1")
o.grid("A4", ["단계"], [[x] for x in STAGES], blank=SPARE)
o.grid("C4", ["담당"], [[x] for x in PEOPLE], blank=SPARE)

# ── 할 일 + 간트 ────────────────────────────────────────────────────────────────────────────
g.title("할 일", "마지막 행 아래에 이어 쓰면 간트와 현황에 바로 반영됩니다. 매주 진척과 상태만 고칩니다. 붉은 줄은 마감이 지난 일입니다.", at="A1")
g.grid("A4", ["단계", "할 일", "담당", "시작", "마감", "진척", "상태", "비고"], [[STAGES[t[0]], *t[1:]] for t in TASKS], name="할일",
       fmt=[None, None, None, MD, MD, PCT], align="llcccrcl", types={"단계": f"=설정!$A$5:$A${4 + S + SPARE}", "담당": f"=설정!$C$5:$C${4 + P + SPARE}", "시작": "date", "마감": "date", "진척": "percent", "상태": STATUS})
w0, w1 = col(8), col(7 + WEEKS)
g.put(f"{w0}4", [["=MIN(D5:E)-WEEKDAY(MIN(D5:E),3)"] + [f"={col(7 + i)}4+7" for i in range(1, WEEKS)]], num="d", size=8, align="c", color="muted", bg="soft")
g.put(f"{w0}3", [[f'=MONTH({w0}4)&"월"'] + [f'=IF(MONTH({col(8 + i)}4)<>MONTH({col(7 + i)}4),MONTH({col(8 + i)}4)&"월","")' for i in range(1, WEEKS)]], size=9, bold=True, color="muted")
g.line(f"{w0}4:{w1}4", top=2, bottom=1, color="ink")
F = FIRST
overdue = f'AND($E{F}<>"",$E{F}<오늘,$G{F}<>"완료")'
start = f'IF($D{F}="",$E{F},$D{F})'  # 시작일이 없으면 마감 주만 칠한다
area, inwk = f"{w0}{F}:{w1}{ROWS}", f'AND($E{F}<>"",{start}<={w0}$4+6,$E{F}>={w0}$4)'
g.rule(area, f'=AND({inwk},$G{F}="완료")', bg="#A9B4C2")
g.rule(area, f"=AND({inwk},$E{F}<오늘)", bg="#D9776A")
g.rule(area, f"=AND({inwk},$F{F}>0,{start}+($E{F}-{start}+1)*$F{F}>{w0}$4)", bg="accent")
g.rule(area, f"={inwk}", bg="#BFD2EE")
g.rule(f"{w0}4:{w1}4", f"=AND(오늘>={w0}$4,오늘<={w0}$4+6)", bg="#A8261D", color="#FFFFFF", bold=True)
g.rule(f"E{F}:E{ROWS}", f"={overdue}", bg="#FBE7E5", color="#A8261D", bold=True)
g.rule(f"A{F}:F{ROWS}", f"={overdue}", bg="#FBE7E5")
g.rule(f"H{F}:H{ROWS}", f"={overdue}", bg="#FBE7E5")

# ── 현황 ────────────────────────────────────────────────────────────────────────────────────
R = lambda c: f"'할 일'!${c}$5:${c}${ROWS}"
s.title(f"{NAME} 현황", '="마지막 마감 "&TEXT(MAX(' + R("E") + '),"yyyy. m. d.")&" · 할 일 "&COUNTA(' + R("B") + ')&"건"')
s.put("L2", "기준일", size=9, color="muted", align="r").put("M2", "=TODAY()", num=MD, bold=True, align="c", bg="soft")
late = f'COUNTIFS({R("E")},"<"&오늘,{R("E")},">0",{R("G")},"<>완료",{R("B")},"<>")'
soon = f'COUNTIFS({R("E")},">="&오늘,{R("E")},"<="&오늘+7,{R("G")},"<>완료")'
length = f'(({R("E")}-{R("D")})*({R("D")}<>"")*({R("E")}<>"")+1)*({R("B")}<>"")'  # 걸리는 날. 시작이나 마감이 없으면 하루로 친다
is_late = f'{R("E")}<오늘,{R("E")}>0,{R("G")}<>"완료",{R("B")}<>""'
s.put("B4", f'=IF({late}=0,"기한이 지난 일은 없습니다",{late}&"건이 기한을 넘겼습니다. 가장 오래된 것은 \'"&INDEX(SORT(FILTER({R("B")},{is_late}),FILTER({R("E")},{is_late}),TRUE),1,1)&"\'입니다")', bold=True, size=13, bg="soft")
s.fmt("B4:M4", bg="soft"); s.height(4, 48); s.height(3, 12); s.height(5, 16)
for i, (lab, f, note, num, tone) in enumerate((("전체 진척", f"=IFERROR(SUMPRODUCT({length},{R('F')})/SUMPRODUCT({length}),0)", "기간이 긴 일에 더 큰 비중", PCT, None),
                                               ("끝난 일", f'=COUNTIF({R("G")},"완료")', f'="전체 "&COUNTA({R("B")})&"건 중"', '0"건"', None),
                                               ("기한이 지난 일", "=" + late, "완료가 아닌데 마감이 지남", '0"건"', "bad"),
                                               ("7일 안에 마감", "=" + soon, '=TEXT(오늘,"m/d")&" ~ "&TEXT(오늘+7,"m/d")', '0"건"', None))):
    s.kpi(f"{col(1 + i * 3)}6", lab, f, note, num, width=3, tone=tone)
s.height(9, 8); s.height(10, 16)
s.section("B11", "단계별 진척", end="M")
s.put("B12", [["단계", "", "할 일", "완료", "늦음", "진척", "", "", "", "", "마지막 마감", ""]], size=9, bold=True, color="muted").fmt("D12:G12", align="r").fmt("L12:M12", align="r")
for i in range(S):
    r, k = A0 + i, f"$B{A0 + i}"
    s.put(f"B{r}", [[f"=설정!A{5 + i}", None, f"=COUNTIF({R('A')},{k})", f'=COUNTIFS({R("A")},{k},{R("G")},"완료")', f'=COUNTIFS({R("A")},{k},{R("E")},"<"&오늘,{R("E")},">0",{R("G")},"<>완료")',
                     f"=IFERROR(SUMPRODUCT({length},{R('F')},--({R('A')}={k}))/SUMPRODUCT({length},--({R('A')}={k})),0)", "=" + spark(f"G{r}", "bar", b.t["accent"], max=1), None, None, None, f'=IF(MAX(IFERROR(FILTER({R("E")},{R("A")}={k}),0))=0,"",MAX(FILTER({R("E")},{R("A")}={k})))']])
    s.fmt(f"H{r}:K{r}", merge=True)
s.fmt(f"B{A0}:B{A1}", bold=True).fmt(f"D{A0}:F{A1}", num="0;-0;–", align="r").fmt(f"G{A0}:G{A1}", num=PCT, bold=True, align="r").fmt(f"L{A0}:L{A1}", num=MD, align="r").line(f"B{A0}:M{A1}", inner=1, bottom=1)
s.rule(f"F{A0}:F{A1}", f"=F{A0}>0", color="#A8261D", bold=True)
s.height(A1 + 1, 20)
s.section(f"B{L0 - 1}", "먼저 챙길 일", "마감이 지난 것", end="G").section(f"I{L0 - 1}", "7일 안에 마감", end="M")
for a, cond in (("B", is_late), ("I", f'{R("E")}>=오늘,{R("E")}<=오늘+7,{R("G")}<>"완료"')):
    c = cell(a + "1")[1]
    for k, (src, at) in enumerate((("B", c), ("C", c + (4 if a == "B" else 3)), ("E", c + (5 if a == "B" else 4)))):  # 열마다 뽑아 칸 너비를 따로 맞춘다
        s.put(f"{col(at)}{L0}", f'=IFERROR(ARRAY_CONSTRAIN(SORT(FILTER({R(src)},{cond}),FILTER({R("E")},{cond}),TRUE),5,1),"{"없습니다" if k == 0 else ""}")')
        if k: s.fmt(f"{col(at)}{L0}:{col(at)}{L1}", align="r", num=MD if k == 2 else None)
s.line(f"B{L0}:G{L1}", inner=1, bottom=1).line(f"I{L0}:M{L1}", inner=1, bottom=1).fmt(f"G{L0}:G{L1}", color="#A8261D", bold=True)
s.height(L1 + 1, 8); s.height(L1 + 2, 12)
s.section(f"B{P0 - 2}", "담당자별 남은 일", "완료 제외", end="M")
s.put(f"B{P0 - 1}", [["담당", "", "남은 일", "늦음", "", "", "", "", "", "", "", "다음 마감"]], size=9, bold=True, color="muted").fmt(f"D{P0 - 1}:E{P0 - 1}", align="r").fmt(f"M{P0 - 1}", align="r")
for i in range(P):
    r, k = P0 + i, f"$B{P0 + i}"
    left = f'{R("E")},{R("C")}={k},{R("G")}<>"완료",{R("E")}>0'
    s.put(f"B{r}", [[f"=설정!C{5 + i}", None, f'=COUNTIFS({R("C")},{k},{R("G")},"<>완료")', f'=COUNTIFS({R("C")},{k},{R("E")},"<"&오늘,{R("E")},">0",{R("G")},"<>완료")', "=" + spark(f"D{r}", "bar", "#8C96A3", max=f"MAX(1,$D${P0}:$D${P1})")]])
    s.put(f"M{r}", f'=IFERROR(MIN(FILTER({left})),"")').fmt(f"F{r}:K{r}", merge=True)
s.fmt(f"B{P0}:B{P1}", bold=True).fmt(f"D{P0}:E{P1}", num="0;-0;–", align="r").fmt(f"M{P0}:M{P1}", num=MD, align="r").line(f"B{P0}:M{P1}", inner=1, bottom=1).rule(f"E{P0}:E{P1}", f"=E{P0}>0", color="#A8261D", bold=True)
s.protect(f"B4:M{P1}")
b.save(outdir(), "project_tracker")
