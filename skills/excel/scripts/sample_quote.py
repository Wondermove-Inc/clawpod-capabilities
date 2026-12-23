"""견적서와 거래명세서: 같은 품목 입력에서 두 장의 A4 인쇄 서식이 나온다 (theme: civic).

    python3 sample_quote.py out.xlsx
'입력'에서 거래처와 품목·수량만 고르면 단가·공급가액·세액·한글 금액이 채워진다. 가상의 회사와 단가.
"""
import datetime as dt, sys
from xlkit import *

LINES = 10
bk = Book("civic", "견적서", org="다온오피스 주식회사")
q = bk.sheet("견적서", cols=12, colw=[5, 8, 8, 9, 9, 7, 8, 6.5, 5.5, 10.5, 12.5, 11], landscape=False, one_page=True)
d = bk.sheet("거래명세서", cols=12, colw=[5, 8, 8, 9, 9, 7, 8, 6.5, 5.5, 10.5, 12.5, 11], landscape=False, one_page=True)
i = bk.sheet("입력", cols=8, colw=[7, 13, 9, 9, 13, 42, 7, 14], landscape=False)
p = bk.data("단가표", "단가", [Col("품목코드"), Col("품명"), Col("규격"), Col("단위"), Col("단가", fmt=WON)], [
    ["DK-120", "전동 높이조절 책상", "1200×700, 듀얼 모터", "대", 389_000], ["DK-160", "전동 높이조절 책상", "1600×800, 듀얼 모터", "대", 468_000], ["CH-310", "메시 사무용 의자", "요추 지지, 4D 팔걸이", "개", 247_000],
    ["CH-120", "회의용 의자", "적층형, 패브릭", "개", 89_000], ["PT-140", "흡음 파티션", "1400×1200, PET 펠트", "장", 118_000], ["ST-300", "이동식 3단 서랍", "중앙 잠금", "개", 132_000], ["TB-240", "회의 테이블", "2400×1200, 배선 덮개", "대", 720_000],
    ["LK-900", "철제 캐비닛", "900×450×1850", "대", 275_000], ["SV-010", "배송·조립", "수도권, 1일 기준", "식", 450_000], ["SV-020", "기존 가구 폐기", "1톤 기준", "식", 180_000]], title="단가표", note="2026년 하반기 공급 단가(부가세 별도).")

# ── 입력 ────────────────────────────────────────────────────────────────────────────────────────────────
i.title("견적 입력", sub="노란 칸만 채우면 견적서와 거래명세서가 완성됩니다", meta="단가는 '단가표'에서 가져옵니다")
base = i.r + 1
fields = [("견적번호", "Q-2026-1187"), ("견적일", dt.date(2026, 12, 14)), ("납품일", dt.date(2027, 1, 11)), ("유효기간(일)", 30), ("거래처명", "이음테크 주식회사"), ("담당자", "총무팀 문가람 과장"), ("납품 장소", "서울 성동구 성수이로 88, 6층"), ("결제 조건", "납품 후 15일 이내 계좌이체"), ("비고", "기존 가구 1톤 폐기 포함, 야간 반입 가능")]
i.section("1. 거래 정보")
pos = {}
for k, v in fields:
    i.put(i.r, 1, k, "K 지표명", span=2, indent=0)
    i.put(i.r, 3, v, "K 입력", span=4, fmt=DATE if isinstance(v, dt.date) else None, h="left", indent=1)
    pos[k] = i.addr(i.r, 3)
    i.height(i.r, 22)
    i.r += 1
i.space(10)
i.section("2. 품목", "품명은 목록에서 고릅니다. 남는 줄은 비워 둡니다")
items = [("DK-160", 24), ("CH-310", 24), ("PT-140", 18), ("ST-300", 24), ("TB-240", 2), ("CH-120", 16), ("SV-010", 2), ("SV-020", 1)] + [(None, None)] * (LINES - 8)
look = lambda col: f'=IF(C{{r}}="","",INDEX(단가_{col},MATCH(C{{r}},단가_품목코드,0)))'
t = i.table([Col("번호", align="center"), Col("품목코드", style="K 입력", align="center"), Col("수량", style="K 입력"), Col("할인율", style="K 입력"), Col("단가", 1, WON), Col("품명·규격"), Col("단위", align="center"), Col("금액", 1, WON)],
            [[n + 1, code, qty, 0.05 if code in ("DK-160", "CH-310") else None, look("단가"), '=IF(C{r}="","",INDEX(단가_품명,MATCH(C{r},단가_품목코드,0))&" / "&INDEX(단가_규격,MATCH(C{r},단가_품목코드,0)))', look("단위"), '=IF(C{r}="",0,D{r}*ROUND(F{r}*(1-E{r}),-1))'] for n, (code, qty) in enumerate(items)],
            total=["합계", None, None, None, None, None, None, "=SUM(I{f}:I{l})"])
for r in range(t.first, t.last + 1):
    i.ws[f"E{r}"].number_format = PCT0
dv = DataValidation(type="list", formula1="단가_품목코드", allow_blank=True)
i.ws.add_data_validation(dv)
dv.add(f"C{t.first}:C{t.last}")
i.notes(["할인율은 비워 두면 0%입니다. 할인한 단가를 10원 단위로 반올림한 뒤 수량을 곱하므로, 견적서의 수량 × 단가와 공급가액이 늘 같습니다."])
SUP, VAT = t.cell("total", 7), f"ROUND({t.cell('total', 7)}*0.1,0)"
bk.name_ref("공급가액", SUP)
OURS = [("등록번호", "128-87-04512"), ("상호", "다온오피스 주식회사"), ("대표자", "서다온  (인)"), ("주소", "경기 하남시 미사대로 520, A동 1207호"), ("업태·종목", "도소매 / 사무용 가구"), ("전화", "031-790-1180")]


