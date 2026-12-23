"""Receipts and card slips -> fields, friendly arithmetic notes, 경비정산 workbook. Used by ocr.py.

One receipt = {"쪽", "종류", "가맹점", "사업자번호", "일시", "항목": [{"품명", "수량", "단가", "금액"}], "공급가액", "부가세", "면세",
"합계", "통화", "결제", "카드", "승인번호", "계정", "용도", "메모"}. 통화 null = not known, kept out of the won total. What the paper does not show stays null and is named in the notes.
"포함": true counts a receipt that looks like a duplicate, false leaves one out."""
import datetime, re

from reading import box, rows_of
from sheets import kit
from table_to_docx import num

ASK = ("가맹점", "일시", "합계")
# marks as printed → currency. ¥ alone may be yen or yuan, $ alone is taken as US dollars
CUR = [("USD", r"US\$|USD|(?<![A-Z])\$"), ("EUR", r"€|EUR\b|EURO\b"), ("GBP", r"£|GBP"), ("JPY", r"JPY|円|(?<=\d)\s?エン"), ("CNY", r"CNY|RMB|人民币|元"), ("HKD", r"HK\$|HKD"), ("TWD", r"NT\$|TWD"), ("SGD", r"S\$|SGD"), ("AUD", r"A\$|AUD"),
       ("CAD", r"C\$|CAD"), ("THB", r"฿|THB|บาท"), ("VND", r"₫|VND|đồng"), ("PHP", r"₱|PHP"), ("INR", r"₹|INR"), ("MYR", r"MYR|\bRM(?=\s?\d)"), ("IDR", r"IDR|\bRp(?=\s?\d)"), ("CHF", r"CHF")]
SIGN = r"(?:US\$|HK\$|NT\$|[SAC]\$|USD|EUR|JPY|GBP|CNY|RMB|HKD|TWD|SGD|AUD|CAD|VND|THB|PHP|INR|MYR|IDR|CHF|KRW|RM|Rp|[$€¥￥£₩฿₫₱₹\\])"
MONEY = re.compile(rf"(?:[-△]\s?(?={SIGN}))?(?:{SIGN}\s?)?(?:[-△](?=\d))?\d[\d,]*(?:\.\d{{1,2}})?(?=\s?(?:원|円|元|€)|\s|$|\))")
TOTALS = (r"SUMME|合計|合计|总计|総計|총\s*합\s*계|합\s*계(?:\s*금\s*액)?|총\s*액|총\s*금\s*액|Grand\s*Total|(?<!Sub)(?<!Sub )(?<!Sub-)Total", r"결제\s*금액|승인\s*금액|받을\s*금액|청구\s*금액|판매\s*금액|취소\s*금액", r"^\s*금\s*액")
NET = r"공\s*급\s*가\s*액?|(?<!비)과\s*세\s*(?:물품\s*가?\s*액?|금액|매출|액)?(?=[\s:*-]|$)|(?<!세)물품가액"
TAX, FREE = r"부\s*가\s*세(?:액)?|(?<![과면])세\s*액|VAT", r"면\s*세\s*(?:물품\s*가?\s*액?|금액|매출|액)"
END = re.compile(rf"^\W*(?:{NET}|{TAX}|{FREE}|소\s*계|Sub[\s-]*total|Zwischensumme|小計|小计|MwSt|USt|{TOTALS[0]}|{TOTALS[1]})", re.I)
# a line that is no article: its name is one of these and nothing else
PLAIN = re.compile(r"\W*(?:.*(?:카드|페이|Pay)(?:\s*\(.*\))?|현금(?:영수증)?|할부|일시불|받은\s*(?:금액|돈)|거스름(?:돈)?|잔\s*돈|(?:카드|승인|사업자|전화|가맹점|단말기?|영수증|주문|테이블|좌석)\s*번호|(?:적립|잔여|누적|가용)\s*포인트|포인트\s*(?:적립|잔액)|수량|단가|상품명|품명|금액|대표자?|주소|전화|TEL|일시|거래일시?|원거래일|환율.*|VISA|Master(?:\s?card)?|AMEX|JCB|No\.?)\W*", re.I)
MINUS = re.compile(r"할인|쿠폰|포인트|에누리|감액|D/?C\b|coupon|discount", re.I)
EXTRA = re.compile(r"봉사료|서비스\s*(?:료|차지)|Service|배달\s*(?:비|팁|료)|포장\s*(?:비|용기)|통행료|심야\s*할증", re.I)  # added to the articles below the subtotal
FUEL = re.compile(r"주유\s*량|충전\s*량|수량\s*\(L\)|이동\s*거리|단가\s*\(", re.I)
KIND = [("식비", r"김밥|식당|한식|국밥|분식|치킨|피자|버거|갈비|초밥|스시|국수|냉면|족발|도시락|반점|푸드|키친|맛집"), ("회의·다과", r"카페|커피|베이커리|제과|스타벅스|투썸|이디야|메가|빵|디저트|Cafe|Coffee"),
        ("교통비", r"택시|철도|코레일|KTX|SRT|버스|항공|주차|하이패스|렌터카"), ("차량유지비", r"주유|충전소|세차|카센터|타이어"), ("숙박비", r"호텔|모텔|리조트|펜션|숙박|Hotel"),
        ("소모품·사무용품", r"문구|오피스|다이소|알파|마트|편의점|GS25|CU|이마트|홈플러스|쿠팡"), ("도서·교육", r"서점|문고|서적|교육|학원")]


