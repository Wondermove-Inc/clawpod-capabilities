"""근무표·휴가: 월을 바꾸면 날짜와 요일이 바뀌는 근무표, 하루 근무 인원 확인, 연차 남은 날. python3 shift_leave.py <출력 폴더>. 가상의 회사."""
import datetime as dt, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1]), "/workspace/skills/google-workspace/scripts"]
from gsheets import *

CODES = {"낮": "info", "밤": "warn", "휴가": "good", "쉼": "idle"}
STAFF = [("한지민", 17), ("강태오", 15), ("정하늘", 15), ("윤서진", 16), ("이도현", 15), ("문지우", 11), ("최민지", 15)]
D = lambda m, d: dt.date(2026 if m > 8 else 2027, m, d)
LEAVE = [["강태오", "연차", D(1, 7), D(1, 8), 2, "승인"], ["최민지", "반차", D(1, 13), D(1, 13), .5, "승인"], ["윤서진", "연차", D(1, 21), D(1, 22), 2, "신청"], ["한지민", "연차", D(1, 27), D(1, 27), 1, "신청"]]
FIRST = D(1, 1)
def code(i, d):
    who, day = STAFF[i][0], FIRST + dt.timedelta(days=d)
    if any(l[0] == who and l[1] == "연차" and l[2] <= day <= l[3] for l in LEAVE): return "휴가"
    turn = (d + i * 2) % 7
    return "쉼" if turn in (5, 6) else "밤" if turn in (3, 4) and i % 2 else "낮"
b = Book("근무표·휴가 2027", theme="cobalt")
s = b.sheet("근무표", cols=[84] + [33] * 31 + [40] * 3, rows=30, freeze=5, freeze_cols=1)
g = b.sheet("휴가 신청", cols=[100, 90, 110, 110, 80, 90, 200], rows=400, freeze=4)
y = b.sheet("연차 현황", cols=[110, 90, 90, 90, 90, 220], rows=40, freeze=4)
b.name("첫날", "근무표!D2")
n, F = len(STAFF), 6
last = col(31)
s.title("근무표", "", at="A1")
s.put("A2", "보여 줄 달(1일)", size=9, color="muted").put("D2", FIRST).input("D2", num='yyyy"년" m"월"').fmt("D2:G2", merge=True)
s.put("I2", "달을 바꾸려면 이 시트를 복사한 뒤 날짜를 고치고 칸을 새로 채웁니다. 근무 인원이 노란색이면 그날은 3명보다 적습니다.", size=9, color="muted")
s.height(3, 10)
s.put("A4", [["이름"] + [f'=IF(MONTH(첫날+{d})=MONTH(첫날),첫날+{d},"")' for d in range(31)] + ["낮", "밤", "휴가"]], num="d", size=9, bold=True, align="c", bg="soft")
s.put("B5", [[f'=IF({col(1 + d)}4="","",MID("월화수목금토일",WEEKDAY({col(1 + d)}4,2),1))' for d in range(31)] + ["일수", "일수", "일수"]], size=8, align="c", bg="soft", color="muted").fmt("A5", bg="soft")
s.fmt("A4", align="l").line(f"A4:{col(34)}4", top=2).line(f"A5:{col(34)}5", bottom=1, color="ink")
s.put(f"A{F}", [[who] + [code(i, d) for d in range(31)] + [f'=COUNTIF(B{F + i}:{last}{F + i},"{k}")' for k in ("낮", "밤", "휴가")] for i, (who, _) in enumerate(STAFF)], align="c", size=9)
s.fmt(f"A{F}:A{F + n - 1}", bold=True, align="l", size=10).fmt(f"{col(32)}{F}:{col(34)}{F + n - 1}", bold=True).line(f"A{F}:{col(34)}{F + n - 1}", inner=1, bottom=1)
for r in range(F, F + n): s.height(r, 30)
s.dropdown(f"B{F}:{last}{F + n - 1}", list(CODES), arrow=False)
s.tones(f"B{F}:{last}{F + n - 1}", CODES)
c = F + n
s.put(f"A{c}", [["근무 인원"] + [f'=IF({col(1 + d)}$4="","",COUNTIF({col(1 + d)}{F}:{col(1 + d)}{c - 1},"낮")+COUNTIF({col(1 + d)}{F}:{col(1 + d)}{c - 1},"밤"))' for d in range(31)]], bold=True, align="c", size=9, bg="soft").fmt(f"A{c}", align="l").line(f"A{c}:{last}{c}", bottom=2)
s.rule(f"B{c}:{last}{c}", f'=AND(B{c}<>"",B{c}<3)', bg="#FCE9B0", color="#805200", bold=True)
s.rule(f"B4:{last}5", '=AND(B$4<>"",WEEKDAY(B$4,2)>=6)', color="#A8261D")
s.put(f"A{c + 2}", [["낮 09:00~18:00", None, None, None, "밤 13:00~22:00", None, None, None, None, "휴가는 '휴가 신청'에서 승인된 날을 옮겨 적습니다"]], size=8, color="muted")
g.title("휴가 신청", "신청할 때 한 줄 쓰고, 팀장이 상태를 바꿉니다. 일수는 주말을 뺀 날로 적습니다.", at="A1")
g.grid("A4", ["이름", "종류", "시작", "끝", "일수", "상태", "인수인계"], [l + [["정하늘이 대신", "", "이도현과 교대", ""][i]] for i, l in enumerate(LEAVE)], fmt=[None, None, DATE, DATE, "0.0"], align="llccrcl", name="휴가신청",
       types={"이름": "='연차 현황'!$A$5:$A$30", "종류": ["연차", "반차", "병가", "경조사"], "시작": "date", "끝": "date", "상태": {"신청": "warn", "승인": "good", "반려": "bad"}})
y.title("연차 현황", "준 날만 고치면 됩니다. 쓴 날은 승인된 연차와 반차만 셉니다.", at="A1")
V = lambda k: f"'휴가 신청'!${k}$5:${k}$400"
used = lambda r, st: "+".join(f'SUMIFS({V("E")},{V("A")},$A{r},{V("B")},"{k}",{V("F")},"{st}")' for k in ("연차", "반차"))
y.grid("A4", ["이름", "준 날", "쓴 날", "신청 중", "남은 날", "사용률"], [[w, d, f"={used(5 + i, '승인')}", f"={used(5 + i, '신청')}", f"=B{5 + i}-C{5 + i}", "=" + spark(f"C{5 + i}", "bar", b.t["accent"], max=f"$B{5 + i}")] for i, (w, d) in enumerate(STAFF)],
       fmt=[None, "0", '0.0;-0.0;"–"', '0.0;-0.0;"–"', "0.0"], input_cols=("준 날",))
b.save(outdir(), "shift_leave")
