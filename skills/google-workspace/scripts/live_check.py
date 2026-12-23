"""실제 계정에서 한 번 하는 확인(references/live_check.md)의 요청 파일을 만든다.

    python3 live_check.py <출력 폴더> <내 메일 주소>
    python3 live_check.py <출력 폴더> <내 메일 주소> <created.json> <시트 ID> [got.json]    # 프레젠테이션을 만든 뒤
모든 일정은 내일이고, 이름은 [확인용]으로 시작한다. 지울 일정의 번호를 끝에 출력한다.
"""
import contextlib, datetime as dt, io, json, sys, time
import gcal, gmail
from gdocs import Doc
from gkit import args, outdir, write
from gsheets import DATE, WON, Book, spark
from gslides import Deck

out, me = outdir(), args(2)
if not me: sys.exit(__doc__)
quiet = lambda: contextlib.redirect_stdout(io.StringIO())

if args(3):
    d = Deck("[확인용] 덱", created=args(3))
    d.cover("확인용", "글꼴과 줄바꿈을\n확인합니다", "제목은 Noto Sans KR이어야 합니다", "지워도 되는 파일", notes="노트 1: 표지에서 할 말")
    p = d.slide("연결된 차트와 표가 보여야 합니다", "확인", "자료: [확인용] 시트", notes="노트 2: 차트를 설명할 말")
    p.linked_chart(40, 104, 380, 240, args(4), 1001)
    p.table(450, 104, 230, ["항목", "값"], [["막대", "3개"], ["선", "얇은 사각형"]], hi_col=1)
    d.save(out, "live_deck", got=args(5))
    sys.exit()

state = out / "live_run.json"  # 다시 실행해도 같은 날짜와 번호: 앞서 만든 일정을 잃어버리지 않는다
if not state.exists(): write(state, {"day": str(dt.date.today() + dt.timedelta(days=1)), "run": int(time.time())})
saved = json.loads(state.read_text(encoding="utf-8"))
tomorrow, run = dt.date.fromisoformat(saved["day"]), saved["run"]
doc = Doc("[확인용] 문서")
doc.masthead("확인용", "스타일과 칩이 보여야 합니다", [("사람 칩", f"@[나]({me})"), ("날짜 칩", f"<{tomorrow}>")])
doc.h1("제목 1은 14pt 굵게"); doc.p("본문은 **굵게**와 [링크](https://example.com)를 씁니다. 줄이 바뀔 때 한국어 단어가 가운데에서 끊기는지 봅니다. " * 3)
doc.table(["할 일", "상태"], [["색이 있는 드롭다운", "[[진행 중]]"], ["다른 값 고르기", "[[예정]]"]], widths=[4, 1.4]); doc.checks(["체크박스", ["하위 항목"]])
with quiet(): doc.save(out, "live_doc")

form = Doc("[확인용] 양식")
form.p("{{거래처}} 귀하"); form.table(["품목", "수량", "금액"], [["{{품목.이름}}", "{{품목.수량}}", "{{품목.금액}}"], ["합계", "", "{{합계}}"]]); form.p("담당 {{담당}}")
with quiet(): form.save(out, "live_form")
write(out / "live_form.data.json", {"거래처": "누리로지스틱스", "합계": "355,000", "담당": "한지민", "품목": [{"이름": "상자", "수량": 500, "금액": "310,000"}, {"이름": "테이프", "수량": 50, "금액": "45,000"}]})

b = Book("[확인용] 시트")
s, o = b.sheet("요약", cols=[120, 120, 240, 300], rows=40), b.sheet("기록", cols=[110, 120, 110, 110], rows=100, freeze=4)
b.name("기준일", "요약!D2")
o.title("기록", "마지막 행 아래에 한 줄이 더 들어가야 합니다", at="A1")
o.grid("A4", ["날짜", "항목", "금액", "상태"], [[tomorrow - dt.timedelta(days=i), x, v, st] for i, (x, v, st) in enumerate((("교통", 32000, "완료"), ("회의", 54000, "진행 중"), ("비품", 21000, "지연")))], fmt=[DATE, None, WON], name="확인기록",
       types={"날짜": "date", "항목": ["교통", "회의", "비품"], "금액": "money", "상태": {"완료": "good", "진행 중": "info", "지연": "bad"}})
o.rule("A5:C100", '=AND($A5<>"",$A5<기준일)', bg="soft")  # 다른 시트의 칸을 보는 규칙
s.title("요약", "막대와 차트가 보이고, 기록에 행을 더하면 바뀌어야 합니다", at="A1"); s.put("D2", tomorrow, num=DATE)
s.put("A4", [["항목", "금액", "비교"]] + [[x, f'=SUMIF(기록!$B$5:$B$100,A{5 + i},기록!$C$5:$C$100)', "=" + spark(f"B{5 + i}", "bar", b.t["accent"], max="MAX($B$5:$B$7)")] for i, x in enumerate(("교통", "회의", "비품"))]).fmt("B5:B7", num=WON)
s.chart("A9", "COLUMN", "항목별 금액", "A4:A7", [("B4:B7", "accent")], size=(520, 260), labels=[0])
with quiet(): b.save(out, "live_sheet")

base = {"번호": run, "날짜": tomorrow.isoformat(), "Meet": True}
events = {"meet": gcal.build("meeting", {**base, "시작": "07:00", "분": 10, "이름": "[확인용] Meet"}),
          "repeat": gcal.build("weekly-meeting", {**base, "시작": "07:15", "분": 10, "이름": "[확인용] 매주, 둘째 주는 쉼", "Meet": False, "끝": (tomorrow + dt.timedelta(days=21)).isoformat(), "휴일": [(tomorrow + dt.timedelta(days=7)).isoformat()], "공휴일": False}),
          "focus": gcal.build("focus-time", {**base, "시작": "07:30", "분": 10, "일": " [확인용]", "반복": False}),
          "away": gcal.build("vacation", {**base, "일수": 1})}
for name, (items, _) in events.items():
    for e in items:
        e["reminders"] = {"useDefault": False, "overrides": []}
        if name == "away": e["summary"] = "[확인용] 부재중"; e["start"]["dateTime"], e["end"]["dateTime"] = (f"{tomorrow}T07:4{m}:00+09:00" for m in (5, 9))
        for key in ("focusTimeProperties", "outOfOfficeProperties"):
            if key in e: e[key]["autoDeclineMode"] = "declineNone"  # 확인하는 동안 진짜 초대를 거절하지 않게
    write(out / f"live_{name}.json", items)

text = "안녕하세요.\n\n일시 | 1월 5일(화) 10:00\n장소 | 3층 회의실\n\n| 할 일 | 담당 | 기한 |\n| 표가 휴대전화에서도 읽히는지 | 나 | 오늘 |\n\n- 목록 하나\n- 목록 둘"
for name, subject in (("mail", "[확인용] 바로 보낸 메일"), ("draft", "[확인용] 초안에서 보낸 메일")):
    write(out / f"live_{name}.json", {"compose": {"to": [me], "subject": subject, "html": gmail.render(text), "text": gmail.plain(text)}})

print("만든 파일:", ", ".join(sorted(p.name for p in out.glob("live_*.json"))))
print("일정 번호(지울 때 씀):")
for name, (items, _) in events.items(): print(f"  {name:7} {items[0]['id']}")
