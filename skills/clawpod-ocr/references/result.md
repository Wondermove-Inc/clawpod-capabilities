# Result files, arithmetic, limits

## 읽기결과.json

- `pages[]`: `no` (page number used everywhere), `name` (the user's file), `source` (its copy inside the folder), `page` (in the PDF; 0 = picture), `note` (what was done to the picture), `lines[]`, `tables[]`, `body` (your own text, when given with `text`), `layer` (a PDF page whose own text was used).
- `lines[]`: `id` (page-line), `text`, `box` (corners on `쪽그림/NNN.jpg`), `words` (text, start and end along the line), `second` (the other engine), `third` and `apart` (numbers and codes read once more; what differed), `score`, `why` (open question, else null), `by` (`눈` looked at, `같은 값` the same reading looked at elsewhere, `검산` proved by arithmetic, absent = nobody looked: the readings agree, or differ by a letter not worth a question), `first` (text before a correction).
- `tables[]`: `head`, `formulas`, `rows[]` with `page`, `line`, `total`, `cells`. `receipts[]`, `fixes[]` (`where`, `old`, `new`, `when`), `asked` (number on the review sheet → line id).

`fix` also takes `'영수증 2.합계=5,500'`, `'영수증 2.항목 1.금액=3,000'`, `'2@x0,y0,x1,y1=글'` (something nobody read, at that place on page 2) and `--file fixes.json` (`{"1-22": "…"}`). Each `fix`, `text` and `receipts` can be taken back with `undo` (20 steps).

A file made twice under two names is kept and renewed under both. A second name does not replace the first; delete the one you do not want.

## Receipts

`receipts DIR` writes a draft `영수증.json` from the engines' text, one object per page:

```json
{"쪽": 1, "종류": "영수증", "가맹점": "달빛김밥 문래점", "사업자번호": "107-86-41954", "일시": "2026-12-11 12:34",
 "항목": [{"품명": "참치김밥", "수량": 2, "단가": 4500, "금액": 9000}, {"품명": "단골할인", "수량": null, "단가": null, "금액": -1500}],
 "공급가액": 17273, "부가세": 1727, "면세": null, "합계": 19000, "통화": "KRW", "결제": "신한카드", "카드": "7036", "승인번호": "48210963", "계정": "식비", "용도": "", "메모": ""}
```

Look at every receipt once (they are small; `montage DIR/쪽그림/*.jpg -tile 4x -geometry 700x+6+6 모음.jpg` shows several at a time) and correct the draft: 합계, 일시, 가맹점 first, then 계정 and 용도 as the user's company names them. Two receipts in one picture come as two objects with the same `쪽`. Foreign money keeps its `통화` and is summed on its own, never added to won. `통화: null` means the mark was not certain (¥ is yen or yuan): look, or ask, and fill it in. Split payment: `"결제": "삼성카드 30,000 + 현금 8,000"`. `"포함": true` counts a receipt that looks like a duplicate, `false` leaves one out. Then `receipts DIR DIR/영수증.json`.

In the workbook 계정, 용도 and 포함/제외 are changed in 내역; the first sheet follows.

## Arithmetic

Formulas a table obeys are found, not assumed: 수량 × 단가 = 금액, 공급가액 + 세액 = 합계, 앞 잔액 − 출금 + 입금 = 잔액 (empty = 0), running numbers, 쪽 계, 소계, 총계. Whole numbers must fit exactly. A cell confirmed this way needs no look. A reading that is no number at all (`6O,OOO`, `-`) gives way to the other engine's when that makes the sum right. A proper number is never replaced: both readings go to the top of the contact sheet, because the original itself may be wrong.

## What to expect

Measured before anyone looked, on made-up Korean documents (receipts, ledgers, pay lists, contracts, notices, cards; scans, phone photos, thermal paper, fax):

| Set | Characters | Numbers right | Wrong numbers not on the contact sheet | Wrong lines on the sheet | Right lines on it |
|---|---|---|---|---|---|
| New documents at first reading, never tuned on (30 pictures) | 98.6% | 1,098 of 1,136 | 2 | 90% | 7% |
| The same and 30 more, final version | 98.7% | 2,239 of 2,282 | 1 (10L read as 101) | 87% | 8% |
| Reviewer's first set, with stamps, dot matrix, Chinese characters (46), after fixing what it showed | 96.7% | 1,928 of 1,961 | 0 | 96% | 11% |
| Reviewer's second set (37), after fixing what it showed | 98.4% | 1,865 of 1,883 | 0 | 94% | 7% |

So a wrong number can still slip through, about one in several hundred on legible paper, and a wrong letter in a name more often (솥 read as 솔 by every engine). What must not be wrong, 합계, 계좌, 이름, 날짜, you read by eye even when nothing is marked. A 12-page ledger of 2,776 cells: 3 to 5 wrong cells, all on the sheet. Neat handwriting 82–97% of characters. Glare, creases, faded thermal paper: look harder.

- Not read: vertical writing, Chinese characters other than 甲·乙·丙·丁, formulas, text on patterned stamps. Read those from the picture.
- `[?]` in the text is ink nobody could read. It never disappears by itself.
- PDF pages that contain real text are taken as they are; an earlier OCR layer over a scan is read again and replaced.
- Strongly folded paper: flatten it and take the picture again, from above, without flash.

## Trouble

- Engine missing and no network: `ocr.py` says so. Without Tesseract it still reads, with fewer cross-checks. With none, read the picture yourself: `convert 사진.jpg -auto-orient -crop 900x500+0+0 +repage -resize 200% 조각.png`.
- Models come from modelscope.cn, or by themselves from a mirror on huggingface.co with the same checksums.
- A PDF that is cut off or damaged is repaired as far as possible and says so; compare the number of pages with the user.
- A page came out turned or cut wrongly: make the picture right with `convert … -rotate`/`-crop` and `read` it into the same folder.
- Searchable PDF of photos uses the straightened pages; `make DIR pdf --original` keeps the pictures as taken.
- Something else than expected in Word: correct `원문.md`-style text with `text DIR mine.md` (headings, tables) and it is made again.
