"""영업 관리(CRM): 영업 기회 한 줄씩, 단계별 금액과 이번 주 연락할 곳이 저절로. python3 sales_crm.py <출력 폴더>. 가상의 회사."""
import datetime as dt, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1]), "/workspace/skills/google-workspace/scripts"]
from gsheets import *

D = lambda m, d: dt.date(2026 if m > 8 else 2027, m, d)
# 단계, 계약 확률, 색. 확률 1은 계약, 0은 실패이고 진행 중 단계를 그 앞에 순서대로 둔다
STAGES = [("첫 상담", .1, "idle"), ("요구 확인", .3, "info"), ("제안·견적", .5, "info"), ("협상", .7, "warn"), ("계약", 1, "good"), ("종료(실패)", 0, "bad")]
REP = ["최은호", "윤서진", "강태오"]
DEALS = [  # 고객사, 내용, 담당자, 연락처 이름, 단계, 금액, 예상 계약일, 다음 연락일, 다음 할 일
    ["누리로지스틱스", "창고 라벨 연간 공급", "최은호", "박 과장", "협상", 84_000_000, D(12, 28), D(12, 18), "할인율 5% 회신"],
    ["한빛스튜디오", "사무실 정기 배송", "윤서진", "오 대표", "제안·견적", 12_600_000, D(1, 8), D(12, 21), "견적 확인 전화"],
    ["가람시설관리", "청소용품 분기 계약", "강태오", "김 주임", "요구 확인", 27_000_000, D(1, 22), D(12, 17), "필요 물량 표 받기"],
    ["다온리빙", "사은품 1만 개", "최은호", "정 팀장", "제안·견적", 58_000_000, D(1, 15), D(12, 22), "시제품 3종 발송"],
    ["온아침베이커리", "포장 상자 교체", "윤서진", "이 매니저", "계약", 31_500_000, D(12, 11), D(1, 11), "첫 납품 뒤 만족도 확인"],
    ["배움나루", "교육 기념품", "강태오", "한 대리", "첫 상담", 6_800_000, D(2, 12), D(12, 24), "행사 일정 확인"],
    ["새봄닷컴", "정기 배송 상자", "최은호", "문 팀장", "협상", 46_000_000, D(12, 30), D(12, 23), "계약서 초안 전달"],
    ["클라우드웍스", "입사 축하 상자", "윤서진", "서 매니저", "계약", 9_200_000, D(12, 4), D(1, 4), "2월 추가 주문 제안"],
    ["문구나라", "공동 구매", "강태오", "조 과장", "종료(실패)", 15_000_000, D(11, 27), None, ""],
    ["하늘연구소", "실험실 소모품", "윤서진", "백 책임", "요구 확인", 22_000_000, D(2, 5), D(12, 29), "규격서 검토 회의"]]
OPENED = sum(0 < p < 1 for _, p, _ in STAGES)
WIN, LOST = next(x for x, p, _ in STAGES if p == 1), next(x for x, p, _ in STAGES if p == 0)
T0, T1 = 22, 22 + OPENED + 1  # 단계별 표의 첫 행과 합계 행
b = Book("영업 관리", theme="wine")
s = b.sheet("요약", cols=[24, 130] + [92] * 10 + [24], rows=50)
g = b.sheet("영업 기회", cols=[140, 190, 80, 90, 96, 120, 100, 100, 200], rows=400, freeze=4, freeze_cols=1)
o = b.sheet("설정", cols=[120, 100, 24, 120], rows=30, tab="#9AA3AF")
b.name("오늘", "요약!L2")
o.title("설정", "확률은 회사의 지난 실적에 맞춰 고칩니다", at="A1")
o.grid("A4", ["단계", "계약 확률"], [[x, p] for x, p, _ in STAGES], fmt=[None, PCT], input_cols=("계약 확률",))
o.grid("D4", ["담당"], [[x] for x in REP], blank=5)
g.title("영업 기회", "기회마다 한 줄. 연락할 때마다 단계, 다음 연락일, 다음 할 일을 고칩니다. 금액 단위: 원", at="A1")
g.grid("A4", ["고객사", "내용", "담당", "연락처", "단계", "금액", "예상 계약일", "다음 연락일", "다음 할 일"], DEALS, fmt=[None, None, None, None, None, WON, MD, MD], align="llcccrccl", name="영업기회",
       types={"담당": "=설정!$D$5:$D$13", "단계": {x: t for x, _, t in STAGES}, "금액": "money", "예상 계약일": "date", "다음 연락일": "date"})
