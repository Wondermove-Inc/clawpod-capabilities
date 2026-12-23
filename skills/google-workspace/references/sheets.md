# Google Sheets

## Templates (`scripts/sheets/`)

| File | Sheets inside | The user only touches | What follows by itself |
|---|---|---|---|
| `project_tracker.py` | 현황 · 할 일(간트) · 설정 | 진척, 상태, 새 행 | 간트, 늦은 일, 7일 안 마감, 단계·담당별 진척 |
| `budget.py` | 요약 · 지출 내역 · 예산 | 지출 한 줄, 기준 월 | 항목별 집행률, 초과 표시, 월별 차트 |
| `kpi_dashboard.py` | 대시보드 · 데이터 · 목표 | 달마다 채널별 한 줄, 기준 월 | 문장, 숫자, 차트, 작년 비교 |
| `content_calendar.py` | 달력 · 목록 · 휴일 | 목록, 보여 줄 달 | 월 달력에 자동 표시 |
| `sales_crm.py` | 요약 · 영업 기회 · 설정 | 단계, 다음 연락일 | 연락할 곳, 단계별 예상 금액 |
| `inventory.py` | 재고 현황 · 입출고 | 입출고 한 줄 | 현재고, 부족 품목, 주문 수량 |
| `shift_leave.py` | 근무표 · 휴가 신청 · 연차 현황 | 근무 칸, 신청 한 줄 | 하루 인원, 남은 연차 |
| `survey.py` | 요약 · 응답 | 응답 붙여넣기(Forms 모양) | 평균, 분포, 부서 비교, 의견 |

Replace the name and the lists at the top of the script (stages, people, channels, questions, items, rows): table sizes, formulas, charts and the gantt length follow from them, for any number of entries. In `project_tracker.py` a task without a known start is `None`; its due week alone is painted. An empty log is fine: pass one example row the user can delete.

## The kit

```python
from gsheets import *
b = Book("행사 비용", theme="ember")
s = b.sheet("지출", cols=[100, 220, 120, 100], rows=300, freeze=4)      # 열 너비(px), 전체 행 수
s.title("행사 비용", "쓴 날마다 한 줄씩", at="A1")
s.grid("A4", ["날짜", "내용", "금액", "상태"], [[dt.date(2027, 1, 5), "장소 계약금", 500000, "완료"]], fmt=[DATE, None, WON], name="비용",
       types={"날짜": "date", "금액": "money", "상태": {"완료": "good", "예정": "idle"}})
s.put("C2", "=SUM(C5:C)", num=WON, bold=True, align="r")
b.save(outdir())
```

| Call | Result |
|---|---|
| `title` `section` `put(주소, 값·수식·2차원 목록, 서식)` `fmt` `line` `height` | 제목, 값, 서식, 선 |
| `grid(…, name=, types=)` | 표. `name`을 주면 Sheets의 '표'가 되어 이어 쓴 행이 함께 묶인다. `types`: 목록(칩), `{값: 색}`(색 있는 상태), `"=설정!$A$5:$A$14"`, `"date"` `"money"` `"check"` |
| `kpi` `spark(범위, "bar"/"line"/"column")` | 큰 숫자 카드, 칸 안의 막대·추세 |
| `chart(칸, "COMBO"/"COLUMN"/"BAR"/"LINE"/"PIE", 제목, 항목 범위, [(값 범위, 색)…])` | 편집 가능한 차트. 범위에 머리글 칸을 넣는다 |
| `rule(범위, 수식, bg=, color=)` `tones` | 조건부 서식. 먼저 쓴 규칙이 이긴다 |
| `dropdown` `check` `input` `protect` | 고르는 칸, 체크박스, 노란 입력 칸, 수식 칸 경고(막지 않음) |
| `name("기준일", "현황!M2")` | 수식에 쓰는 이름. 저장할 때 주소로 바뀐다 |

`kpi` takes four rows (이름, 값, 설명, 추세). Columns are only as many as `cols=`; `rows=` is the whole sheet. **If Google refuses the file**, run the script again with `--no-tables` (ranges with the same look, not typed tables), `--no-chips` (arrow dropdowns), `--no-scheme` (no spreadsheet theme) or `--plain` (all three).

Good habits built into the templates: raw rows on one sheet and answers on another; open ranges (`B5:B`) so new rows count; one date cell drives everything; a sentence built by formula on top; colour only where someone must act; `m월` and the like via number formats, so cells stay numbers.

Useful formulas: `=QUERY('영업 기회'!A4:I,"select C, sum(F) where E <> '계약' group by C label sum(F) '금액'",1)` · `=SORT(FILTER(…),4,TRUE)` · `=ARRAYFORMULA(IF(A5:A="","",B5:B*C5:C))` · `=IMPORTRANGE("<다른 시트 주소>","요약!A1:D20")` (the user clicks 액세스 허용 once).

## Why native

Built through the API a sheet keeps dropdown chips, typed tables, native charts, `SPARKLINE`, conditional formats and warnings. Excel files lose or change data bars, icon sets, Excel sparklines, slicers and some chart types on conversion, and 맑은 고딕 is not offered (the kit sets Noto Sans KR). Upload an .xlsx when the user already has one, or wants the Excel file to stay the original.

The API cannot colour dropdown chips. The kit colours the cell by rule instead.

## Read and change an existing sheet

```text
sheets.spreadsheets.get  {"account":"a","params":"{\"spreadsheetId\":\"<id>\"}","fields":"sheets(properties(sheetId,title,gridProperties))"}
sheets.values.batch-get  {"account":"a","params":"{\"spreadsheetId\":\"<id>\",\"ranges\":[\"지출 내역!A4:G600\",\"예산!A4:N11\"]}","outputPath":"/workspace/out/values.json","overwrite":true}
sheets.values.batch-update  {"account":"a","params":"{\"spreadsheetId\":\"<id>\"}","body":"{\"valueInputOption\":\"USER_ENTERED\",\"data\":[{\"range\":\"할 일!F10:G10\",\"values\":[[0.8,\"진행 중\"]]}]}"}
sheets.spreadsheets.batch-update  {"account":"a","params":"{\"spreadsheetId\":\"<id>\"}","body":"{\"requests\":[{\"duplicateSheet\":{\"sourceSheetId\":0,\"newSheetName\":\"2월 근무표\"}}]}"}
```

A task sheet the template made marks the whole row red once the due date has passed and the state is not 완료.

Dates and numbers go in as `USER_ENTERED` text or numbers (`"2026-12-22"`, `0.8`). Append below a table with `sheets.values.append`; `sheets.values.clear` erases values, so read the range first and keep the copy.
