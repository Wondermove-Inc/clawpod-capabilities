# What to take from which document

Read the picture yourself (`DIR/쪽그림/001.jpg` is already straight; `zoom` for small print), then let `compare` point at numbers and names no engine saw.

| Document | Fields | Traps |
|---|---|---|
| 영수증·카드전표 | 가맹점, 사업자번호, 일시, 품목(수량·단가·금액), 공급가액, 부가세, 면세, 합계, 결제수단, 카드 끝번호, 승인번호 | 합계 is not 받은 금액 or 거스름돈. 할인 is a negative item. Items may be printed with VAT. 승인번호 is not the 가맹점번호. A cancelled slip (취소) is negative |
| 세금계산서 | 승인번호, 공급자·공급받는자(등록번호, 상호, 성명, 주소, 업태·종목), 작성일자, 공급가액, 세액, 품목, 합계, 영수/청구 | 공급자 is left (red), 공급받는자 right (blue). 월·일 stand in two narrow cells. 영수 = paid, 청구 = due |
| 거래명세서·견적서 | 번호, 날짜, 상대, 품목(규격·단위·수량·단가·금액), 공급가액, 부가세, 합계, 전잔액·입금·총잔액, 유효기간·계좌 | Amounts in Hangul must equal the figure. 반품 is negative. VAT 별도/포함 |
| 사업자등록증 | 등록번호, 법인명/상호, 대표자, 개업연월일, 법인등록번호, 사업장·본점 소재지, 업태, 종목, 발급일, 세무서 | 업태 and 종목 are lists read line by line. 법인등록번호 has 13 digits, 등록번호 10 |
| 명함 | 이름(한글·영문), 직함, 부서, 회사, 휴대폰, 전화, 팩스, 이메일, 주소, 웹 | T/F/M decide which number is which. Letter-spaced names are one word. l/1, O/0 in e-mail: zoom |
| 신분증·통장 (the user's own) | exactly the fields asked for | Put into files and messages only what the task needs; do not repeat 주민등록번호 or full account numbers in chat |
| 신청서·설문 | label → value as filled in, ☑/☐ per option | Empty field = empty. Crossed-out text is not the answer. Count checked and unchecked, not only checked |
| 계약서·공문 | whole text; parties, amounts, dates, 조 numbers | 금액 in Hangul and figures must agree; stamps cover names; 간인 is not text |
| 손글씨·화이트보드 | notes in the writer's order; arrows as → ; colours and circles only when they mean something | Say which words are guesses: `(?)`. Do not smooth the wording |
| 스크린샷 | speaker or label, then text | Buttons and status bar are not content |

## Fields → Excel rows (명함 한 묶음, 사업자등록증 여러 장, 신청서, 세금계산서)

Write one JSON object per page with the keys above (page under `"쪽"`), `python3 $O compare DIR 목록.json`, re-read what it names, then:

```python
import json, sys
sys.path.insert(0, "<excel skill>/scripts")
from xlkit import *
rows = json.load(open("목록.json", encoding="utf-8"))
cols = [k for k in dict.fromkeys(k for r in rows for k in r) if any(r.get(k) not in (None, "") for r in rows)]
bk = Book("civic", "명함 목록")
bk.data("명함", "명함", cols, [[r.get(k) for k in cols] for r in rows], note="빈칸은 원본에 없는 값입니다.")
bk.save("명함_목록.xlsx")
```

Phone numbers, 등록번호 and codes stay text; amounts are numbers without commas.

## Fields → a Korean form

The blank form is .hwp/.hwpx: hwp skill, `edit.py show` → `apply`. It is .docx: word skill, "Editing existing documents". It is a PDF: pdf skill, `forms.md`.

## Contract or 공문 that must become a clean document again

`make DIR word` keeps the original's numbers as typed text, so nothing shifts. When the user wants a living document with automatic 제n조 and ①, write it with the word skill's `contract_ko.js` or `official_letter_ko.js` pattern from `원문.md` and check that the numbers come out as in the original. For .hwpx use the hwp skill's kit (`official_letter.py`).