def form(s, name, intro, date_label, date_key, foot):
    """제목 → 공급받는 자·공급자 → 합계 금액 → 품목 표 → 조건·서명. 두 서식이 같은 골격을 쓴다."""
    t0 = bk.t
    line = ("thin", t0["line"])
    s.title(name)
    top = s.r
    left = [("문서번호", "=" + pos["견적번호"]), (date_label, "=" + pos[date_key]), ("담당", "=" + pos["담당자"]), ("납품 장소", "=" + pos["납품 장소"])]
    s.put(top, 1, "=" + pos["거래처명"], "K 구역", span=4, size=13), s.put(top, 5, "귀중", "K 본문", size=11, h="left")
    s.border(top, 1, 5, bottom=("medium", t0["dark"]))
    for n, (a, b) in enumerate(left, 1):
        s.put(top + n, 1, a, "K 주석", span=2)
        s.put(top + n, 3, b, "K 본문", span=3, fmt='yyyy"년" m"월" d"일"' if n == 2 else None, wrap=True, size=9.5)
    s.put(top + 5, 1, intro, "K 주석", span=5)
    s.put(top, 6, "공\n급\n자", "K 표머리", rows=6, wrap=True)
    for n, (a, b) in enumerate(OURS):
        s.put(top + n, 7, a, "K 주석", span=2, fill=t0["soft"], indent=1), s.put(top + n, 9, b, "K 본문", span=4, indent=1, bold=a == "상호", size=9.5)
        s.border(top + n, 7, 6, bottom=line)
    s.border(top, 6, 7, top=("medium", t0["dark"])), s.border(top + 5, 6, 7, bottom=("medium", t0["dark"]))
    for n in range(6):
        s.height(top + n, 26)
    s.r = top + 6
    s.space(14)
    s.put(s.r, 1, "합계 금액", "K 구역", span=2, fill=t0["tint"], indent=1, size=11)
    s.put(s.r, 3, f'="일금 "&{hangul_amount(f"(공급가액+{VAT})")}&"원정"', "K 본문", span=6, fill=t0["tint"], size=11, bold=True, h="left")
    s.put(s.r, 9, f"=공급가액+{VAT}", "K 숫자", span=4, fill=t0["tint"], size=16, bold=True, fmt='"₩ "#,##0', color=t0["accent"], indent=1)
    s.height(s.r, 40)
    s.border(s.r, top=("medium", t0["dark"]), bottom=("medium", t0["dark"]))
    s.r += 1
    s.put(s.r, 1, "공급가액과 부가가치세(10%)를 더한 금액입니다.", "K 주석", span=12, h="right")
    s.r += 1
    s.space(8)
    I = lambda n, c: t.cell(n, c)
    pick = lambda n, x: f'=IF({I(n, 1)}="","",{x})'
    tab = s.table([Col("No", align="center"), Col("품명", 3), Col("규격", 3), Col("수량", 1, "#,##0"), Col("단위", align="center"), Col("단가", 1, WON), Col("공급가액", 1, WON, strong=True), Col("세액", 1, WON)],
                  [[pick(n, n + 1), pick(n, f"INDEX(단가_품명,MATCH({I(n, 1)},단가_품목코드,0))"), pick(n, f"INDEX(단가_규격,MATCH({I(n, 1)},단가_품목코드,0))"), pick(n, I(n, 2)), pick(n, I(n, 6)),
                    pick(n, f"ROUND({I(n, 4)}*(1-{I(n, 3)}),-1)"), pick(n, I(n, 7)), pick(n, f"ROUND({I(n, 7)}*0.1,0)")] for n in range(LINES)],
                  total=[None, "합계", None, None, None, None, "=SUM(L{f}:L{l})", "=SUM(M{f}:M{l})"], row_h=25)
    for r in range(tab.first, tab.last + 1):
        s.ws[f"F{r}"].alignment = Alignment(horizontal="left", vertical="center", indent=1, shrink_to_fit=True)
    for n, (a, b) in enumerate(foot):
        s.put(s.r, 1, a, "K 주석", span=2, fill=t0["soft"], indent=1), s.put(s.r, 3, b, "K 본문", span=10, indent=1, size=9.5, wrap=True)
        s.border(s.r, bottom=line, **({"top": line} if n == 0 else {}))
        s.height(s.r, 24)
        s.r += 1
    return tab


form(q, "견   적   서", "아래와 같이 견적합니다.", "견적일", "견적일", [
    ("유효기간", f'="견적일부터 "&{pos["유효기간(일)"]}&"일 ("&TEXT({pos["견적일"]}+{pos["유효기간(일)"]},"yyyy-mm-dd")&"까지)"'), ("납품 예정", f'=TEXT({pos["납품일"]},"yyyy년 m월 d일")&", 설치와 조립 포함"'), ("결제 조건", "=" + pos["결제 조건"]), ("비고", "=" + pos["비고"])])
form(d, "거 래 명 세 서", "아래와 같이 납품합니다.", "거래일", "납품일", [("결제 조건", "=" + pos["결제 조건"]), ("입금 계좌", "한빛은행 402-118-553201 (예금주 다온오피스 주식회사)"), ("비고", "=" + pos["비고"])])
d.space(10)
d.put(d.r, 1, "위 물품을 틀림없이 받았습니다.", "K 본문", span=6), d.put(d.r, 7, "인수일", "K 주석", h="right"), d.put(d.r, 8, "20    .    .    .", "K 본문", span=2, h="center"), d.put(d.r, 10, "인수자", "K 주석", h="right"), d.put(d.r, 11, "(인)", "K 본문", span=2, h="right")
d.height(d.r, 32)
d.r += 1

bk.save(sys.argv[1])