def tax_id(n):
    """Checksum of a Korean business number."""
    d = [int(c) for c in re.sub(r"\D", "", str(n))]
    if len(d) != 10:
        return False
    s = sum(a * b for a, b in zip(d, (1, 3, 7, 1, 3, 7, 1, 3, 5))) + d[8] * 5 // 10
    return (10 - s % 10) % 10 == d[9]


def amount(t):
    t = re.sub(rf"{SIGN}|\*|\s", "", t or "", flags=re.I)
    if re.fullmatch(r"-?\d{1,3}(?:\.\d{3})*,\d{2}", t):  # 1.234,50 as printed in Europe
        t = t.replace(".", "").replace(",", ".")
    v = num(t)
    return int(v) if v is not None and v == int(v) and "." not in t else v


def currency(lines):
    """The money of a receipt, from every engine's reading: one that drops ¥ is not alone. -> (code or None, remark)"""
    say = [t for l in lines for t in (l["text"], l.get("second") or "", l.get("third") or "")]
    full = "\n".join(say)
    figures = [t for t in say if re.search(r"\d", t) and len(re.sub(r"[^가-힣ぁ-んァ-ヶ一-鿿]", "", t)) < 14]
    n = {c: sum(bool(re.search(p, t)) for t in figures) for c, p in CUR}
    yen = sum(bool(re.search(r"[¥￥]", t)) for t in figures)
    won = sum(bool(re.search(r"₩|KRW|\d\s?원", t)) for t in figures) + 2 * bool(re.search(r"\d{3}-\d{2}-\d{5}|부\s*가\s*세|공\s*급\s*가", full))
    best = max(n, key=n.get)
    if yen and yen >= max(n[best], won):
        japan = re.search(r"[ぁ-んァ-ヶ]|円|JPY|領収|税|駅|丁目|Tokyo|Osaka|Japan", full, re.I)
        china = re.search(r"CNY|RMB|元|人民币|微信|支付宝|Alipay|WeChat|小票|China|Shanghai|Beijing", full, re.I)
        return ("CNY", "") if china and not japan else ("JPY", "") if japan else (None, "¥ 표시: 엔(JPY)인지 위안(CNY)인지 정해야 함")
    if n[best] and (n[best] > won or not won):
        return best, ""
    words = [l["text"] for l in lines if re.search(r"[^\W\d_]{2}", l["text"])]
    if won or words and sum(bool(re.search(r"[가-힣]{2}", t)) for t in words) >= .6 * len(words) and not n[best]:
        return "KRW", ""
    return None, "통화를 알 수 없음"


