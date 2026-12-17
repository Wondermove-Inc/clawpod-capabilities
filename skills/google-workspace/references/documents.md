# Writing Docs, Sheets, Slides, and HTML mail

A finished Google document is built as an Office file, uploaded with conversion, and checked by exporting it back to PDF and looking at every page. `batchUpdate` is for small edits to an existing file, not for authoring a whole document request by request.

## 1. Build the file

| Target | Build with | Convert to |
|---|---|---|
| Google Docs | the `word` skill (DOCX), or pandoc with this skill's `templates/reference-ko.docx` (below) | `application/vnd.google-apps.document` |
| Google Slides | the `powerpoint` skill (PPTX) | `application/vnd.google-apps.presentation` |
| Google Sheets | the `excel` skill (XLSX), or a CSV for plain tables | `application/vnd.google-apps.spreadsheet` |

Write the content first: conclusion in the first paragraph or slide, real numbers with source and period, headings that say the finding ("응답 시간 목표 달성", not "결과"). Use real headings, lists, and tables in the file (Word heading styles, pandoc `#`/`-`/pipe tables) so they survive conversion as Docs headings, bullets, and tables. Markdown is fine as pandoc input; never paste Markdown syntax into a Google document as text.

```bash
mkdir -p /workspace/out
pandoc /workspace/out/운영점검_12월3주.md --reference-doc=/workspace/skills/google-workspace/templates/reference-ko.docx -o /workspace/out/운영점검_12월3주.docx
wordcraft-cli render /workspace/out/운영점검_12월3주.docx /workspace/out/draft-p1.png --strict   # check structure and fonts before uploading
```

Skills are installed under `/workspace/skills/`; if the file is not there, find it with `find / -name reference-ko.docx -path '*google-workspace*' 2>/dev/null`, or rebuild it with `python3 make_reference_ko.py <out.docx>` from the same `templates/` folder (the script writes it from scratch). `reference-ko.docx` sets one font (Noto Sans KR, which Google Docs offers) for Latin and Korean, Korean language, A4 with 20 mm margins, 10.5 pt body, and bordered tables with a shaded header row. Without it pandoc uses a Latin serif font and borderless tables. The WordCraft draft may break Korean words mid-line; that is the draft renderer, so judge Korean line breaks on the exported Google PDF in step 3.

## 2. Upload with conversion

Give `inputPath` and `outputPath` as absolute paths inside `transferRoot`; the Gateway resolves relative paths against the harness folder, where the harness rejects them. The harness sends the file's real media type (from the file name; `.docx`, `.pptx`, `.xlsx`, `.md`, `.csv`, `.pdf`, …). `body.mimeType` is the Google type to convert into. `parents` takes a folder ID.

```text
drive.files.upload  {"account":"a","transferRoot":"/workspace/out","inputPath":"/workspace/out/운영점검_12월3주.docx","params":"{\"uploadType\":\"multipart\"}","body":"{\"name\":\"12월 3주차 운영 점검 결과\",\"mimeType\":\"application/vnd.google-apps.document\",\"parents\":[\"<folderId>\"]}","dryRun":true}
```

Then the same input with `"confirm":"<effectDigest>"`. The result's `id` is the new Google file. Use `resumable` (the default) for files over 5 MB.

## 3. Look at the result

```text
drive.files.export  {"account":"a","params":"{\"fileId\":\"<id>\",\"mimeType\":\"application/pdf\"}","transferRoot":"/workspace/out","outputPath":"/workspace/out/check.pdf","overwrite":true}
```

```bash
pdftoppm -r 80 -png /workspace/out/check.pdf /workspace/out/check   # one PNG per page
pdffonts /workspace/out/check.pdf                                   # fonts Google actually used
```

Open every PNG and check: no empty boxes or question marks for Korean, Korean words not split across lines, headings and tables kept their structure, no table cut off at the page edge, numbers right-aligned. For one Slides page, `slides.pages.get-thumbnail` (`presentationId`, `pageObjectId`) returns a short-lived `contentUrl`; download it with `curl -o slide1.png "<contentUrl>"` and open it. If Korean shows in an unexpected font, Google did not have the declared one: set a font Google Docs offers, such as `Noto Sans KR` or `Nanum Gothic`, in the source file (or with `updateTextStyle`) and upload again. Report the file's `webViewLink` only after this check.

