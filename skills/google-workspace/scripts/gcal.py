"""캘린더 일정 묶음을 만들고, 여러 사람의 빈 시간을 찾는다.

    python3 gcal.py list
    python3 gcal.py build weekly-meeting --data d.json --out /workspace/out/events.json
    python3 gcal.py slots --freebusy fb.json --minutes 30 [--hours 09:30-17:30] [--limit 3] [--holidays 2027-02-10,2027-05-04]
d.json 예: {"날짜": "2027-01-04", "시작": "10:00", "분": 40, "이름": "고객지원팀 주간 회의", "참석": ["kim@example.com"], "장소": "5층 회의실 B", "회의실": "<회의실 주소>"}
한국 공휴일(대체공휴일 포함, 2026~2030)은 저절로 건너뛴다. 회사 휴무일은 "휴일": ["2027-02-10"]로 더하고, "공휴일": false면 공휴일에도 잡는다. "반복": false면 되풀이하는 묶음도 한 번만 만든다. fb.json은 calendar.freebusy.query를 outputPath로 저장한 파일.
"""
import argparse, datetime as dt, hashlib, json, pathlib, re, sys
from gkit import call, warn, write

TZ, KST = "Asia/Seoul", dt.timezone(dt.timedelta(hours=9))
DAYS = "월화수목금토일"
# 색: 7 청록 회의 · 3 보라 1:1 · 6 주황 면접 · 8 회색 집중 · 5 노랑 출장 · 10 초록 휴가 · 11 빨강 마감 · 4 분홍 행사 · 9 파랑 교육
# 평일에 걸리는 공휴일(월일). 관공서 공휴일 규정과 대체공휴일. python holidays 0.111(MIT)로 뽑음. 임시공휴일은 없으므로 그때그때 "휴일"로 더한다.
KR = {2026: "0101 0216 0217 0218 0302 0501 0505 0525 0603 0717 0817 0924 0925 1005 1009 1225",
      2027: "0101 0208 0209 0301 0503 0505 0513 0719 0816 0914 0915 0916 1004 1011 1227",
      2028: "0126 0127 0128 0301 0412 0501 0502 0505 0606 0717 0815 1002 1003 1004 1005 1009 1225",
      2029: "0101 0212 0213 0214 0301 0501 0507 0521 0606 0717 0815 0921 0924 1003 1009 1225",
      2030: "0101 0204 0205 0301 0327 0501 0506 0509 0606 0612 0717 0815 0911 0912 0913 1003 1009 1225"}


def holidays(extra=(), public=True):
    out = set(extra)
    return out | {f"{y}-{d[:2]}-{d[2:]}" for y, days in KR.items() for d in days.split()} if public else out


L = lambda head, *items: f"<b>{head}</b><br>" + "<br>".join("- " + i for i in items) + "<br><br>"


def E(summary, desc="", day=0, at=None, minutes=None, color="7", remind=(10,), meet=False, guests=True, days=1, repeat=None, **more):
    """day: 기준 날짜에서 며칠째(영업일이면 "3b"). at이 없으면 종일 일정."""
    return dict(summary=summary, desc=desc, day=day, at=at, minutes=minutes, color=color, remind=remind, meet=meet, guests=guests, days=days, repeat=repeat, more=more)


