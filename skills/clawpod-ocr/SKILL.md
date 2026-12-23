---
name: "clawpod-ocr"
description: "Use when the user wants text, tables or fields read from a scan, photo or screenshot in Korean or English: receipts to an expense sheet, a contract scan to Word, tables to Excel, searchable PDF. For PDFs that already contain text use pdf."
---

# ClawPod OCR

Two engines read every line and a third reads every number and code again; arithmetic settles what it can, and you look only at the places that stay open. You read pictures better than any of them, so on short documents your own reading is the final word; on long ones the engines do the bulk in seconds and you settle the doubtful crops.

**First use:** `bash scripts/setup.sh` (10 seconds to a minute the first time, so say you are setting up; no questions; everything lands in `/workspace/.ocr`, survives a restart and works offline afterwards). `ocr.py` also runs it by itself when something is missing. Then tell the user in one or two sentences what they can now ask for: a pile of receipts to an expense sheet, a scanned contract to Word, a table photo to Excel, a scan they can search.

`O=<this folder>/scripts/ocr.py`

## Route

| The user has | Do | They get |
|---|---|---|
| Receipts, card slips (one or a pile) | `read` → `receipts` (draft) → check against the pictures → `receipts DIR 영수증.json` | 경비정산.xlsx |
| Contract, regulation, 공문, report scan | `read` → settle → `make DIR word` (`side`: original and text side by side) | editable .docx with 장·조·항, tables, signature lines |
| Tables, ledgers, lists, 거래내역 on any number of pages | `read` → settle → `make DIR excel` | one .xlsx with page and row of every line, printed totals against live sums |
| The same, into the user's own columns | `make DIR excel 이름.xlsx --columns "일자, 거래처=적요, 금액"` (new name=column read; `expense` takes it too) | only those columns, in that order, nothing else |
| One table photo that must look the same in Word | `make DIR word`, or [references/table.md](references/table.md) for merged headers and difficult photos | native Word table |
| A scan they want to search or copy from | `read` → settle → `make DIR pdf` | the same pages with correct words behind them |
| 사업자등록증, 명함, 신분증, 통장, 세금계산서, 견적서, forms, handwriting, whiteboard, screenshot | read the picture yourself, `compare`; fields and traps per type in [references/documents.md](references/documents.md) | message, Excel rows, Word or HWP |
| Book, paper, newspaper pages | `read` → settle | 원문.md, `make DIR word` |
| "정리해서 보고해 줘" for a pile or a long scan | `make DIR report` | result report .docx |

What good output looks like, input beside result: [expense](references/previews/expense.jpg), [contract](references/previews/contract.jpg), [ledger](references/previews/ledger.jpg), [review sheet](references/previews/review.jpg).

## Steps

```bash
python3 $O read 스캔.pdf                    # or photos, several files, a folder; prints the result folder DIR
python3 $O fix DIR '1-22=T48-3323' '1-30==체인 스프로킷' '3-7:8,200>8,300' '2-5=?' '나머지=ok'
python3 $O make DIR excel pdf report        # any of: pdf word side excel expense report
python3 $O undo DIR                         # takes the last fix back; lines DIR 3 lists a page, lines DIR 한다온 finds words
```