## 4. Small structured edits with batchUpdate

Docs indices are UTF-16 positions counted from 1. Requests in one call apply in order, and each request's indices refer to the document as the previous request left it, so insert the text first, then style ranges computed on the text after that insert. This call writes a heading, a summary line, and three bullets into a new empty document (`docs.documents.create` with `{"title":"12월 3주차 운영 점검 결과"}`):

```json
{"requests":[
 {"insertText":{"location":{"index":1},"text":"12월 3주차 운영 점검 결과\n점검 대상 3개 서비스가 모두 정상입니다(2026-12-17 09:00 KST 기준).\nAPI 서버 응답 시간 p95 180ms (목표 300ms 이하)\n배치 작업 실패 0건\n백업 복구 시험 통과\n"}},
 {"updateParagraphStyle":{"range":{"startIndex":1,"endIndex":18},"paragraphStyle":{"namedStyleType":"HEADING_1"},"fields":"namedStyleType"}},
 {"createParagraphBullets":{"range":{"startIndex":67,"endIndex":127},"bulletPreset":"BULLET_DISC_CIRCLE_SQUARE"}},
 {"insertTable":{"rows":3,"columns":2,"endOfSegmentLocation":{"segmentId":""}}}
]}
```

Pass it as the `body` string of `docs.documents.batch-update` with `params` `{"documentId":"<id>"}`, dry run then confirm. Compute ranges with code, not by hand: `len(s.encode("utf-16-le"))//2` per line plus 1 for its newline (line 1 is 17 positions long, so `1..18`; lines 3 to 5 start at 67).

Fill the table in a second call: `docs.documents.get`, take each cell's `tableCells[].content[0].startIndex`, and send one `insertText` per cell **sorted by index from highest to lowest**, so earlier inserts do not shift later ones:

```json
{"requests":[
 {"insertText":{"location":{"index":<row3 col2>},"text":"통과"}},
 {"insertText":{"location":{"index":<row3 col1>},"text":"백업 복구 시험"}},
 {"insertText":{"location":{"index":<row2 col2>},"text":"0건"}},
 {"insertText":{"location":{"index":<row2 col1>},"text":"배치 작업 실패"}},
 {"insertText":{"location":{"index":<row1 col2>},"text":"결과"}},
 {"insertText":{"location":{"index":<row1 col1>},"text":"항목"}}
]}
```

Then export to PDF and look, as in step 3.

## 5. HTML mail through Gmail

Send `html` and `text` together; if only `html` is given the harness derives the text part from it. Write the subject as the result ("[운영] 12월 3주차 점검: 3개 서비스 정상"), and keep Markdown out of both parts.

```text
gmail.messages.send  {"account":"a","body":"{\"compose\":{\"to\":[\"kim@example.com\"],\"subject\":\"[운영] 12월 3주차 점검: 3개 서비스 정상\",\"html\":\"<!doctype html><html lang=\\\"ko\\\"><body style=\\\"margin:0;background:#f4f5f7\\\"><table role=\\\"presentation\\\" width=\\\"100%\\\" style=\\\"max-width:600px;margin:0 auto;background:#ffffff;font-family:Pretendard,'Apple SD Gothic Neo','Malgun Gothic','Noto Sans KR',sans-serif;font-size:15px;line-height:1.6;color:#1f2328;word-break:keep-all\\\"><tr><td style=\\\"padding:24px\\\"><h1 style=\\\"font-size:20px;margin:0 0 12px\\\">3개 서비스 모두 정상</h1><p style=\\\"margin:0\\\">API p95 180ms, 배치 실패 0건, 백업 복구 시험 통과(2026-12-17 09:00 KST 기준).</p></td></tr></table></body></html>\",\"text\":\"3개 서비스 모두 정상\\n\\nAPI p95 180ms, 배치 실패 0건, 백업 복구 시험 통과(2026-12-17 09:00 KST 기준).\\n\"}}","dryRun":true}
```

Before sending, write the `html` to `/workspace/out/mail.html` (`mkdir -p /workspace/out` first) and render it at 600 px and 390 px wide (`chromium --headless --screenshot=/workspace/out/m600.png --window-size=600,1200 file:///workspace/out/mail.html`, then `--window-size=390,2400` for the phone check), then look.