def when(t):
    m = re.search(r"(?<!\d)((?:19|20)\d\d|\d\d)\s?[-./년]\s?(\d{1,2})\s?[-./월]\s?(\d{1,2})(?!\d)", t)
    if not m and (c := re.search(r"(?<!\d)(20[0-3]\d)(0[1-9]|1[0-2])([0-3]\d)(?!\d)", t)):  # 03-20130713-000386   16:33
        h = re.search(r"([01]\d|2[0-3]):([0-5]\d)", t)
        return f"{c[1]}-{c[2]}-{c[3]}" + (f" {h[0]}" if h else "")
    if not m and (c := re.search(r"(?<!\d)(\d{1,2})([./])(\d{1,2})\2(20\d\d)(?!\d)", t)) and (c[2] == "." or (int(c[1]) > 12) != (int(c[3]) > 12)):  # 11.10.2026 is 11 October
        d, mo = (int(c[1]), int(c[3])) if c[2] == "." or int(c[1]) > 12 else (int(c[3]), int(c[1]))
        h = re.search(r"([01]?\d|2[0-3]):([0-5]\d)", t[c.end():])
        return f"{c[4]}-{mo:02d}-{d:02d}" + (f" {int(h[1]):02d}:{h[2]}" if h else "") if 1 <= mo <= 12 and 1 <= d <= 31 else None
    if not m or not (1 <= int(m[2]) <= 12 and 1 <= int(m[3]) <= 31):
        return None
    y = int(m[1])
    y += (2000 if y <= datetime.date.today().year % 100 + 1 else 1900) if y < 100 else 0
    h = re.match(r"\s?일?\D{0,7}(\d{1,2}):(\d{2})", t[m.end():])
    return f"{y}-{int(m[2]):02d}-{int(m[3]):02d}" + (f" {int(h[1]):02d}:{h[2]}" if h else "")


def is_slip(p):
    """Is this page one or more receipts? Then its sums are the receipt's own, not a list's."""
    t = " ".join(l["text"] for l in p["lines"])
    return len(p["lines"]) < 220 and bool(re.search(r"영\s*수\s*증|매출\s*전표|승인\s*번호|거스름|일시불|할부|받을\s*금액|현금영수증|receipt|Quittung|Kasse|\bBon\b|Beleg|領収|レシート|收据|小票|\bCASH\b|\bCHANGE\b|VISA|Master", t, re.I)) and bool(re.search(r"합\s*계|총\s*액|금\s*액|total|Summe|合\s*計|合计|总计", t, re.I)) and not re.search(r"거\s*래\s*명\s*세|세\s*금\s*계\s*산\s*서|견\s*적\s*서|계\s*약\s*서|내역서|대\s*장", t)


def slips(p):
    """The receipts of one picture, each as rows of lines: side by side or one above the other."""
    L = [l for l in p["lines"] if l["text"] != "[?]"]
    sign = lambda S: bool(re.search(r"합\s*계|총\s*액|받을|결제\s*금액|total|summe|合計|合计", " ".join(l["text"] for l in S), re.I)) and len(S) >= 6
    B = {id(l): box(l) for l in L}
    for x in sorted({b[2] for b in B.values()}):  # a strip no line crosses, with a total on either side
        left, right = [l for l in L if B[id(l)][2] <= x + 1], [l for l in L if B[id(l)][0] > x]
        if len(left) + len(right) == len(L) and sign(left) and sign(right) and min(B[id(l)][0] for l in right) - x > .5 * (B[id(right[0])][3] - B[id(right[0])][1]):
            return [r for S in (left, right) for r in slips(dict(p, lines=S))]
    rows = rows_of(L)
    text = [" ".join(l["text"] for l in r) for r in rows]
    shops = [i for i, t in enumerate(text) if re.search(r"\d{3}-\d{2}-\d{5}", t)]
    for a, b in zip(shops, shops[1:]):
        total = [i for i in range(a, b) if re.search(TOTALS[0], text[i], re.I)]
        if total:
            top = lambda i: min(B[id(l)][1] for l in rows[i])
            low = lambda i: max(B[id(l)][3] for l in rows[i])
            at = max(range(total[-1] + 1, b + 1), key=lambda i: top(i) - low(i - 1))
            return [rows[:at], *slips(dict(p, lines=[l for r in rows[at:] for l in r]))]
    return [rows]


def drafts(p):
    out = [draft(rows, p["no"]) for rows in slips(p)]
    for r in out:
        r.pop("_줄")
    return out


