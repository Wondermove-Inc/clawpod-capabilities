"""지저분한 CSV → 정제 데이터 + 정제 기록 + 원본 보존 + 요약 보고 (theme: plum).

    python3 sample_cleaning.py out.xlsx [input.csv]      # CSV를 안 주면 가상의 법인카드 내역을 만들어 쓴다
원칙: 전부 글자로 읽는다 → 규칙마다 고친 값을 기록한다 → 지운 행은 이유와 함께 남긴다 → 모르면 고치지 않고 '확인 필요'로 둔다
→ 원본 = 정제 + 제외가 건수와 금액 모두 맞는지 수식으로 보인다.
"""
import datetime as dt, random, re, sys, unicodedata
import pandas as pd
from xlkit import *


def make_messy(path):
    random.seed(11)
    depts = {"영업1팀": ["영업1팀"] * 9 + ["영업 1팀", "영업일팀"], "영업2팀": ["영업2팀"] * 9 + ["영업 2팀"], "마케팅팀": ["마케팅팀"] * 8 + ["마케팅", " 마케팅팀"], "연구개발팀": ["연구개발팀"] * 7 + ["R&D팀", "연구 개발팀"], "인사총무팀": ["인사총무팀"] * 8 + ["총무팀"], "재무팀": ["재무팀"]}
    kinds = {"식대·회의": (["한솥밥상", "카페 모리", "더담백", "김가네 분식"], 9, 160), "출장·교통": (["코레일", "SR", "카카오T", "대한항공"], 9, 420), "소모품": (["오피스마트", "알파문구", "쿠팡"], 8, 240), "구독료": (["노션", "피그마", "AWS"], 40, 900), "접대비": (["수담정", "이화원"], 90, 480), "교육": (["패스트러닝", "한국생산성본부"], 80, 650)}
    w = {"영업1팀": 5, "영업2팀": 4, "마케팅팀": 3, "연구개발팀": 3, "인사총무팀": 2, "재무팀": 1}
    out, no = [], 40211
    for _ in range(412):
        d = random.choices(list(w), w.values())[0]
        k = random.choices(list(kinds), [5, 4, 3, 1.5, 1.2 if "영업" in d else .3, .8])[0]
        shops, lo, hi = kinds[k]
        day = dt.date(2026, 7, 1) + dt.timedelta(random.randrange(153))
        amt = round(random.triangular(lo, hi, lo * 1.6), 1) * 1000 * (1 + (day.month - 7) * .05)
        amt, no = int(round(amt, -2)), no + random.randrange(3, 40)
        ds = random.choices([day.isoformat(), day.strftime("%Y.%m.%d"), day.strftime("%Y/%m/%d"), day.strftime("%Y%m%d"), f"{day.month}월 {day.day}일", str((day - dt.date(1899, 12, 30)).days)], [80, 6, 5, 3, 3, 3])[0]
        am = random.choices([str(amt), f"{amt:,}", f"{amt:,}원", f"￦{amt:,}", f" {amt} "], [78, 12, 5, 3, 2])[0]
        out.append([f"A{no}", ds, random.choice(depts[d]), random.choice(shops), random.choices([k, k.replace("·", ","), k + " "], [92, 4, 4])[0], am, random.choice(["1204", "3377", "5810"])])
    for x in random.sample(out[20:], 4):  # 승인 취소는 음수로 다시 내려온다
        out.append([x[0] + "C", x[1], x[2], x[3], x[4], "(" + re.sub(r"[^\d]", "", x[5]) + ")", x[6]])
    for x in random.sample(out, 9):
        out.insert(random.randrange(len(out)), list(x))
    out[37][2], out[120][2], out[211][1], out[300][5] = "", "", "미상", "확인중"
    out[88][5] = "8,740,000"
    pd.DataFrame(out, columns=["승인번호", "사용일", "부서", "사용처", "계정", "금액", "카드"]).to_csv(path, index=False, encoding="cp949")


def read_text(path):
    for enc in ("utf-8-sig", "cp949"):
        try:
            return pd.read_csv(path, dtype=str, keep_default_na=False, encoding=enc), enc
        except UnicodeDecodeError:
            pass