SETS = {
    "meeting": ("한 번 하는 회의", ["날짜", "시작", "분", "이름"], [
        E("{{이름}}", "<b>정할 것</b><br>{{?정할 것}}<br><br>{{?회의록}}", at="{{시작}}", minutes="{{분}}", meet=True)]),
    "weekly-meeting": ("매주 회의", ["날짜", "시작", "분", "이름"], [
        E("{{이름}}", L("순서", "지난주 약속 확인 (5분)", "숫자와 늦은 일 (10분)", "정할 것 (20분)", "이번 주 약속 정리 (5분)") + L("부탁", "정할 것은 전날 17시까지 회의록 맨 위에 적어 주세요", "정할 것이 없으면 회의를 쉽니다") + "{{?회의록}}", at="{{시작}}", minutes="{{분}}", meet=True, repeat="WEEKLY")]),
    "one-on-one": ("1:1 (격주)", ["날짜", "시작", "이름"], [
        E("1:1 {{이름}}", L("이야기 순서", "요즘 어떤가요", "가져온 이야기", "막힌 일과 도울 일", "다음까지의 약속") + "{{?회의록}}", at="{{시작}}", minutes=30, color="3", meet=True, repeat="WEEKLY;INTERVAL=2", visibility="private")]),
    "interview": ("면접: 준비 · 본 면접 · 평가 모으기", ["날짜", "시작", "분", "이름", "직무"], [
        E("[면접 준비] {{이름}}", L("확인", "이력서와 지난 평가 읽기", "내가 물을 기준 고르기") + "{{?이력서}}", at="{{시작}}-20", minutes=20, color="6"),
        E("[면접] {{직무}} {{이름}}", L("진행", "소개와 순서 안내 (5분)", "기준별 질문 (35분)", "지원자 질문 (8분)", "다음 절차 안내 (2분)") + "{{?평가지}}", at="{{시작}}", minutes="{{분}}", color="6", remind=(30, 10), meet=True),
        E("[평가 모으기] {{이름}}", L("순서", "각자 평가를 먼저 제출", "점수가 다른 기준만 이야기", "추천 여부와 알릴 날 정하기"), at="{{시작}}+{{분}}", minutes=20, color="6", remind=())]),
    "focus-time": ("집중 시간 (매주 반복)", ["날짜", "시작", "분"], [
        E("집중 시간{{?일}}", "", at="{{시작}}", minutes="{{분}}", color="8", remind=(), guests=False, repeat="WEEKLY", eventType="focusTime", focusTimeProperties={"autoDeclineMode": "declineOnlyNewConflictingInvitations", "declineMessage": "집중해서 일하는 시간입니다. 급하면 메신저로 알려 주세요.", "chatStatus": "doNotDisturb"}, transparency="opaque")]),
    "business-trip": ("출장: 이동 · 일정 · 정산", ["날짜", "일수", "이름", "가는 편", "오는 편"], [
        E("[출장] {{이름}}", "가는 편: {{가는 편}}<br>오는 편: {{오는 편}}<br>{{?숙소}}<br>{{?연락처}}", days="{{일수}}", color="5", remind=(900,)),
        E("[출장 정산] {{이름}}", L("제출", "영수증 사진", "교통비와 숙박비", "만난 사람과 다음 할 일 3줄"), day="{{일수}}+2b", at="10:00", minutes=30, color="11", guests=False)]),
    "vacation": ("휴가(부재중, 새 초대 자동 거절)", ["날짜", "일수"], [
        E("휴가", "", at="00:00", minutes="{{일수}}*1440", color="10", remind=(), guests=False, eventType="outOfOffice", outOfOfficeProperties={"autoDeclineMode": "declineOnlyNewConflictingInvitations", "declineMessage": "휴가 중입니다. {{?대신할 사람}}"}, transparency="opaque")]),
    "milestones": ("마감·마일스톤 묶음(알림 포함)", ["이름", "마일스톤"], []),  # 마일스톤: [["요구사항 확정", "2026-11-13"], ...]
    "event-day": ("행사 당일 진행표", ["날짜", "시작", "이름", "장소"], [
        E("[행사] 준비 물품 도착·점검", L("확인", "안내판, 명찰, 다과", "마이크와 화면", "비상 연락처"), at="{{시작}}-180", minutes=60, color="4"),
        E("[행사] 자리 배치와 예행연습", L("확인", "발표 자료 실행", "시작 음악과 조명", "진행자 멘트"), at="{{시작}}-120", minutes=60, color="4"),
        E("[행사] 접수 시작", L("맡은 일", "명단 확인", "명찰 전달", "자리 안내"), at="{{시작}}-30", minutes=30, color="4"),
        E("[행사] {{이름}}", "{{?순서}}", at="{{시작}}", minutes="{{분|120}}", color="4", remind=(1440, 60)),
        E("[행사] 정리와 철수", L("확인", "빌린 물건 반납", "분실물", "남은 물품 수량"), at="{{시작}}+{{분|120}}", minutes=60, color="4"),
        E("[행사] 결과 정리", L("모을 것", "참석 인원, 설문", "쓴 비용", "다음에 바꿀 것 3가지"), day="2b", at="14:00", minutes=60, color="4", meet=True)]),
    "onboarding-30": ("신입 첫 30일", ["날짜", "이름"], [
        E("[입사] {{이름}}님 첫날 안내", L("오늘", "자리와 노트북, 계정", "팀 소개", "점심 같이 먹기") + L("준비", "출입증", "자주 쓰는 문서 주소 모음"), at="10:00", minutes=90, color="9"),
        E("[입사] 첫 주 할 일 정하기", L("정할 것", "이번 주에 끝낼 작은 일 하나", "궁금한 것을 물어볼 짝"), at="14:00", minutes=30, color="9"),
        E("[입사] {{이름}}님 첫 주 돌아보기", L("물어볼 것", "생각과 달랐던 것", "막힌 것", "다음 주에 해 볼 일"), day="4b", at="16:00", minutes=30, color="9"),
        E("[입사] 함께 일하는 팀 인사", L("만날 팀", "우리 팀과 자주 일하는 두세 팀", "서로 부탁하는 일과 연락 방법"), day="6b", at="11:00", minutes=60, color="9"),
        E("[입사] 2주 점검", L("볼 것", "맡은 일의 결과물", "업무 속도와 어려움", "3~4주차 목표"), day="10b", at="16:00", minutes=30, color="9"),
        E("[입사] 30일 돌아보기", L("이야기할 것", "잘한 것 세 가지", "앞으로 석 달 목표", "회사와 팀에 바라는 것"), day="21b", at="15:00", minutes=60, color="9", remind=(1440, 10))]),
    "quarter-review": ("분기 마감·리뷰", ["분기 마지막 날", "이름"], [
        E("[분기 리뷰] {{이름}} 숫자 마감 요청", L("부탁", "각 팀 실적과 비용을 공유 시트에 입력", "빠진 자료는 이유와 날짜를 적기"), day="1b", at="10:00", minutes=30, color="11", guests=False),
        E("[분기 리뷰] 초안 완성", L("넣을 것", "목표 대비 결과", "잘된 것과 안된 것 각 세 가지", "다음 분기 제안"), day="5b", at="17:00", minutes=30, color="11", guests=False),
        E("[분기 리뷰] {{이름}}", L("순서", "숫자 (10분)", "배운 것 (20분)", "다음 분기 목표 정하기 (40분)", "담당과 날짜 (10분)") + "{{?자료}}", day="7b", at="14:00", minutes=80, color="7", remind=(1440, 10), meet=True),
        E("[분기 목표] 확정본 공유", "정한 목표와 담당을 팀 문서와 메일로 알립니다.", day="9b", at="11:00", minutes=30, color="11", guests=False),
        E("[분기 목표] 중간 점검", L("볼 것", "진척과 자신감", "그만둘 일"), day="31b", at="14:00", minutes=60, color="7", meet=True)]),
}