def draft(rows, page):
    """A first version from the engines' lines. The agent compares it with the picture."""
    cur, remark = currency([l for r in rows for l in r])
    ids = [[l["id"] for l in r] for r in rows]
    rows = [[l["text"] for l in r] for r in rows]
    text = [" ".join(r) for r in rows]
    full = "\n".join(text)
    r = dict(쪽=page, 종류="취소" if re.search(r"취\s*소|환\s*불|반\s*품", "\n".join(text[:3])) or re.search(r"(?:카드|거래|승인|결제)\s*취\s*소", full) else "카드전표" if re.search(r"전\s*표", full) else "영수증", 가맹점=None, 사업자번호=None, 일시=None, 항목=[], 공급가액=None, 부가세=None, 면세=None, 합계=None, 통화=cur, 결제=None, 카드=None, 승인번호=None, 계정="", 용도="", 메모=remark, _줄={})

    def after(pattern, take=max):
        got = []
        for i, t in enumerate(text):
            m = re.search(pattern, t, re.I)
            if m:
                v = [(amount(w), i) for w in MONEY.findall(t[m.end():])]
                got += [x for x in v if x[0] is not None][-1:]
        return take(got) if got else (None, None)
    biz = re.findall(r"\d{3}-\d{2}-\d{5}", full)
    r["사업자번호"] = next((b for b in biz if tax_id(b)), biz[0] if biz else None)
    days = [(w, t) for t in text if (w := when(t)) and not re.search(r"원\s*거래|유효|까지|이내", t)]
    r["일시"] = next((w for w, _ in days if ":" in w), days[0][0] if days else None)
    for k, pat in (("공급가액", NET), ("부가세", TAX), ("면세", FREE)):
        r[k] = after(pat, lambda v: v[0])[0]
    for pat in TOTALS:
        v, at = after(pat, lambda v: max(v, key=lambda x: abs(x[0])))
        if v is not None:
            r["합계"], r["_줄"]["합계"] = v, ids[at][-1]
            break
    # how it was paid: one or several means
    ways = []
    paid_from = next((i for i, t in enumerate(text) if re.search(TOTALS[0], t, re.I) or re.search(TOTALS[1], t, re.I)), 0)  # 교통카드 충전 above the total is an article
    for t in text[paid_from:]:
        m = re.match(rf"\W*(?:결제\s*(?:수단|방법)?\s*[:：]?\s*)?((?:신용|체크)?\s?카드\s*\(([가-힣A-Za-z]+)\)|[가-힣A-Za-z]{{0,8}}\s?카드|현\s?금(?!\s*영)|(?:네이버|카카오|삼성|토스|제로|애플)\s?페이|상품권|계좌\s?이체|포인트\s*(?:결제|사용)|VISA|Master(?:card)?|AMEX|JCB|CASH)\s*[:：]?\s*({MONEY.pattern})?", t, re.I)
        if m and not re.match(r"\W*(?:카드|현\s?금)\s*(?:번호|영수증)", t):
            name = f"{m[2]}카드" if m[2] else re.sub(r"\s", "", m[1])
            ways.append((name, amount(m[3]) if m[3] else None))
    named = [(n, v) for n, v in ways if not re.fullmatch(r"(?:신용|체크)?카드", n)] or ways
    paid = [(n, v) for n, v in ways if v]
    if len(paid) > 1 and r["합계"] is not None and abs(sum(v for _, v in paid) - r["합계"]) < .01 * abs(r["합계"]) + 1:
        r["결제"] = " + ".join(f"{n} {v:,}" for n, v in paid)
    elif named:
        r["결제"] = named[0][0]
    elif re.search(r"현금\s*영수증|현\s*금", full):
        r["결제"] = "현금"
    else:
        m = re.search(r"([가-힣A-Za-z]{2,6}\s?카드)", re.sub(r"신용\s?카드|체크\s?카드|카드\s?(?:번호|사|종류)", " ", full))
        r["결제"] = m[1].replace(" ", "") if m else None
    m = re.search(r"\d{4}[-\s]?[\d*]{4}[-\s]?[\d*]{4}[-\s]?(\d{3,4})", full)
    r["카드"] = m[1] if m and "*" in m[0] else None
    m = re.search(r"승\s*인\s*(?:번\s*호|No\.?)?\s*[:：]?\s*([A-Z]{0,3}\d{5,12})(?!\d)", full)
    r["승인번호"] = m[1] if m else None
    m = re.search(r"(?:가맹점\s*명?|상\s*호)\s*[:：\s]\s*(\S.*)", full)
    top = next((t for t in text[:5] if re.search(r"[가-힣A-Za-z]{2}", t) and not re.search(r"영\s*수\s*증|전\s*표|고객용|매출|주문|취\s*소|24\s*시\s*간|연\s*중|\d{3}-\d|receipt|quittung|領収|レシート|小票", t, re.I)), None)
    r["가맹점"] = (m[1] if m else top or "").strip() or None

    # articles: below the column heads when there are some, else between the shop's lines and the totals
    head = next((i for i, t in enumerate(text) if len(re.findall(r"상\s*품|품\s*명|품\s*목|수\s*량|단\s*가|금\s*액|\bQty\b|\bItem\b", t, re.I)) >= 2), None)
    fuel, done = {}, False
    for i, cells in enumerate(rows):
        if head is not None and i <= head:
            continue
        if FUEL.match(re.sub(r"^\W+", "", text[i])):
            fuel["단가" if re.search("단가", text[i]) else "수량"] = next((v for v in map(amount, cells[1:][::-1]) if v is not None), None)
            continue
        if END.search(text[i]):
            done = done or bool(r["항목"]) or head is not None
            continue
        if done and not EXTRA.search(text[i]):
            continue  # below the totals only 봉사료 and the like still belong to the sum
        if when(text[i]) or re.search(r"\d{3}-\d{2}-\d{5}|\d{2,4}-\d{3,4}-\d{4}|\*{3}", text[i]):
            continue
        if len(cells) < 3 and (m := re.match(rf"(.*?[가-힣A-Za-z)\]].*?)((?:\s+{MONEY.pattern})+)\s*$", text[i])):  # one box over name and figures
            cells = [m[1], *MONEY.findall(m[2])]
        v, name = amount(cells[-1]), re.sub(r"^\*|\s*[xX×]\s*\d+$", "", cells[0]).strip()
        if len(cells) < 2 or v is None or not re.search(r"[가-힣A-Za-z]{2}", name) or PLAIN.fullmatch(name) and not (v < 0 and MINUS.search(name)):
            continue
        mid = [x for x in map(amount, cells[1:-1]) if x is not None]
        n = re.search(r"\s(\d{1,3})$|[xX×]\s*(\d{1,3})$", cells[0]) if not mid else None
        qty = next((x for x in mid if isinstance(x, int) and 0 < abs(x) < 1000 and (len(mid) > 1 or x != v)), None) or (int(n[1] or n[2]) if n else None)
        unit = next((x for x in mid[::-1] if x is not qty and x != 0), None)
        if qty is None and unit is not None and unit == v:
            qty = 1
        r["항목"].append(dict(품명=re.sub(r"\s\d{1,3}$", "", name) if n and n[1] else name, 수량=qty, 단가=unit if unit is not None else (round(v / qty) if qty and v % qty == 0 else None), 금액=v))
        r["_줄"][f"항목{len(r['항목'])}"] = [j for j, c in zip(ids[i], rows[i]) if amount(c) is not None] or ids[i][-1:]
    for x in r["항목"]:
        t = re.search(r"\s(\d{1,3})$", x["품명"])
        if t and x["수량"] in (None, int(t[1])) and x["단가"] and abs(int(t[1]) * x["단가"] - x["금액"]) < .02:  # Stadtplan 1 | 7.95 | 7.95
            x["품명"], x["수량"] = x["품명"][:t.start()], int(t[1])
        if x["수량"] is None and x["금액"] and fuel.get("수량") and fuel.get("단가") and abs(fuel["수량"] * fuel["단가"] - x["금액"]) < 2:
            x["수량"], x["단가"] = fuel["수량"], fuel["단가"]
    r["계정"] = next((k for k, pat in KIND if re.search(pat, r["가맹점"] or "", re.I)), "")
    return r


