# Google Docs

## Templates (`scripts/docs/`)

| File | For | Theme here | Order |
|---|---|---|---|
| `weekly_report.py` | 주간 보고, 1쪽 | pine | 한 줄 결론과 요청 → 숫자 4개 → 한 일 → 도움이 필요한 일 → 다음 주 |
| `work_report.py` | 결정을 받는 업무 보고, 1쪽 | mono | 요청 → 대안 비교(권하는 안 강조) → 판단 근거 → 승인 뒤 일정 |
| `agenda.py` | 회의 전 안건지, 1쪽(회의 뒤 회의록으로 이어 씀) | pine | 정할 것 → 순서와 시간 → 미리 볼 것 → 결정·할 일 빈 표 |
| `minutes.py` | 회의록, 1쪽 | cobalt | 결론 → 결정 → 할 일(기한·상태) → 논의 |
| `notice.py` | 사내 공지, 1쪽 | wine | 할 일 → 바뀌는 것 → 날짜 → 많이 묻는 것 |
| `proposal.py` | 기획서·제안서, 2쪽 | ember | 문제 → 제안 → 판단할 숫자 → 일정 → 예산 → 위험 → 결정 |
| `project_brief.py` | 프로젝트 문서, 2쪽 | cobalt | 목표 → 성공 기준 → 범위 → 마일스톤 → 역할 → 위험 → 결정 기록 |
| `handover.py` | 업무 인수인계, 2쪽 | pine | 급한 것 → 진행 중 → 정기 업무 → 자료·권한 → 사람 → 확인 |
| `okr.py` | 분기 목표, 1쪽 | ember | 목표마다 핵심 결과(시작·지금·목표·진척·자신감) → 격주 기록 |
| `one_on_one.py` | 1:1 기록, 페이지 없는 문서 | mono | 새 만남을 위에 쌓음: 이야기 → 정한 것 → 약속 |
| `interview_scorecard.py` | 면접 평가지, 2쪽 | cobalt | 진행 → 기준별 질문과 점수 → 들은 내용 → 의견 |

The theme is a choice, not part of the template: `cobalt` 일반, `pine` 운영, `wine` 인사·공지, `ember` 제안, `mono` 결재·재무, or the company colour: `Doc(title, theme="mono", accent="#0F4C81", soft="#EAF1F7")`.

## The kit

```python
import sys; sys.path.insert(0, "/workspace/skills/google-workspace/scripts")
from gdocs import Doc, outdir
d = Doc("[회의록] 1월 운영 회의", theme="pine")
d.masthead("회의록", "연휴 뒤 첫 주는 상담 인원을 한 명 늘립니다", [("일시", "<2027-01-05> 10:00"), ("장소", "Google Meet")])
d.callout([("결론", "1월 4~8일은 하루 4명이 일한다"), ("이유", "작년 같은 주에 문의가 38% 많았다")])
d.h1("할 일")
d.table(["할 일", "담당", "기한", "상태"], [["근무표 다시 짜기", "@[한지민](han@example.com)", "<2027-01-04>", "[[진행 중]]"]], widths=[4, 1.4, 1.4, 1.4])
d.save(outdir())          # python3 my.py /workspace/out
```

| Call | Result in Docs |
|---|---|
| `masthead(종류, 제목, [(이름, 값)…])` | 제목(Title 스타일)과 정보 표 |
| `callout([(이름, 글)…])` | 옅은 요약 상자, 첫 줄이 결론 |
| `kpis([(이름, 값, 설명, "good"/"bad"…)…])` | 큰 숫자 3~4개 |
| `h1` `h2` `p` `note` `bullets` `numbers` `checks` | 진짜 제목 스타일, 목록, 체크박스. 하위 항목은 안쪽 목록으로 |
| `table(head, rows, widths, total=, hi_col=, bold_first=)` | 머리글이 쪽마다 반복되는 표, 숫자는 오른쪽 |
| `choices("이름", [("값", "good")…])` | 색이 있는 드롭다운을 등록, `[[값]]`으로 사용. `상태`(예정·진행 중·완료·지연)는 기본 |
| `page_break()` | 다음 제목을 새 쪽에서 |

Inside any text: `**굵게**`, `[글](주소)`, `<2027-01-04>` 날짜 칩, `[[진행 중]]` 드롭다운, `@[이름](메일)` 사람 칩. Use a person chip only with an address the user gave; a bare name otherwise. `Doc(..., chips=False)` writes chips as text, for a document that will be exported to Word.

**If Google refuses the file**, run the same script again with one option and send the new file: `--no-styles` (formats every paragraph itself instead of the document's named styles), `--no-chips` (dates, people and dropdowns as text), `--plain` (both). The same names work as arguments: `Doc(..., styles=False)`.

Named styles are set in the document itself, so what the user types later matches, and 보기 → 개요 lists the headings.

## Native or converted?

The kit builds through the Docs API because chips, checkboxes, dropdowns and a repeating header row exist only there. Convert a Word file instead when the document is for print and needs a cover, a contents table, page numbers or footnotes: build it with the `word` skill, set its font to one Google has, then upload ([operations.md](operations.md#office-files-and-pdf)). What each route loses:

| | API (kit) | .docx converted |
|---|---|---|
| 맑은 고딕 | not offered; the kit uses Noto Sans KR | shown in a substitute; replace it with Noto Sans KR before uploading |
| 쪽 번호, 목차 | no API request exists: 삽입 → 페이지 번호 / 목차, by hand | the usual way to have them |
| 칩, 체크박스, 드롭다운 | yes | plain text |
| 차트 | not possible by API: 삽입 → 차트 → 스프레드시트에서, or a table | reported to arrive as a picture |

## Change an existing document

Get it with `docs.documents.get` and `outputPath`, read the indices from the file, then send small requests. Positions are UTF-16 counted from 1 and each request sees the document as the previous one left it, so work from the end of the document to the front. To replace words everywhere no index is needed:

```text
docs.documents.get  {"account":"a","params":"{\"documentId\":\"<id>\"}","outputPath":"/workspace/out/doc.json","overwrite":true}
docs.documents.batch-update  {"account":"a","params":"{\"documentId\":\"<id>\"}","body":"{\"requests\":[{\"replaceAllText\":{\"containsText\":{\"text\":\"2026년\",\"matchCase\":true},\"replaceText\":\"2027년\"}}]}"}
docs.documents.batch-update  {"account":"a","params":"{\"documentId\":\"<id>\"}","body":"{\"requests\":[{\"insertText\":{\"endOfSegmentLocation\":{},\"text\":\"\\n추가 메모: 1월 5일에 다시 확인\"}}]}"}
```

The kit writes into a new, empty document. To add a new meeting to a running 1:1 document, insert at index 1 with these small requests, or make the new part as its own document.
