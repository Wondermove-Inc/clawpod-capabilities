"""붙여 넣기만 하는 주문 장부: 쇼핑몰에서 내려받은 자료를 원본에 이어 붙이면 수식이 정리하고 집계까지 끝낸다 (theme: works).

    python3 sample_live.py out.xlsx
한 번만 정리하면 되는 파일은 sample_cleaning.py(파이썬 정제 + 변경 기록), 매주 새 행이 붙는 파일은 이 방식. 가상의 주문.
"""
import random, sys
from xlkit import *

random.seed(5)
ITEMS = {"원두 200g": 12000, "원두 1kg": 42000, "드립백 10입": 15000, "콜드브루 1L": 13000, "머그컵": 18000}
SHOPS = [("스마트스토어", 5), ("스마트 스토어", 1), ("쿠팡", 4), ("COUPANG", 1), ("자사몰", 3), ("자사몰 ", 1)]
rows = []
for i in range(320):
    d, (item, price), qty = random.randint(1, 330), random.choice(list(ITEMS.items())), random.choice([1, 1, 1, 2, 2, 3, 5])
    y, mo, day = 2026, (d - 1) // 30 + 1, (d - 1) % 30 % 28 + 1
    date = random.choices([f"{y}-{mo:02d}-{day:02d}", f"{y}.{mo}.{day}.", f"{y}/{mo:02d}/{day:02d}", int(f"{y}{mo:02d}{day:02d}")], [70, 12, 10, 8])[0]
    amt = price * qty
    rows.append([f"ORD-{52000 + i}", date, random.choices([s for s, _ in SHOPS], [w for _, w in SHOPS])[0], item, qty, random.choices([amt, f"{amt:,}원", f"₩{amt:,}"], [82, 12, 6])[0]])
rows += random.sample(rows, 6)
rows[40][1], rows[90][5], rows[150][2] = "날짜 미정", "문의", "11번가"

bk = Book("works", "주문 장부", org="느린아침 커피")
s = bk.sheet("요약", one_page=True, colw=13)
mp = bk.sheet("이름 정리", cols=5, colw=[24, 24, 8, 24, 20])
raw = bk.data("원본", "원본", ["주문번호", "주문일", "판매처", "상품", "수량", "결제금액"], rows, capacity=5000, note="쇼핑몰에서 받은 자료를 고치지 않고 이어 붙입니다.")

mp.title("이름 정리표", sub="원본에 새 표기가 나오면 빈 줄에 추가합니다")
names = mp.table(["원본 표기", Col("정리한 이름", style="K 입력", align="left")], [["스마트스토어"] * 2, ["스마트 스토어", "스마트스토어"], ["쿠팡"] * 2, ["COUPANG", "쿠팡"], ["자사몰"] * 2] + [[None, None]] * 10)

v = bk.derive("정리", "정리", raw, [(Col("주문일", fmt=DATE), clean_date("{주문일}")), ("판매처", clean_map("{판매처}", names.block())), ("상품", clean_text("{상품}")),
                                  (Col("수량", fmt="#,##0"), clean_num("{수량}")), (Col("금액", fmt="#,##0"), clean_num("{결제금액}"))],
              key="주문번호", skip="MATCH({주문번호},{주문번호:all},0)<{n}")
D, A, SH, IT = v["주문일"], v["금액"], v["판매처"], v["상품"]

c = bk.calc()
month = lambda i: f"EDATE(이번달,{i})"
c.put(c.r, 1, "이번 달"), c.put(c.r, 2, f"=DATE(YEAR(MAX({D})),MONTH(MAX({D})),1)", fmt=MONTH)
bk.name_ref("이번달", c.addr(c.r, 2)); c.r += 2
S = lambda i, extra="": f'SUMIFS({A},{D},">="&{month(i)},{D},"<"&{month(i + 1)}{extra})'
m = c.table([Col("월", fmt=MONTH), "매출"], [[f"={month(i - 11)}", f'=IF(B{{r}}<DATE(YEAR(MIN({D})),MONTH(MIN({D})),1),"",{S(i - 11)})'] for i in range(12)])
shop, item = bk.ranking(SH, f"SUMIFS({A},{SH},{{k}})", top=5), bk.ranking(IT, f"SUMIFS({A},{IT},{{k}})", top=6)
drop = f"({S(0)}/{S(-1)}-1)"
check = f'(COUNTIF({D},"확인")+COUNTIF({A},"확인")+COUNTIF({SH},"미분류")+{v.overflow})'