def money(v, r):
    cur = r.get("통화", "KRW") or "통화?"
    return f"{v:,}원" if cur == "KRW" else f"{cur} {v:,}" if v == int(v) else f"{cur} {v:,.2f}"


def check(r):
    """Notes in plain Korean. Notes, nothing more: a receipt that does not add up is still a receipt."""
    out, w = [], lambda v: money(v, r)
    off = lambda a, b, tol=0: abs(a - b) > tol + .005
    if not r.get("통화", "KRW"):
        out.append("통화를 정해야 함(원화 합계에 넣지 않음)" + (f": {r['메모']}" if r.get("메모") else ""))
    lack = [k for k in ASK if r.get(k) in (None, "")]
    if lack:
        out.append("비어 있음: " + ", ".join(lack))
    s, v, f, t = (r.get(k) for k in ("공급가액", "부가세", "면세", "합계"))
    if None not in (s, v, t) and off(s + v + (f or 0), t):
        out.append(f"공급가액 {w(s)} + 부가세 {w(v)}" + (f" + 면세 {w(f)}" if f else "") + f" = {w(s + v + (f or 0))}, 합계는 {w(t)}")
    elif None not in (s, v) and s and abs(v / s - .1) > .02:
        out.append(f"부가세 {w(v)}이 공급가액 {w(s)}의 10%가 아님")
    items = [x.get("금액") for x in r.get("항목") or []]
    if items and None not in items and t is not None and off(sum(items), t):
        out.append(f"품목을 더하면 {w(round(sum(items), 2))}, 합계는 {w(t)}")
    for x in r.get("항목") or []:
        if None not in (x.get("수량"), x.get("단가"), x.get("금액")) and off(x["수량"] * x["단가"], x["금액"], 0 if x["수량"] == int(x["수량"]) else 1):
            out.append(f"{x['품명']}: {x['수량']} × {x['단가']:,} ≠ {x['금액']:,}")
        elif x.get("수량") is None and None not in (x.get("단가"), x.get("금액")) and x["단가"] != x["금액"]:
            out.append(f"{x['품명']}: 수량을 못 읽었거나 단가에 붙어 읽힘 (단가 {x['단가']:,} ≠ 금액 {x['금액']:,})")
    if r.get("종류") == "취소" and (t or 0) > 0:
        out.append("취소·환불 영수증인데 합계가 양수임. 정산에서는 빼야 하면 합계를 음수로 적는다")
    if r.get("사업자번호") and not tax_id(r["사업자번호"]):
        out.append(f"사업자번호 {r['사업자번호']}의 검증 숫자가 맞지 않음")
    d = day(r)
    if d and d > datetime.date.today():
        out.append(f"날짜 {d}가 오늘보다 뒤임")
    return out


