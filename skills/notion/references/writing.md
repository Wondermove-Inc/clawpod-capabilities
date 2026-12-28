# 보기 좋은 페이지 쓰기

`markdown.page.create`, 견본의 `본문`, `p.write(...)`가 모두 같은 글(Notion-flavored Markdown)을 받는다. 제목은 `properties`에 넣고 본문에 `#` 줄로 다시 쓰지 않는다.

## 한 페이지의 모양
1. **맨 위 색 상자 하나**: 결론이나 이 페이지가 답하는 것. 한두 문장.
2. `##` 제목 서너 개. 제목만 읽어도 이야기가 이어진다.
3. 견줄 것은 표, 할 것은 `- [ ]`(담당, 날짜), 순서는 `1.`, 궁금한 사람만 볼 것은 접는 글.
4. 사실만 쓴다. 모르는 담당이나 날짜는 "담당 미정"으로 두고 답에서 말한다.

## 꾸미는 글
```markdown
<callout icon="✅" color="green_bg">
**결론** 1월 배포는 12일(화) 오전 10시로 정했습니다.
</callout>

| 결정 | 이유 |
| --- | --- |
| 배포는 12일 10:00 | 이용이 가장 적은 시간 |

<table fit-page-width="true" header-row="true">
<colgroup><col width="260" /><col width="240" /></colgroup>
<tr color="gray_bg"><th>결정</th><th>이유</th></tr>
<tr><td>배포는 12일 10:00</td><td>이용이 가장 적은 시간</td></tr>
</table>

<toggle heading="h3">시험 결과

142건 가운데 138건이 통과했습니다.
</toggle>

<columns>
<column ratio="50">
### 이번에 합니다
- 간편 결제
</column>
<column ratio="50">
### 다음에 합니다
- 정기 결제
</column>
</columns>

- [ ] 배포 공지 초안: 김민수, <date start="2027-01-06" />
<mention url="https://app.notion.com/p/..." />
![주문 흐름](https://...)
```
- **접는 글과 색 상자의 안쪽:** 접는 글은 제목 다음에 **빈 줄**이 있어야 안쪽 글이 접힌다. 표 칸 안의 줄바꿈은 `<br />`.
- 색: `blue_bg` 알림, `green_bg` 결론, `yellow_bg` 주의, `red_bg` 막힘, `gray_bg` 참고. 한 페이지에 색 상자는 두셋까지.
- `<div>`, `<details>` 같은 HTML은 글자 그대로 보인다.

## 만들기
```bash
python3 - <<'P'
import json
json.dump({"parent": {"page_id": "<부모 페이지>"}, "icon": {"type": "external", "external": {"url": "https://www.notion.so/icons/meeting_blue.svg"}},
           "properties": {"title": {"title": [{"text": {"content": "2027-01-04 주간 회의: 배포일 확정"}}]}},
           "markdown": open("/workspace/out/meeting.md", encoding="utf-8").read()}, open("/workspace/out/page.json", "w"), ensure_ascii=False)
P
```
`markdown.page.create {"bodyPath":"/workspace/out/page.json"}`. 답의 `url`이 새 페이지다. 데이터베이스에 넣을 때는 `parent`를 `{"data_source_id":"..."}`로 하고 `properties`에 열을 채운다.

## 고치기
- 말만 바꾸기: `update_content`에 바꿀 글(`old_str`, 그 페이지에 한 번만 나오게 길게)과 새 글.
- 이어 쓰기: `{"type":"insert_content","insert_content":{"content":"...","position":{"type":"end"}}}` (`start`, `after_content`와 `anchor`도 된다).
- 통째로 바꾸기: `replace_content`. 하위 페이지와 데이터베이스의 줄(`<page …>`, `<database …>`)을 그대로 남겨야 사라지지 않는다. 먼저 `page.retrieve_markdown`으로 읽는다.

완성된 본문의 예: `kit/templates/meetings.py`(회의록), `wiki.py`(첫 주 안내, 경비), `project.py`(프로젝트 개요), `content.py`(콘텐츠 기획), `hiring.py`(채용 공고와 면접 기록).
