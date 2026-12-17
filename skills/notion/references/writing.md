# Writing pages: meeting notes example

Write ordinary pages with `markdown.page.create` and read them back with `page.retrieve_markdown`. Put the title in `properties`, not as a `#` line in the Markdown. Use Notion-supported Markdown only: `##`/`###` headings, `-` and `1.` lists, `- [ ]` to-dos, `**bold**`, `> quote`, `---`, links. Use blocks (`block.children.append`) for tables, callouts, toggles, and anything `markdown.validate` recommends as blocks.

## Content

- Title: date, meeting name, and the main decision: `2026-12-17 주간 제품 회의: 1월 배포일 확정`.
- First line: the conclusion in bold-labelled one sentence, so the page preview shows it.
- Then 일시·참석·자료, 결정 사항(numbered, each with the condition that would change it), 논의 내용(by topic, who said what in one line), 할 일(to-do with owner and date, weekday checked against the calendar), 다음 회의.
- Write facts from the meeting only. Unknown owner or date: write `담당 미정` and say so in the reply, never invent one.

## Example

`meeting.md`:

```markdown
**결론:** 1월 배포는 1/12(화) 10:00 KST로 확정했고, 결제 화면 개편은 2월로 미룹니다.

- 일시: 2026-12-17(목) 14:00~15:00 KST
- 참석: 김민수(PM), 이지은(디자인), 박준호(백엔드), 최서연(QA)
- 자료: 12월 3주차 운영 점검 결과, 1월 배포 후보 목록

## 결정 사항

1. 1월 배포일은 2027-01-12(화) 10:00 KST로 정한다. 1/11(월)까지 QA 승인이 없으면 1/14(목)로 미룬다.
2. 결제 화면 개편은 디자인 검토가 끝나지 않아 2월 배포로 넘긴다.
3. 배포 전 부하 시험 기준은 p95 300ms 이하로 유지한다.

## 논의 내용

### 배포 범위

- 박준호: 알림 설정 API는 개발과 단위 시험을 마쳤다. 남은 일은 운영 환경 설정 1건이다.
- 최서연: 회귀 시험 142건 중 138건 통과, 4건은 시험 데이터 문제로 재실행 예정이다.

### 결제 화면 개편

- 이지은: 모바일 390px 화면에서 결제 버튼이 접히는 문제가 남아 있다.
- 김민수: 연말 결제량이 많아 1월 배포는 위험하다고 판단했다.

## 할 일

- [ ] 운영 환경 알림 API 설정 적용 — 박준호, 12/18(금)
- [ ] 회귀 시험 4건 재실행과 결과 공유 — 최서연, 12/22(화)
- [ ] 결제 화면 모바일 시안 수정 — 이지은, 12/24(목)
- [ ] 1월 배포 공지 초안 작성 — 김민수, 2027-01-06(수)

## 다음 회의

2026-12-24(목) 14:00 KST, 같은 회의실. 안건: QA 결과 확인, 배포 공지 검토.
```

Build the input with code so the Markdown is escaped exactly:

```bash
python3 -c 'import json,sys; print(json.dumps({"parent":{"page_id":sys.argv[1]},"properties":{"title":{"title":[{"text":{"content":"2026-12-17 주간 제품 회의: 1월 배포일 확정"}}]}},"markdown":open("meeting.md",encoding="utf-8").read()},ensure_ascii=False))' 3c4d5e6f-7a8b-4902-8bcd-ef1234567890 > body.json
```

```text
markdown.validate  {"markdown":"<contents of meeting.md>"}
markdown.page.create  {"body":"<contents of body.json>","allowedRoots":"[{\"type\":\"page\",\"id\":\"3c4d5e6f-7a8b-4902-8bcd-ef1234567890\"}]","preview":true}
```

Then the same `markdown.page.create` input with `confirm` set to the returned `intent_hash`. The result's `id` is the new page.

## Check

```text
page.retrieve_markdown  {"id":"<new page id>"}
```

Compare the returned Markdown with `meeting.md`: every heading, numbered decision, and to-do is there; no literal `\*\*`, `\#`, or escaped characters; no `<unknown>` markers. If a section came back as `<unknown>` or escaped text, rewrite that part as blocks with `block.children.append` and retrieve again. Report the page URL only after this check.