def to_date(s, year=2026):
    s = s.strip()
    for pat, f in ((r"(\d{4})[-./](\d{1,2})[-./](\d{1,2})", lambda m: dt.date(*map(int, m.groups()))), (r"(\d{4})(\d\d)(\d\d)", lambda m: dt.date(*map(int, m.groups()))),
                   (r"(\d{1,2})월 ?(\d{1,2})일", lambda m: dt.date(year, int(m[1]), int(m[2]))), (r"4\d{4}", lambda m: dt.date(1899, 12, 30) + dt.timedelta(int(m[0])))):
        m = re.fullmatch(pat, s)
        if m:
            try:
                return f(m)
            except ValueError:
                return None


def to_won(s):
    t = re.sub(r"[₩￦원,\s]", "", s)
    m = re.fullmatch(r"\((\d+)\)|(-?\d+)", t)
    return None if not m else -int(m[1]) if m[1] else int(m[2])


out = sys.argv[1]
src = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(out)[0] + "_원본.csv"
if len(sys.argv) < 3:
    make_messy(src)
raw, enc = read_text(src)

# ── 정제: 규칙 하나가 함수 하나, 바뀐 값은 모두 log에 ─────────────────────────────────────────────────────
DEPT = {"영업일팀": "영업1팀", "마케팅": "마케팅팀", "R&D팀": "연구개발팀", "총무팀": "인사총무팀"}
RULES = {"R1": ("공백·전각 문자", "앞뒤 공백과 전각 문자를 없앰"), "R2": ("날짜 형식", "여러 표기를 날짜 값으로 통일. '7월 3일'은 2026년으로 읽음"), "R3": ("금액 형식", "￦·원·쉼표를 떼고 숫자로. (괄호)는 취소이므로 음수"),
         "R4": ("부서 이름", "옛 이름과 띄어쓰기를 현행 조직도 이름으로"), "R5": ("계정 이름", "'식대,회의' 같은 구분 기호를 '·'로"), "R6": ("중복 행", "승인번호와 모든 값이 같은 행은 첫 행만 남기고 제외"),
         "R7": ("읽을 수 없는 값", "추측하지 않고 비워 둔 뒤 확인 필요로 표시"), "R8": ("이상치", "같은 계정 중앙값의 10배가 넘으면 고치지 않고 확인 필요로 표시")}
log, clean, state, seen = [], [], [], {}
note = lambda rule, line, col, a, b: log.append([rule, RULES[rule][0], line, col, a, b])
for i, r in enumerate(raw.itertuples(index=False), 2):  # 2 = CSV에서 첫 자료 행
    v, flags = {}, []
    for col, x in zip(raw.columns, r):
        y = unicodedata.normalize("NFKC", x).strip() if col != "금액" else x.strip()
        if y != x:
            note("R1", i, col, x, y)
        v[col] = y
    key = tuple(v.values())
    if key in seen:
        note("R6", i, "행 전체", f"승인번호 {v['승인번호']}", f"제외({seen[key]}행과 같음)")
        state.append(("중복 제외", to_won(v["금액"]) or 0))
        continue
    seen[key] = i
    d, a = to_date(v["사용일"]), to_won(v["금액"])
    for col, new, rule in (("사용일", d, "R2"), ("금액", a, "R3")):
        if new is None:
            note("R7", i, col, v[col], "비움")
            flags.append(f"{col} 확인")
        elif str(new) != v[col]:
            note(rule, i, col, v[col], str(new) if rule == "R2" else f"{new:,}")
    dep = DEPT.get(v["부서"].replace(" ", ""), v["부서"].replace(" ", ""))
    if not dep:
        note("R7", i, "부서", "(빈칸)", "미지정")
        flags.append("부서 확인")
    elif dep != v["부서"]:
        note("R4", i, "부서", v["부서"], dep)
    acc = v["계정"].replace(",", "·")
    if acc != v["계정"]:
        note("R5", i, "계정", v["계정"], acc)
    state.append(("정제", a or 0))
    clean.append([v["승인번호"], d, dep or "미지정", v["사용처"], acc, a, v["카드"], flags, i])
med = pd.DataFrame({"k": [c[4] for c in clean], "v": [c[5] or 0 for c in clean]}).groupby("k")["v"].median()
for c in clean:
    if (c[5] or 0) > 10 * med[c[4]]:
        note("R8", c[8], "금액", f"{c[5]:,}", "그대로 둠")
        c[7].append("금액 확인")
    c[7] = ", ".join(c[7]) or "정상"
clean.sort(key=lambda c: (c[1] is None, c[1] or dt.date.max, c[0]))
log.sort(key=lambda x: (x[0], x[2]))