s.title("주문 현황", sub='=TEXT(이번달,"yyyy년 m월")&"까지 · 원본에 붙인 행이 바로 반영됩니다"', meta="느린아침 커피")
s.message([f'=TEXT(이번달,"m월")&" 매출 "&TEXT({S(0)}/10000,"#,##0")&"만 원, 지난달보다 "&TEXT(ABS({drop}),"0%")&IF({drop}>=0," 늘었습니다"," 줄었습니다")',
           f'="가장 큰 판매처는 "&{shop.names[0]}&"("&TEXT({shop.values[0]}/SUM({A}),"0%")&")입니다. 사람이 볼 행은 "&{check}&"건입니다."'])
s.kpis([dict(label="이번 달 매출(원)", value="=" + S(0), fmt="#,##0", deltas=[("지난달 대비", "=" + drop, UP_PCT)]), dict(label="누적 매출(원)", value=f"=SUM({A})", fmt="#,##0"),
        dict(label="주문", value=f'=COUNTIF({v["처리"]},"사용")', fmt='#,##0"건"')])
with s.beside():
    s.chart(m.col(0), [dict(name="매출", ref=m.col(1))], cat_fmt="yy.m", focus=-1, title="월별 매출", note="천원", at=1, span=7, rows=11, fmt="#,##0,")
    s.top()
    s.chart(item.names, [dict(name="매출", ref=item.values)], kind="bar", focus=0, title=f'="가장 많이 팔린 상품: "&{item.names[0]}', note="천원", at=8, span=5, rows=11, fmt="#,##0,")
with s.beside():
    s.section("판매처별", "원", at=1, span=6)
    s.table([Col("판매처", 2, strong=True), Col("매출", 2, WON), Col("비중", 2, PCT0, bar=True)], [["=" + a, "=" + b, f'=IF({b}="","",{b}/SUM({A}))'] for a, b in zip(shop.names, shop.values)])
    s.top()
    s.section("원본이 빠짐없이 들어왔는지", "행", at=8, span=5)
    s.table([Col("구분", 3), Col("행 수", 1, "#,##0"), Col("확인", 1, kind="status")], [
        ["원본", f'=COUNTA({raw["주문번호"]})+{v.overflow}', None], ["중복이라 뺀 행", f'=COUNTIF({v["처리"]},"중복")', None], ["집계에 쓴 행", f'=COUNTIF({v["처리"]},"사용")', '=IF(L{r}+L%d=L%d,"● 정상","● 확인")' % (s.r + 2, s.r + 1)],
        ["준비한 범위를 넘어 빠진 행", f"={v.overflow}", '=IF(L{r}=0,"● 정상","● 확인")'], ["날짜·금액을 못 읽은 행", f'=COUNTIF({D},"확인")+COUNTIF({A},"확인")', '=IF(L{r}=0,"● 정상","● 확인")'], ["정리표에 없는 판매처", f'=COUNTIF({SH},"미분류")', '=IF(L{r}=0,"● 정상","● 확인")']], at=8)
s.notes(["'확인'으로 나온 행은 '정리' 시트에서 걸러 보고 원본의 그 행을 고칩니다. 못 읽은 날짜·금액은 합계에서 빠집니다.", f"수식은 원본 {v.capacity:,}행까지 이어져 있습니다. 넘으면 위 표와 원본 시트에 빠진 행 수가 나오니, 지난 자료를 새 파일로 나눕니다."])

bk.save(sys.argv[1])