1. **Read.** `read` finds the sheet in a photo, turns and flattens it (also upside-down, sideways, curled), reads it, and prints what it found and which contact sheets to open. About a second a page on four cores. More than ~100 pages: run it detached (`setsid nohup python3 $O read … > /tmp/ocr.log 2>&1 &`); finished pages are kept, the same command goes on where it stopped. A locked PDF: ask the user for the password, add `--password`.
2. **Look.** Always open the contact sheets `DIR/.work/check-*.jpg`: every open place with its number, what was read (읽음) and the other reading right under the crop. Compare letter by letter, names above all; similar names stand side by side. Up to about 5 pages, also open every page in `DIR/쪽그림/` and read it yourself. Too small? `zoom DIR 1-22` or `zoom DIR 1:x0,y0,x1,y1`.
3. **Settle** with one `fix` call. `=` new text of the whole line, `==` the same for every place read that way, `:old>new` inside a line, `=ok` right as read, `=?` nobody can read it. `나머지=ok` only after you have looked at all the rest. **Never fill in what you cannot see:** leave `?`; it goes on the user's review sheet. A line that is not on the sheet but wrong: `lines DIR 2` gives its number.
   "계산이 안 맞음" and "다른 읽기 …이면 계산이 맞음" mean: look at the picture. When it says what was read, the original itself is wrong: `=ok`, and tell the user.
   If you typed the whole text yourself: `compare DIR mine.md` lists numbers and names no engine saw and numbers you left out; re-read those enlarged, then `text DIR mine.md` makes it the text of every file. Mark headings `## `, tables `| a | b |`, footnotes `[^1]` and `[^1]: …`, pages `[2쪽]`.
4. **Make** the files and look at one page of each: `python3 <excel skill>/scripts/xlsx_to_pdf.py DIR/경비정산.xlsx /tmp/look.pdf --png` (→ `/tmp/look-1.png`), `python3 <word skill>/scripts/preview.py DIR/계약서.docx /tmp/look.pdf` (→ `/tmp/look-pages.png`). Hand over.

Files the user edits by hand are kept under another name when they are made again.

## Reading rules

- Keep what is printed: spelling, 띄어쓰기 of names, long names, minus signs and △, `****`, 제n조 numbers, mistakes of the original. A printed total that is wrong stays and is reported.
- Empty field: leave it empty and name it. No placeholder, no guess from context.
- Sums, 사업자번호 check digits, dates are hints for where to look, never a reason to change a number or to hold a file back.
- Handwriting: engines catch about 80–95% of neat writing and far less of quick notes. Read it yourself and mark uncertain words with `(?)`.

## The result folder

`/workspace/out/ocr/<날짜>_<원본 이름>/` unless the user names a place: finished files, `원문.md`, `확인할 곳.html` (only when something is open), `읽기결과.json` (every line with place, both readings, who checked it, corrections old → new), `쪽그림/`. All files come from `읽기결과.json`, so after any correction, yours or the user's ("3번은 8,300" → `fix DIR '3번=8,300'`; the button on the review sheet copies answers in this form), one `fix` renews them all and they agree. Another file with the same name gets a folder of its own; the originals are never touched and a copy stays with the result.

More receipts or pages later: `read 새파일 -o DIR`, then `receipts DIR` again for the new ones. The same receipt photographed twice is noticed, kept, left out of the total and named; tell the user (`fix DIR '영수증 6.포함=예'` counts it again).

To put rows into the user's own workbook use the excel skill (`references/editing.md`), for a Google Sheet or Drive google-workspace, for .hwpx the hwp skill with 원문.md.

## Tell the user

In plain Korean, a few lines, no engine names, scores or file internals:

> 거래명세서 12쪽을 읽어 엑셀로 정리했습니다. 347줄이고, 적힌 쪽 합계 26개가 모두 더한 값과 맞습니다. 품번 두 곳은 번져서 정하지 못했습니다(3쪽 12행, 9쪽 4행). '확인할 곳' 파일에서 그림을 보고 번호와 값만 알려 주시면 엑셀과 PDF에 함께 반영하겠습니다. 나머지는 두 번 읽어 같은지만 보았고, 품번과 비고를 눈으로 모두 대조하지는 않았습니다.

What was read and how much · which totals fit and which do not · what is open and where (send the crop when it is one or two) · what was checked by eye and what only by the two readings · where the files are.

[references/result.md](references/result.md): formats, arithmetic, limits, trouble.

_Modified by Wondermove for ClawPod: replaces the earlier clawpod-ocr harness. Engines installed by setup.sh keep their own licences: RapidOCR and PP-OCR models, Tesseract and its data (Apache-2.0), ONNX Runtime (MIT), OpenCV (Apache-2.0, its wheel bundles FFmpeg, LGPL-2.1)._