# ── 통합 문서 ───────────────────────────────────────────────────────────────────────────────────────────
bk = Book("plum", "법인카드 사용내역 정리", org="해솔테크 재무팀")
s = bk.sheet("요약", one_page=True, colw=13)
u = bk.sheet("사용 분석", one_page=True, colw=13)
bk.data("정제 데이터", "카드", [Col("승인번호"), Col("사용일", fmt=DATE), "부서", "사용처", "계정", Col("금액", fmt=WON), Col("카드", align="center"), "점검", Col("원본 행", fmt="0", align="center")], clean, note="정제가 끝난 자료입니다. 분석은 이 시트만 읽습니다.")
bk.data("정제 기록", "기록", [Col("규칙", align="center"), "내용", Col("원본 행", fmt="0", align="center"), "열", "원래 값", "고친 값"], log, note="고치거나 뺀 값은 하나도 빠짐없이 여기 있습니다.", grow=False)
bk.data("원본", "원본", [Col("원본 행", fmt="0", align="center"), *raw.columns, Col("처리 결과", align="center"), Col("금액(숫자로 읽음)", fmt=WON)],
        [[i, *r, *st] for i, (r, st) in enumerate(zip(raw.itertuples(index=False, name=None), state), 2)], note=f"{os.path.basename(src)} ({enc})을 글자 그대로 옮겼습니다. 오른쪽 두 열만 덧붙인 것입니다.", grow=False)

s.title("법인카드 사용내역 정리 결과", sub=f"2026년 7~11월 승인 내역 · 원본 파일 {os.path.basename(src)}", meta="해솔테크 재무팀")
N, X = "COUNT(원본_원본행)", 'COUNTIF(원본_처리결과,"중복 제외")'
flag = '(COUNTA(카드_점검)-COUNTIF(카드_점검,"정상"))'
s.message([f'="원본 "&TEXT({N},"#,##0")&"행 중 중복 "&{X}&"행을 빼고 "&TEXT(COUNTA(카드_승인번호),"#,##0")&"행으로 정리했습니다"',
           f'="사람이 확인해야 할 행은 "&{flag}&"건입니다. 추측으로 채우지 않고 아래 목록에 남겼습니다."'])
s.kpis([dict(label="정제 후 금액", value="=SUM(카드_금액)", fmt='#,##0,"천원"', deltas=[("원본 대비", "=SUM(카드_금액)/SUM(원본_금액숫자로읽음)-1", UP_PCT.replace("▲", "+").replace("▼", "−"))]),
        dict(label="고친 값", value="=COUNTA(기록_규칙)", fmt='#,##0"건"', deltas=[("원본 전체 칸 중", f"=COUNTA(기록_규칙)/({N}*{len(raw.columns)})", PCT)]),
        dict(label="제외한 행", value=f"={X}", fmt='#,##0"행"', deltas=[("전체 행 중", f"={X}/{N}", PCT)]),
        dict(label="확인 필요", value=f"={flag}", fmt='#,##0"건"', deltas=[("이 중 금액 문제", '=COUNTIF(카드_점검,"*금액*")', '0"건"')])])
s.section("원본과 정제 결과가 맞는지", "차이는 0이어야 합니다")
s.table([Col("구분", 3), Col("원본", 2, WON), Col("제외(중복)", 2, WON), Col("정제 데이터", 2, WON), Col("차이", 1, "#,##0;-#,##0;0", strong=True), Col("결과", 2, kind="status")],
        [["행 수", f"={N}", f"={X}", "=COUNTA(카드_승인번호)", "=E{r}-G{r}-I{r}", '=IF(K{r}=0,"● 정상","● 확인")'],
         ["금액 합계(원)", "=SUM(원본_금액숫자로읽음)", '=SUMIFS(원본_금액숫자로읽음,원본_처리결과,"중복 제외")', "=SUM(카드_금액)", "=E{r}-G{r}-I{r}", '=IF(K{r}=0,"● 정상","● 확인")']])