g.rule("H5:H400", '=AND($H5<>"",$H5<오늘)', color="#A8261D", bold=True)
X = lambda c: f"'영업 기회'!${c}$5:${c}$400"
OPEN = f'{X("E")},"<>{WIN}",{X("E")},"<>{LOST}"'
s.title("영업 현황", f'="진행 중 "&COUNTIFS({X("A")},"<>",{OPEN})&"건 · 단위: 만 원"')
s.put("K2", "기준일", size=9, color="muted", align="r").put("L2", "=TODAY()", num=MD, bold=True, align="c", bg="soft")
overdue = f'COUNTIFS({X("H")},"<"&오늘,{X("H")},">0",{OPEN})'
s.put("B4", f'="진행 중인 기회 가운데 계약으로 이어질 금액은 약 "&TEXT(G{T1}/10000,"0.0")&"억 원입니다"&IF({overdue}>0,". 연락이 늦은 곳이 "&{overdue}&"곳 있습니다","")', bold=True, size=13).fmt("B4:L4", bg="soft")
s.height(3, 12); s.height(4, 48); s.height(5, 14)
month = lambda f: f'SUMIFS({X("F")},{X("E")},{f},{X("G")},">="&EOMONTH(오늘,-1)+1,{X("G")},"<="&EOMONTH(오늘,0))/10000'
for a, w, lab, f, note, num in (("B", 2, "진행 중 금액", f'=SUMIFS({X("F")},{OPEN})/10000', "계약·종료를 뺀 합계", WON), ("D", 3, "이달 계약", "=" + month(f'"{WIN}"'), '=MONTH(오늘)&"월 계약일 기준"', WON),
                                ("G", 3, "이달 안에 계약 예상", f"={month(chr(34) + STAGES[OPENED - 1][0] + chr(34))}", f"{STAGES[OPENED - 1][0]} 단계, 예상 계약일 기준", WON), ("J", 3, "연락이 늦은 곳", "=" + overdue, "다음 연락일이 지남", '0"곳"')):
    s.kpi(f"{a}6", lab, f, note, num, width=w, tone="bad" if a == "J" else None)
s.height(9, 8); s.height(10, 14)
s.section("B11", "이번 주에 연락할 곳", "늦은 곳부터", end="L")
s.put("B12", [["고객사", "", "담당", "단계", "다음 연락일", "다음 할 일"]], size=9, bold=True, color="muted").fmt("D12:F12", align="c")
cond = f'{X("H")}>0,{X("H")}<=오늘+7,{X("E")}<>"{LOST}"'
for src, at in (("A", "B"), ("C", "D"), ("E", "E"), ("H", "F"), ("I", "G")):
    s.put(f"{at}13", f'=IFERROR(ARRAY_CONSTRAIN(SORT(FILTER({X(src)},{cond}),FILTER({X("H")},{cond}),TRUE),6,1),"{"없습니다" if src == "A" else ""}")')
s.fmt("B13:B18", bold=True).fmt("D13:F18", align="c").fmt("F13:F18", num=MD).line("B13:L18", inner=1, bottom=1).rule("F13:F18", '=AND(F13<>"",F13<오늘)', color="#A8261D", bold=True)
s.height(19, 16)
s.section("B20", "단계별 기회", "예상 금액 = 금액 × 계약 확률", end="L")
s.put("B21", [["단계", "", "건수", "금액", "확률", "예상 금액", "금액 비교"]], size=9, bold=True, color="muted").fmt("D21:G21", align="r")
for i in range(OPENED + 1):
    r = T0 + i
    s.put(f"B{r}", [[f"=설정!A{5 + i}", None, f'=COUNTIF({X("E")},$B{r})', f'=SUMIF({X("E")},$B{r},{X("F")})/10000', f"=설정!B{5 + i}", f"=E{r}*F{r}", "=" + spark(f"E{r}", "bar", b.t["accent"], max=f"MAX(1,$E${T0}:$E${T1 - 1})")]]).fmt(f"H{r}:L{r}", merge=True)
s.put(f"B{T1}", [["진행 중 합계", None] + [f"=SUM({c}{T0}:{c}{T1 - 2})" for c in "DE"] + [None, f"=SUM(G{T0}:G{T1 - 2})", f"{WIN} 단계는 합계에서 뺐습니다"]]).fmt(f"B{T1}:L{T1}", bold=True, bg="soft").fmt(f"H{T1}", size=8, color="muted", bold=False).line(f"B{T1}:L{T1}", top=1, bottom=2, color="ink")
for area, num in ((f"D{T0}:E{T1}", '#,##0;-#,##0;"–"'), (f"G{T0}:G{T1}", '#,##0;-#,##0;"–"'), (f"F{T0}:F{T1 - 1}", PCT)): s.fmt(area, num=num, align="r")
s.fmt(f"B{T0}:B{T1 - 1}", bold=True).line(f"B{T0}:L{T1 - 1}", inner=1)
b.save(outdir(), "sales_crm")