def mark(p, line, settled):
    """Receipt arithmetic back to the lines of the page: what does not add up goes to the top of the contact sheet."""
    for rows in slips(p):
        r = draft(rows, p["no"])
        for n in check(r):
            at = [r["_줄"].get("합계")] if re.search("합계는", n) else next((r["_줄"].get(f"항목{k}", []) for k, x in enumerate(r["항목"], 1) if n.startswith(f"{x['품명']}:")), []) if "≠" in n else []
            for i in filter(None, at):
                if not settled(line(i)):
                    line(i)["why"], line(i)["rank"] = f"계산이 안 맞음 ({n})", 0


def day(r):
    try:
        return datetime.date.fromisoformat((r.get("일시") or "")[:10])
    except ValueError:
        return None


def twins(R):
    """{index: index of the same receipt seen before}. Same approval number and amount, or same shop, minute and amount."""
    seen, out = {}, {}
    for i, r in enumerate(R):
        keys = []
        if r.get("승인번호") and r.get("합계") is not None:
            keys.append(("승인", re.sub(r"\W", "", str(r["승인번호"])), r["합계"]))
        shop = r.get("사업자번호") or r.get("가맹점")
        if shop and r.get("합계") is not None and len(r.get("일시") or "") > 10:
            keys.append(("시각", re.sub(r"\W", "", shop), r["일시"], r["합계"]))
        first = next((seen[k] for k in keys if k in seen), None)
        if first is not None and r.get("포함") is not True:
            a, b = str(R[first].get("승인번호") or ""), str(r.get("승인번호") or "")
            if not (a and b and a != b):
                out[i] = first
                continue
        for k in keys:
            seen.setdefault(k, i)
    return out


def used(R):
    same = twins(R)
    return [r.get("포함") is not False and i not in same for i, r in enumerate(R)]