def business(day, n, holidays):
    while n:
        day += dt.timedelta(days=1)
        if day.weekday() < 5 and day.isoformat() not in holidays: n -= 1
    return day


def read_time(s):
    """'14:00' '9:30' '14시' '오후 2시 30분' → '14:00'."""
    m = re.fullmatch(r"\s*(오전|오후)?\s*(\d{1,2})\s*(?::(\d{2})|시(?:\s*(\d{1,2})\s*분|\s*반)?)?\s*", str(s))
    if not m or int(m[2]) > 23: sys.exit(f"시각을 읽지 못했습니다: {s} (예: 14:00)")
    h = int(m[2]) + (12 if m[1] == "오후" and int(m[2]) < 12 else -12 if m[1] == "오전" and int(m[2]) == 12 else 0)
    return f"{h:02d}:{int(m[3] or m[4] or (30 if '반' in str(s) else 0)):02d}"


def read_date(s):
    try: return dt.date.fromisoformat(str(s))
    except ValueError: sys.exit(f"날짜를 읽지 못했습니다: {s} (예: 2027-01-04)")


def build(name, data):
    label, need, items = SETS[name]
    missing, seen = [k for k in need if data.get(k) in (None, "", [])], []
    if missing: sys.exit("아직 모르는 것: " + ", ".join(missing))
    if data.get("시작"): data = {**data, "시작": read_time(data["시작"])}
    def f(s):
        def one(m):
            key, _, default = m[1].partition("|")
            v = data.get(key.lstrip("?"), default)
            if v in (None, "") and not key.startswith("?"): seen.append(key)
            return str(v or "")
        return re.sub(r"\{\{([^{}]+)\}\}", one, s) if isinstance(s, str) else {k: f(v) for k, v in s.items()} if isinstance(s, dict) else s
    calc = lambda s: sum((-1 if sign == "-" else 1) * int(n) for sign, n in re.findall(r"([+-]?)(\d+)", s))
    if name == "milestones":  # 다른 묶음과 같은 d.json을 써도 손님을 부르지 않는다: 초대하려면 "초대": true
        first = read_date(data["마일스톤"][0][1])
        items = [E(f"[마감] {data['이름']}: {t}", "", at=None, color="11", remind=(9540, 900), guests=bool(data.get("초대")), day=(read_date(d) - first).days) for t, d in data["마일스톤"]]
        data = {**data, "날짜": data["마일스톤"][0][1], "장소": None, "회의실": None}
    base = read_date(data["분기 마지막 날"] if name == "quarter-review" else data["날짜"])
    off, out = holidays(data.get("휴일", []), data.get("공휴일", True)), []
    for n, e in enumerate(items):
        day = f(str(e["day"]))
        plain, biz = (day[:-1].rsplit("+", 1) if "+" in day else ("0", day[:-1])) if day.endswith("b") else (day, "0")
        start = business(base + dt.timedelta(days=int(plain)), int(biz), off)
        event = {"summary": f(e["summary"]), "colorId": e["color"], "reminders": {"useDefault": False, "overrides": [{"method": "popup", "minutes": m} for m in e["remind"]]}}
        desc = re.sub(r"(<br>)+$", "", f(e["desc"]))
        if desc: event["description"] = desc
        step = 14 if "INTERVAL=2" in (e["repeat"] or "") else 7
        repeat = e["repeat"] if data.get("반복", True) else None
        if repeat:
            while start.isoformat() in off: start += dt.timedelta(days=step)  # 첫 회가 휴일이면 다음 회부터
        if e["at"]:
            hhmm = f(e["at"]); h, m = map(int, hhmm[:5].split(":"))
            begin = dt.datetime(start.year, start.month, start.day, h, m, tzinfo=KST) + dt.timedelta(minutes=calc(hhmm[5:]))
            size = f(str(e["minutes"])); a, _, b = size.partition("*")
            end = begin + dt.timedelta(minutes=int(a) * int(b or 1))
            event |= {"start": {"dateTime": begin.isoformat(), "timeZone": TZ}, "end": {"dateTime": end.isoformat(), "timeZone": TZ}}
        else:
            event |= {"start": {"date": start.isoformat()}, "end": {"date": (start + dt.timedelta(days=int(f(str(e["days"]))))).isoformat()}, "transparency": "transparent"}
        if repeat:
            last = read_date(data["끝"]) if data.get("끝") else start + dt.timedelta(days=366)
            until = f";UNTIL={last:%Y%m%d}T145959Z" if data.get("끝") else ""
            event["recurrence"] = [f"RRULE:FREQ={repeat}{until};BYDAY={['MO', 'TU', 'WE', 'TH', 'FR', 'SA', 'SU'][start.weekday()]}"]
            skip = [d for d in (start + dt.timedelta(days=step * i) for i in range(1, (last - start).days // step + 1)) if d.isoformat() in off]
            if skip: event["recurrence"].append(f"EXDATE;TZID={TZ}:" + ",".join(f"{d:%Y%m%d}T{begin:%H%M%S}" for d in skip))
        # 같은 묶음을 다시 실행해도 일정이 두 번 생기지 않게 하는 번호: 제목과 시작이 같으면 같다. 일부러 하나 더 만들 때만 "번호"를 바꾼다.
        event["id"] = hashlib.sha256("|".join([name, str(n), event["summary"], str(event["start"]), str(data.get("번호", 1))]).encode()).hexdigest()[:32]
        if e["guests"]:
            if data.get("장소"): event["location"] = data["장소"]
            guests = [{"email": x} for x in data.get("참석", [])] + ([{"email": data["회의실"], "resource": True}] if data.get("회의실") else [])
            if guests: event["attendees"] = guests
            if e["meet"] and data.get("Meet", True): event["conferenceData"] = {"createRequest": {"requestId": event["id"], "conferenceSolutionKey": {"type": "hangoutsMeet"}}}
        out.append({**event, **{k: f(v) for k, v in e["more"].items()}})
    if name == "milestones" and data.get("참석") and not data.get("초대"): warn("마감 일정에는 참석자를 넣지 않았습니다. 부르려면 \"초대\": true")
    return out, sorted(set(seen))


def show(e):
    s, z = e["start"], e["end"]
    if "date" in s:
        a, b = dt.date.fromisoformat(s["date"]), dt.date.fromisoformat(z["date"]) - dt.timedelta(days=1)
        return f"{a}({DAYS[a.weekday()]})" + (f" ~ {b}({DAYS[b.weekday()]})" if b > a else "") + " 종일"
    a, b = dt.datetime.fromisoformat(s["dateTime"]), dt.datetime.fromisoformat(z["dateTime"])
    return f"{a:%Y-%m-%d}({DAYS[a.weekday()]}) {a:%H:%M}~{b:%H:%M}" + (f" (+{(b.date() - a.date()).days}일)" if b.date() > a.date() else "")


def slots(doc, minutes, hours, limit, step=30, lunch="12:00-13:00", off=()):
    """모두 비어 있는 시간. 하루에 하나씩 먼저 고르고, 모자라면 같은 날에서 더 고른다."""
    for key in ("data", "resource"): doc = doc.get(key, doc)
    blind = [k for k, v in doc["calendars"].items() if v.get("errors")]
    t = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(KST)
    busy = [(t(b["start"]), t(b["end"])) for v in doc["calendars"].values() for b in v.get("busy", [])]
    lo, hi = t(doc["timeMin"]), t(doc["timeMax"])
    at = lambda d, s: dt.datetime.combine(d, dt.time.fromisoformat(s), KST)
    days, day = {}, lo.date()
    while day <= hi.date():
        if day.weekday() < 5 and day.isoformat() not in off:
            a, end = at(day, hours[0]), at(day, hours[1])
            lunch_a, lunch_b = (at(day, x) for x in lunch.split("-")) if lunch else (end, end)
            while a + dt.timedelta(minutes=minutes) <= end:
                b = a + dt.timedelta(minutes=minutes)
                if a >= lo and b <= hi and not (a < lunch_b and lunch_a < b) and all(b <= x or a >= y for x, y in busy): days.setdefault(day, []).append((a, b))
                a += dt.timedelta(minutes=step)
        day += dt.timedelta(days=1)
    picks, rank = [], 0
    while len(picks) < limit and any(len(v) > rank for v in days.values()):
        picks += [v[rank * 2 % len(v)] for v in days.values() if len(v) > rank]; rank += 1
    return sorted(set(picks[:limit])), blind


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=["list", "build", "slots"]); p.add_argument("name", nargs="?")
    p.add_argument("--data"); p.add_argument("--out", default="/workspace/out/events.json"); p.add_argument("--freebusy"); p.add_argument("--minutes", type=int, default=30)
    p.add_argument("--hours", default="09:30-17:30"); p.add_argument("--limit", type=int, default=3); p.add_argument("--lunch", default="12:00-13:00"); p.add_argument("--holidays", default="", help="회사 휴무일, 쉼표로 구분")
    a = p.parse_args()
    if a.action == "list":
        for k, (label, need, items) in SETS.items(): print(f"{k:16} {label}  |  필요한 값: {', '.join(need)}")
        return
    if a.action == "slots":
        picks, blind = slots(json.loads(pathlib.Path(a.freebusy).read_text(encoding="utf-8")), a.minutes, a.hours.split("-"), a.limit, lunch=a.lunch, off=holidays(filter(None, a.holidays.split(","))))
        for x, y in picks: print(f"{x.month}월 {x.day}일({DAYS[x.weekday()]}) {x:%H:%M}~{y:%H:%M}\t{x.isoformat()}\t{y.isoformat()}")
        if not picks: print("모두 비어 있는 시간이 없습니다. 기간을 늘리거나 시간대를 넓혀 보세요.")
        if blind: print("! 일정을 볼 수 없는 사람:", ", ".join(blind), "(권한이 없거나 주소가 다름. 이 사람은 비어 있다고 보지 말 것)")
        return
    if a.name not in SETS: sys.exit(f"없는 이름입니다: {a.name}. 있는 것: {', '.join(SETS)}")
    data = json.loads(pathlib.Path(a.data).read_text(encoding="utf-8")) if a.data else {}
    events, missing = build(a.name, data)
    if max(e["start"].get("date", e["start"].get("dateTime", ""))[:4] for e in events) > str(max(KR)): warn(f"공휴일 표는 {max(KR)}년까지입니다. 그 뒤는 \"휴일\"에 적어 주세요.")
    if any(e.get("recurrence") and "UNTIL" not in e["recurrence"][0] for e in events): warn("끝나는 날이 없어 지울 때까지 반복됩니다. \"끝\": \"2027-03-31\"로 정하거나 \"반복\": false로 한 번만 만듭니다.")
    out = pathlib.Path(a.out).resolve(); out.parent.mkdir(parents=True, exist_ok=True)
    try: before = json.loads(out.read_text(encoding="utf-8"))
    except (OSError, ValueError): before = []
    now = {e["id"] for e in events}
    moved = [f"{show(o)} {o['summary']} (id {o['id']})" for o in before if isinstance(o, dict) and o.get("id") and o["id"] not in now and o.get("summary") in {e["summary"] for e in events}]
    if moved: warn("시각이나 번호가 바뀌어 새 일정이 됩니다. 앞의 파일로 이미 넣었다면 그 일정은 캘린더에 남으니 지우세요(calendar.events.delete): " + "; ".join(moved))
    write(out, events)
    off = holidays(data.get("휴일", []), data.get("공휴일", True))
    for e in events: print("-", show(e) + (" (쉬는 날)" if (e["start"].get("date") or e["start"]["dateTime"])[:10] in off else ""), "|", e["summary"], "|", ", ".join(x["email"] for x in e.get("attendees", [])) or "나만", "| 반복" + ("" if "UNTIL" in e["recurrence"][0] else "(끝 없음)") + "".join(", 쉬는 날 빼고: " + ", ".join(f"{int(d[4:6])}/{int(d[6:8])}" for d in x.split(":", 1)[1].split(",")) for x in e["recurrence"][1:]) if e.get("recurrence") else "")
    params = {"calendarId": "primary", "sendUpdates": "all" if any("attendees" in e for e in events) else "none", **({"conferenceDataVersion": 1} if any("conferenceData" in e for e in events) else {})}
    print(call("calendar.events.insert", params=params, inputPath=str(out)))
    if missing: print("! 아직 모르는 것:", ", ".join(missing))


if __name__ == "__main__":
    main()
