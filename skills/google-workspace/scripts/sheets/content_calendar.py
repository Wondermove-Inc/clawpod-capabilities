"""콘텐츠·행사 캘린더: 목록에 쓰면 달력에 저절로 나타난다. python3 content_calendar.py <출력 폴더>. 가상의 회사."""
import datetime as dt, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1]), "/workspace/skills/google-workspace/scripts"]
from gsheets import *
from gcal import holidays

KIND = ["인스타그램", "뉴스레터", "블로그", "행사", "광고"]
D = lambda m, d: dt.date(2026 if m == 12 else 2027, m, d)
ROWS = [[D(1, 4), "인스타그램", "새해 인사와 이벤트 안내", "강태오", "디자인", ""], [D(1, 5), "블로그", "신제품 '하루랩' 개발 이야기", "정하늘", "원고", ""], [D(1, 7), "인스타그램", "사용법 짧은 영상 1편", "강태오", "기획", ""],
        [D(1, 12), "뉴스레터", "1월호: 새해 주방 정리", "정하늘", "원고", ""], [D(1, 14), "광고", "검색 광고 문구 교체", "윤서진", "기획", ""], [D(1, 19), "행사", "고객 초대 시식회(성수)", "이준호", "기획", ""], [D(1, 19), "인스타그램", "시식회 현장 소식", "강태오", "기획", ""],
        [D(1, 21), "블로그", "시식회 후기 모음", "정하늘", "기획", ""], [D(1, 26), "행사", "하루랩 출시일", "이준호", "기획", ""], [D(1, 26), "인스타그램", "출시 소식과 첫 구매 혜택", "강태오", "디자인", ""], [D(1, 26), "광고", "출시 광고 시작", "윤서진", "디자인", ""], [D(1, 28), "블로그", "많이 묻는 질문 10가지", "정하늘", "기획", ""],
        [D(12, 22), "인스타그램", "연말 배송 마감 안내", "강태오", "예약", ""], [D(12, 24), "뉴스레터", "12월호: 연말 선물 고르기", "정하늘", "발행", ""], [D(2, 2), "인스타그램", "구매 후기 소개", "강태오", "기획", ""], [D(2, 9), "뉴스레터", "2월호: 설 음식 보관법", "정하늘", "기획", ""]]
ROWS.sort(key=lambda r: r[0])
STEP = {"기획": "idle", "원고": "warn", "디자인": "info", "예약": "info", "발행": "good"}

b = Book("콘텐츠·행사 캘린더", theme="ember")
s = b.sheet("달력", cols=[20] + [148] * 7 + [20], rows=24, freeze=5)
g = b.sheet("목록", cols=[110, 110, 280, 90, 90, 240], rows=500, freeze=4)
h = b.sheet("휴일", cols=[110, 160], rows=60, freeze=4, tab="#9AA3AF")
b.name("첫날", "달력!G2")

g.title("목록", "날짜와 제목을 쓰면 달력에 나타납니다. 링크에는 원고나 디자인 파일 주소를 붙입니다.", at="A1")
g.grid("A4", ["날짜", "채널", "제목", "담당", "단계", "링크"], ROWS, fmt=[DATE], align="cllccl", name="콘텐츠", types={"날짜": "date", "채널": KIND, "단계": STEP})
h.title("휴일", "평일에 걸리는 공휴일입니다. 회사 휴무일을 이어 쓰고, 이름은 마음대로 고칩니다", at="A1")
h.grid("A4", ["날짜", "이름"], [[dt.date.fromisoformat(d), "공휴일"] for d in sorted(holidays()) if d[:4] in ("2026", "2027") and d >= "2026-12"], fmt=[DATE], blank=20)

s.title("콘텐츠·행사 캘린더", '=YEAR(첫날)&"년 "&MONTH(첫날)&"월"&" · "&COUNTIFS(목록!$A$5:$A$500,">="&첫날,목록!$A$5:$A$500,"<="&EOMONTH(첫날,0))&"건 · 아직 기획 단계 "&COUNTIFS(목록!$A$5:$A$500,">="&첫날,목록!$A$5:$A$500,"<="&EOMONTH(첫날,0),목록!$E$5:$E$500,"기획")&"건"')
s.put("F2", "보여 줄 달(1일)", size=9, color="muted", align="r").put("G2", dt.date(2027, 1, 1)).input("G2", num='yyyy"년" m"월"')
s.height(3, 12); s.height(4, 6)
s.put("B5", [["월", "화", "수", "목", "금", "토", "일"]], bold=True, size=9, align="c", bg="soft").line("B5:H5", top=2, bottom=1, color="ink")
for w in range(6):
    r = 6 + w * 2
    s.put(f"B{r}", [[f"=첫날-WEEKDAY(첫날,3)+{w * 7 + d}" for d in range(7)]], num="d", size=9, bold=True, align="l", valign="BOTTOM")
    day = lambda c: f'IFERROR(TEXTJOIN(CHAR(10),TRUE,FILTER(목록!$B$5:$B$500&" | "&목록!$C$5:$C$500,목록!$A$5:$A$500={c}{r})),"")'
    hol = lambda c: f'IFERROR(INDEX(휴일!$B$5:$B$60,MATCH({c}{r},휴일!$A$5:$A$60,0))&CHAR(10),"")'
    s.put(f"B{r + 1}", [[f"={hol(c)}&{day(c)}" for c in "BCDEFGH"]], size=8, wrap=True, valign="TOP")
    s.height(r, 24); s.height(r + 1, 72); s.line(f"B{r + 1}:H{r + 1}", bottom=1).line(f"B{r}:H{r + 1}", cols=1)
    s.rule(f"B{r}:H{r + 1}", f"=MONTH(B${r})<>MONTH(첫날)", color="#B9BEC6", bg="#FAFAFA")
    s.rule(f"B{r}:H{r + 1}", f"=B${r}=TODAY()", bg="#FFF3D6")
    s.rule(f"B{r}:H{r + 1}", f'=ISNUMBER(SEARCH("행사 |",B${r + 1}))', bg="soft")
    s.rule(f"B{r}:H{r}", f"=OR(COLUMN(B{r})>=7,COUNTIF(휴일!$A$5:$A$60,B${r})>0)", color="#A8261D")
s.put("B19", "'목록' 시트에 쓰면 여기에 나타납니다. 색이 깔린 날은 행사가 있는 날입니다.", size=8, color="muted")
s.protect("B5:H17", "목록에서 만들어지는 달력입니다. '목록' 시트를 고쳐 주세요")
b.save(outdir(), "content_calendar")