## 한국어 HTML·PDF·메일 기본값
- `<html lang="ko">`와 `<meta charset="utf-8">`를 넣는다.
- 폰트 스택: `font-family: Pretendard, "Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans KR", "Noto Sans CJK KR", sans-serif;` 파일로 공유·인쇄하는 HTML은 woff2를 동봉하거나 `@font-face`에 data: URL로 넣는다. 메일은 동봉할 수 없으니 이 스택에 맡긴다.
- 한글·숫자·영문에 같은 서체군 하나를 쓴다. 숫자만 다른 폰트로 바꾸지 않는다(표 숫자는 `font-variant-numeric: tabular-nums`).
- 한글에 monospace 폰트를 쓰지 않는다. 코드 조각에만 쓴다.
- `word-break: keep-all; overflow-wrap: anywhere;`로 단어 중간 줄바꿈을 막는다.
- 본문 `line-height: 1.6`(1.5~1.7), 제목 1.25~1.35. 자간은 기본값 또는 -0.02em까지만.
- 본문 크기: 화면·메일 15~16px, 인쇄 10~11pt, 발표 슬라이드 24px 이상.
- 시각은 KST를 적는다(2026-12-17 14:00 KST). 금액은 단위를 붙인다(1,234,000원, 12.3억원).
- 메일은 모든 스타일을 인라인 hex로, 폭 600px 표 레이아웃, 글자와 배경 대비 4.5:1 이상으로 쓴다.
- 확인: Chromium으로 렌더해(`--screenshot` 또는 `--print-to-pdf`) 직접 본다. 한글이 빈 네모(tofu)나 다른 서체로 보이면 `fc-list :lang=ko`로 설치된 한국어 폰트를 확인하고, 폰트를 임베드하거나 스택에 있는 폰트로 바꿔 다시 렌더한다. PDF는 `pdffonts`로 한국어 폰트가 임베드됐는지 본다.

## 한국어 문서 기본값
- 납품 폰트는 맑은 고딕(Malgun Gothic) 한 가지로 제목·본문·숫자를 통일한다. 한글에 영문 전용·고정폭 폰트를 쓰지 않는다.
- 미리보기 환경에 맑은 고딕이 없으면 렌더러가 몰래 다른 폰트로 바꾼다. 미리보기용 사본에서만 폰트를 Noto Sans CJK KR로 바꿔 렌더하고, 납품 파일의 폰트 지정은 그대로 둔다. `pdffonts`로 실제 쓰인 폰트를 확인한다.
- 용지는 A4(210×297mm), 여백 20mm 안팎에서 시작한다. 넓은 표가 있는 구역만 가로로 돌린다.
- 금액 표시 형식: 원 단위 `#,##0`, 백만원 단위 `#,##0,,`(Excel). 단위는 표 위 "(단위: 백만원)"이나 머리글에 한 번만 쓰고 셀에는 숫자만 둔다. 숫자는 오른쪽, 텍스트는 왼쪽 정렬.
- 날짜 표기는 문서 안에서 하나로 통일한다(2026. 12. 17. 또는 2026-12-17).
- 개조식: □ 1단계, ○ 2단계, - 3단계. "~함/~임"으로 끝내고 한 항목은 두 줄 이내로 쓴다.
- 결론을 첫 문단·첫 슬라이드에 쓰고, 숫자에는 출처와 기준 기간을 붙인다.
- Excel 열 너비: 한글은 영문보다 글자당 약 2배 폭이 든다. 가장 긴 값의 글자 수 × 2 + 2에서 시작하고 머리글 행은 틀 고정한다.
- 제목·표 제목·캡션은 다음 문단과 같은 쪽에 둔다(Word·HWP "다음 문단과 함께"). 쪽을 넘는 표는 머리글 행을 반복한다.
- 본문 줄 간격은 1.5줄 안팎(HWP 160%)에서 시작한다.
- 확인: PDF·PNG로 렌더해 모든 쪽을 직접 본다. 한글이 빈 네모(tofu)·물음표로 나오거나, 다른 폰트로 바뀌었거나, 굵게가 사라졌거나, 열이 `###`로 잘렸으면 그 렌더 경로를 바꿔(다른 변환기, 폰트를 바꾼 미리보기 사본, HTML→Chromium 인쇄) 다시 본다.