def notes(R):
    out = [f"영수증 {i} ({r.get('가맹점') or '가맹점 모름'}, {r['쪽']}쪽): {n}" for i, r in enumerate(R, 1) for n in check(r)]
    return out + [f"영수증 {i + 1}({R[i]['쪽']}쪽)은 영수증 {j + 1}({R[j]['쪽']}쪽)과 가게·시각·" + ("승인번호·" if R[i].get("승인번호") else "") + f"금액이 같아 합계에서 뺐음. 따로 산 것이면 '영수증 {i + 1}.포함=예'로 되살린다." for i, j in twins(R).items()]


def totals(R):
    on = [r for r, u in zip(R, used(R)) if u]
    home, abroad = [r for r in on if r.get("통화", "KRW") == "KRW"], [r for r in on if r.get("통화", "KRW") != "KRW"]
    group = lambda key: sorted(((k, sum(r["합계"] or 0 for r in g), len(g)) for k in {key(r) for r in home} for g in [[r for r in home if key(r) == k]]), key=lambda x: -x[1])
    return dict(count=len(R), used=len(on), total=sum(r["합계"] or 0 for r in home), vat=sum(r.get("부가세") or 0 for r in home), kinds=group(lambda r: r.get("계정") or "미분류"),
                months=sorted(group(lambda r: (r.get("일시") or "날짜 없음")[:7])), shops=group(lambda r: r.get("가맹점") or "가맹점 모름")[:8], pay=group(lambda r: pay(r)),
                abroad=sorted((c, round(sum(r["합계"] or 0 for r in g), 2), len(g)) for c in {r.get("통화", "KRW") or "?" for r in abroad} for g in [[r for r in abroad if (r.get("통화", "KRW") or "?") == c]]),
                rows=[[r.get("일시") or "", r.get("가맹점") or "", r.get("계정") or "미분류", pay(r), r.get("합계"), r["쪽"]] for r in on])


def pay(r):
    return (r.get("결제") or "모름") + (f" {r['카드']}" if r.get("카드") and "+" not in (r.get("결제") or "") else "")