with s.beside():
    s.section('="날짜와 금액 표기가 고친 값의 "&TEXT((COUNTIF(기록_규칙,"R2")+COUNTIF(기록_규칙,"R3"))/COUNTA(기록_규칙),"0%")', "건", at=1, span=7)
    s.table([Col("규칙", align="center"), Col("내용", 2), Col("건수", 1, "#,##0", strong=True), Col("처리 방법", 3, wrap=True)], [[k, a, f"=COUNTIF(기록_규칙,B{{r}})", b] for k, (a, b) in RULES.items()], row_h=30)
    s.top()
    # 확인 필요 목록: 점검 열이 정상이 아닌 행을 순서대로 끌어온다
    c = bk.calc()
    k = c.table([Col("순번", fmt="0"), Col("행 위치", fmt="0")], [[n + 1, f'=IFERROR(SMALL(INDEX(((카드_점검<>"정상")*(카드_점검<>"")=0)*10^6+ROW(카드_점검)-ROW(INDEX(카드_점검,1))+1,0),{n + 1}),"")'] for n in range(8)])
    g = lambda n, col: f'=IF(N({k.cell(n, 1)})>={10 ** 6},"",IF(INDEX({col},{k.cell(n, 1)})="","(비움)",INDEX({col},{k.cell(n, 1)})))'
    s.section("확인이 필요한 행", "원본 행 번호로 찾습니다", at=9, span=4)
    s.table([Col("원본 행", fmt="0", align="center"), Col("부서"), Col("금액", 1, "#,##0", align="right"), Col("확인할 것")], [[g(n, x) for x in ("카드_원본행", "카드_부서", "카드_금액", "카드_점검")] for n in range(8)], at=9, row_h=30)

# ── 사용 분석 ───────────────────────────────────────────────────────────────────────────────────────────
DEPTS, ACC, MON = ["영업1팀", "영업2팀", "마케팅팀", "연구개발팀", "인사총무팀", "재무팀", "미지정"], ["식대·회의", "출장·교통", "소모품", "구독료", "접대비", "교육"], [7, 8, 9, 10, 11]
u.title("부서·계정별 사용 분석", sub="정제 데이터 기준 · 취소 금액은 빼고 계산", meta="단위: 천원")
mt = c.table(["월", *[Col(a, fmt=THOUSAND) for a in ("합계",)]], [[f"{m}월", f"=SUMIFS(카드_금액,카드_사용일,\">=\"&DATE(2026,{m},1),카드_사용일,\"<\"&DATE(2026,{m + 1},1))"] for m in MON])
rk = bk.ranking("카드_사용처", "SUMIFS(카드_금액,카드_사용처,{k})", top=8)
u.message([f'="가장 많이 쓴 곳은 "&{rk.names[0]}&"("&TEXT({rk.values[0]}/10000,"#,##0")&"만 원), 상위 8곳이 전체의 "&TEXT(({"+".join(rk.values)})/SUM(카드_금액),"0%")&"입니다"',
           f'="확인이 안 끝난 금액 "&TEXT(SUMIFS(카드_금액,카드_점검,"<>정상")/10000,"#,##0")&"만 원이 섞여 있습니다. 월별 최고치와 "&{rk.names[0]}&" 1위는 이 금액을 확인한 뒤 확정해야 합니다."'])
with u.beside():
    u.chart(mt.col(0), [dict(name="사용액", ref=mt.col(1))], focus="max", title=f'="월별 사용액: "&INDEX({mt.col(0)},MATCH(MAX({mt.col(1)}),{mt.col(1)},0))&"이 가장 많다"', note="천원", at=1, span=6, rows=11, fmt="#,##0,")
    u.top()
    u.chart(rk.names, [dict(name="사용액", ref=rk.values)], focus=0, title="사용처 상위 8곳", note="천원", at=7, span=6, rows=11, kind="bar", fmt="#,##0,", gap=35)
u.section("부서와 계정의 교차표", "천원 · 색이 진할수록 큰 금액")
cr = u.table([Col("부서", 2, strong=True), *[Col(a, 1, THOUSAND) for a in ACC], Col("합계", 1, THOUSAND, strong=True), Col("비중", 2, PCT0, bar=True), Col("건수", 1, "#,##0")],
             [[d, *[f"=SUMIFS(카드_금액,카드_부서,$B{{r}},카드_계정,{L(4 + j)}${u.r})" for j in range(len(ACC))], "=SUM(D{r}:I{r})", "=J{r}/SUM(카드_금액)", "=COUNTIF(카드_부서,$B{r})"] for d in DEPTS],
             total=["합계", *[f"=SUM({L(4 + j)}{{f}}:{L(4 + j)}{{l}})" for j in range(7)], "=SUM(K{f}:K{l})", "=SUM(M{f}:M{l})"])
u.heat(f"D{cr.first}:I{cr.last}")
u.notes(["금액이 비어 있는 행은 0으로 계산됩니다. 새 부서 이름이 생기면 교차표에 행을 추가해야 하며, 합계가 요약의 금액과 다르면 빠진 부서가 있다는 뜻입니다."])

bk.save(out)
