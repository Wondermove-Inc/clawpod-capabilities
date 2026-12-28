# 자주 하는 일

여러 개를 바꿀 때는 하나씩 부르지 말고 계획 파일 하나로 `api.run`에 넘긴다.

## 이번 스프린트에서 밀린 것 정리
1. `jira.issues.search`, jql `sprint in openSprints() AND statusCategory != Done AND duedate < now() ORDER BY duedate ASC`, `allPages`. 프로젝트를 말했으면 `project = OPS AND`를 앞에.
2. 사람별로 묶고, 막힌 까닭을 읽는다: `fields`에 `issuelinks,comment`. 다른 이슈가 막고 있으면 그것이 먼저다.
3. 답: 몇 개 중 몇 개가 밀렸나, 가장 급한 셋(이름, 담당, 며칠), 막는 것, 제안. 표는 길어야 열 줄.

자주 쓰는 JQL: 나에게 온 것 `assignee = currentUser() AND statusCategory != Done`, 사흘 안에 끝날 것 `duedate <= 3d`, 멈춘 것 `statusCategory = "In Progress" AND updated <= -7d`, 담당 없는 것 `assignee is EMPTY AND statusCategory != Done` (기한이 있는 것만: `AND duedate is not EMPTY`), 지난주에 끝난 것 `statusCategoryChangedDate >= -7d AND statusCategory = Done`, 막힌 것 `issueLinkType = "is blocked by"`.

## 회의록에서 할 일을 뽑아 이슈로
```python
import sys; sys.path.insert(0, '<this skill>/kit')
from atlassian_kit import *
SITE = 'https://<이름>.atlassian.net'            # 이슈를 조회한 답의 self에 있다
p = Plan()
a = p.issue('OPS', '작업', '배포 공지 초안을 쓴다', '회의(1/4)에서 정한 일입니다.\n\n### 됐다고 말하는 조건\n- [ ] 팀이 확인했다', assignee='<account id>', due='2027-01-06', labels=['회의'])
b = p.issue('OPS', '작업', '배포한다', '…', assignee='<account id>', due='2027-01-12')
p.link(a, b, 'Blocks')                        # a가 b를 막는다
p.page('<space id>', '2027-01-04 주간 회의: 배포일 확정', f':::success\n배포는 {{2027-01-12}} 오전 10시.\n:::\n\n## 할 일\n- <{SITE}/browse/{a}>\n- <{SITE}/browse/{b}>')      # <주소>는 제목과 지금 상태로 보인다
p.save('/workspace/out/plan.json')
```
페이지의 모양은 `kit/templates/confluence/meeting.md`. 이름은 `users.search`로 account id를 찾는다. 담당이나 날짜를 말하지 않은 일은 비워 두고 답에서 알린다. 이미 같은 이슈가 있는지 먼저 찾는다.

## 상태 바꾸기, 배정, 기한, 링크, 시간
- 상태: `jira.issues.transitions.list` → `jira.issues.transition` (`body`는 `{"transition":{"id":"31"}}`). 사용자가 말한 이름과 같은 것을 먼저 찾고, 없으면 `to.statusCategory.key`(`new`, `indeterminate`, `done`)로 고른다.
- 링크: `POST /rest/api/3/issueLink`(`p.link`), 종류 이름은 `/rest/api/3/issueLinkType`.
- 쓴 시간: `POST /rest/api/3/issue/OPS-1/worklog` `{"timeSpentSeconds":5400,"started":"2027-01-04T14:00:00.000+0900"}`.
- 스프린트: 보드는 `/rest/agile/1.0/board?projectKeyOrId=OPS`, 스프린트는 `/board/<id>/sprint`, 넣기 `POST /sprint/<id>/issue {"issues":["OPS-1"]}`, 시작 `POST /sprint/<id> {"state":"active","startDate":…,"endDate":…}`, 끝 `{"state":"closed"}`. 백로그로 `POST /backlog/issue`.
- 첨부: `jira.issues.attachments.add`, 받기 `jira.issues.attachments.get` (`attachmentId`, `outputPath`).

## 있는 페이지 고치기
```python
g = json.load(open('/workspace/out/page.json'))['data']          # confluence.pages.get, body-format atlas_doc_format
doc = json.loads(g['body']['atlas_doc_format']['value'])
print(read(doc))                                                # 읽을 수 있는 글로
print(replace(doc, '2.1%', '1.9%'), '곳')                         # 말만 바꾼다. 0이면 못 찾은 것이다
section(doc, '도움이 필요한 것', ':::success\n도장을 받았습니다.\n:::')   # 한 제목 아래를 새로 쓴다. note가 나오면 읽는다
json.dump({'id': g['id'], 'status': 'current', 'title': g['title'], 'version': {'number': g['version']['number'] + 1, 'message': '숫자 갱신'},
           'body': {'representation': 'atlas_doc_format', 'value': json.dumps(doc, ensure_ascii=False)}}, open('/workspace/out/update.json', 'w'), ensure_ascii=False)
```
`confluence.pages.update {"site":"work","pageId":"…","bodyPath":"/workspace/out/update.json"}`. 409는 그사이 누가 고쳤다는 뜻이다: 다시 받아서 같은 변경을 한 번 더 한다. 페이지 전체를 새 글로 덮지 않는다. 그림, 매크로, 남의 댓글 자리가 사라진다.

이슈 설명도 같다: `fields.description`이 문서이고 `jira.issues.update`의 `body`(`{"fields":{"description":doc}}`)로 돌려준다.

댓글은 파일로 써서 `bodyPath`로 준다. Jira `jira.issues.comments.create`: `{"body": adf("…")}`. Confluence `confluence.comments.create`: `{"pageId":"…","body":{"representation":"atlas_doc_format","value":"<adf JSON>"}}`.

## 살아 있는 이슈 목록이 든 페이지
`[[jira: JQL]]`은 사이트 주소와 번호를 알아야 표로 보인다: `--site https://<이름>.atlassian.net --cloud <cloudId>`. cloudId는 `https://<이름>.atlassian.net/_edge/tenant_info`(로그인 없이 열린다)에 있다. 없으면 검색으로 가는 링크가 된다. 보는 사람은 자기 권한으로 볼 수 있는 이슈만 본다.

## 공간과 페이지
공간 만들기 `POST /wiki/api/v2/spaces` `{"key":"TEAM","name":"주문팀"}`, 라벨 `POST /wiki/rest/api/content/<id>/label` `[{"prefix":"global","name":"장애"}]`, 옮기기 `PUT /wiki/rest/api/content/<id>/move/append/<새 부모>`, 하위 페이지 `GET /wiki/api/v2/pages/<id>/children`.

CQL: 최근 고친 것 `type = page AND lastmodified > now("-7d")`, 본문까지 `text ~ "환불"`, 한 공간 `space = "TEAM"`.