def excel(state, path):
    """경비 정산(요약, 살아 있는 수식) · 내역 · 품목 · 확인할 것."""
    x = kit()
    R = state["receipts"]
    same, on = twins(R), used(R)
    T = totals(R)
    bk = x.Book("ledger", "경비 정산")
    s = bk.sheet("경비 정산", landscape=False, one_page=len(R) < 200)
    note = lambda i, r: "; ".join(filter(None, [f"{same[i] + 1}번과 같은 영수증으로 보임" if i in same else "", *check(r), r.get("메모")]))
    order = sorted(range(len(R)), key=lambda i: (R[i].get("일시") or "9999", i))
    rows = []
    for n, i in enumerate(order, 1):
        r = R[i]
        rows.append([n, day(r) or r.get("일시"), r.get("가맹점"), r.get("계정") or "미분류", r.get("용도") or None, pay(r), r.get("공급가액"), r.get("부가세"), r.get("면세"), r.get("합계"), r.get("통화", "KRW") or "?", "포함" if on[i] else "제외", r.get("승인번호"), r.get("사업자번호"), r["쪽"], note(i, r) or None])
    won = "#,##0;[Red]-#,##0" if not T["abroad"] else "#,##0.##;[Red]-#,##0.##"
    d = bk.data("내역", "내역", [x.Col("번호", fmt="0"), x.Col("일자", fmt=x.DATE), "가맹점", "계정", "용도", "결제", x.Col("공급가액", fmt=won), x.Col("부가세", fmt=won), x.Col("면세", fmt=won), x.Col("합계", fmt=won),
                              x.Col("통화", align="center"), x.Col("포함", align="center"), x.Col("승인번호", align="center"), x.Col("사업자번호", align="center"), x.Col("원본 쪽", fmt="0", align="center"), "확인할 것"], rows,
                note="영수증 한 장이 한 줄입니다. 계정·용도·포함을 고치면 정산 시트가 바로 바뀝니다.")
    kinds = list(dict.fromkeys([k for k, *_ in T["kinds"]] + [k for k, _ in KIND] + ["접대비", "통신비", "우편·택배", "미분류"]))
    ws, last = d.ws, d.first + max(500, 2 * len(rows))
    for j, options in ((4, kinds), (12, ["포함", "제외"])):
        v = x.DataValidation(type="list", formula1='"' + ",".join(options)[:250] + '"', allow_blank=True, showErrorMessage=False)
        v.add(f"{x.L(j + 1)}{d.first}:{x.L(j + 1)}{last}")
        ws.add_data_validation(v)
    A, K, D, P = d["합계"], d["계정"], d["일자"], d["결제"]
    only = f'{d["포함"]},"포함",{d["통화"]},"KRW"'
    s.title("경비 정산", sub=f'=TEXT(MIN({D}),"yyyy. m. d.")&" ~ "&TEXT(MAX({D}),"yyyy. m. d.")', meta=state["title"])
    s.kpis([dict(label="정산 금액(원)", value=f'=SUMIFS({A},{only})', fmt="#,##0"), dict(label="영수증", value=f'=COUNTIF({d["포함"]},"포함")', fmt='#,##0"장"'), dict(label="부가세(원)", value=f'=SUMIFS({d["부가세"]},{only})', fmt="#,##0")])
    if T["abroad"]:
        s.section("외화", "원화 합계에 넣지 않음")
        s.table([x.Col("통화", 4, strong=True), x.Col("장수", 3, "#,##0"), x.Col("금액", 5, "#,##0.00")], [[c, f'=COUNTIFS({d["통화"]},B{{r}},{d["포함"]},"포함")', f'=SUMIFS({A},{d["통화"]},B{{r}},{d["포함"]},"포함")'] for c, *_ in T["abroad"]])
    if T["kinds"]:
        s.section("계정별", "원")
        s.table([x.Col("계정", 4, strong=True), x.Col("장수", 2, "#,##0"), x.Col("금액", 3, "#,##0"), x.Col("비중", 3, x.PCT0, bar=True)],
                [[k, f'=COUNTIFS({K},B{{r}},{only})', f'=SUMIFS({A},{K},B{{r}},{only})', f'=IFERROR(SUMIFS({A},{K},B{{r}},{only})/SUMIFS({A},{only}),0)'] for k, *_ in T["kinds"]])
    if len(T["pay"]) > 1:
        s.section("결제 수단별", "원")
        s.table([x.Col("결제", 6, strong=True), x.Col("장수", 2, "#,##0"), x.Col("금액", 4, "#,##0")], [[k, f'=COUNTIFS({P},B{{r}},{only})', f'=SUMIFS({A},{P},B{{r}},{only})'] for k, *_ in T["pay"]])
    if len(R) <= 40:
        s.section("영수증", "원, 외화는 통화 표시")
        L = lambda name, n: f'=IF(INDEX({d[name]},{n})="","",INDEX({d[name]},{n}))'
        s.table([x.Col("일자", 2, "yy. m. d.", align="left"), x.Col("가맹점", 4), x.Col("계정", 2), x.Col("결제", 2), x.Col("금액", 2, "#,##0")],
                [[L("일자", n), L("가맹점", n), L("계정", n), L("결제", n), f'=IF(INDEX({d["포함"]},{n})<>"포함","제외",IF(INDEX({d["통화"]},{n})="KRW",INDEX({A},{n}),INDEX({d["통화"]},{n})&" "&TEXT(INDEX({A},{n}),"#,##0.00")))'] for n in range(1, len(rows) + 1)], total=["합계", None, None, None, "=SUM(L{f}:L{l})"])
    told = notes(R)
    if told:
        s.notes(told[:10] + ([f"그 밖에 {len(told) - 10}건은 내역 시트의 '확인할 것' 열에 있습니다."] if len(told) > 10 else []), title="확인할 것")
    items = [[n, day(R[i]) or None, R[i].get("가맹점"), t.get("품명"), t.get("수량"), t.get("단가"), t.get("금액"), R[i].get("통화", "KRW") or "?"] for n, i in enumerate(order, 1) for t in R[i].get("항목") or []]
    if items:
        bk.data("품목", "품목", [x.Col("번호", fmt="0"), x.Col("일자", fmt=x.DATE), "가맹점", "품명", x.Col("수량", fmt="#,##0"), x.Col("단가", fmt=won), x.Col("금액", fmt=won), x.Col("통화", align="center")], items, note="번호는 내역 시트의 번호입니다.")
    bk.save(path)
