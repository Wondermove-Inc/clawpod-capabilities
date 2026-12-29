# 보내기

`cli_harness`로 `harness.run.prepare` 다음 `harness.run`. 파일 주소는 모두 절대 경로로 쓴다. `send.json`의 내용이 그대로 입력이다.

```text
send       {"from":"서지안 <jian@example.com>","to":"choi@example.com","subject":"…","htmlFile":"/workspace/out/quote/mail.html","textFile":"/workspace/out/quote/mail.txt","attachment":"/workspace/out/견적서.pdf"}
bulk.send  {"from":"인사팀 <hr@example.com>","recipientsFile":"/workspace/out/staff.csv","excludeFile":"/workspace/out/left.csv","subject":"{{이름}}님, …","htmlFile":"…","textFile":"…","scheduledAt":"2027-01-05 09:00"}
```

## 명단

- `recipientsFile`: 엑셀에서 저장한 CSV(한글 그대로), 탭 글, JSON, 한 줄에 `kim@example.com,김민수`. 또는 `to`에 `[{"email":"kim@example.com","이름":"김민수"}]`.
- 열 이름이 필드가 된다: 제목, 본문, 머리글(`headers`)에 `{{이름}}`, 빈칸이면 `{{이름|고객}}`. 주소 안(`https://example.com/u?m={{회원번호}}`)에서는 저절로 부호화된다. 키트의 `save`가 찍는 `fields`와 명단의 열 이름을 맞춘다.
- 보내기 전에 `"dryRun":true,"previewDir":"/workspace/out"`으로 첫 사람 것을 본다. 명단에 있는 주소를 `to`에 함께 쓰면 그 줄만 보낸다(명단에 없는 주소에는 `{{이름}}`이 그대로 나간다). 실제 사람에게 가지 않는 시험은 `delivered+user1@resend.dev`, `bounced+user2@resend.dev`.
- 겹치는 주소는 한 번만 간다. `excludeFile`의 사람은 빠진다. `cc`, `bcc`는 사람마다 한 통씩 복사된다.
- 사람마다 줄 수가 다른 표(주문 품목 등)는 필드로 안 된다. 스크립트에서 사람마다 `Mail`을 만들어 `send`로 보낸다.

## 끊겼을 때

같은 명령을 그대로 다시 실행한다. `next`가 나오는 동안 되풀이한다(한 번에 700명쯤). 새 답의 `already_sent`는 이미 받은 사람이다.

| 상태 | 뜻과 할 일 |
|---|---|
| `failed` | Resend가 거절했다. 까닭(`provider_rejected`, `test_recipient_restricted`, `unauthorized`)을 고치고 다시 |
| `unknown` | 답이 없었다. 나갔을 수도 있다. 24시간 안에 다시 실행하면 두 번 가지 않고 정리된다. 하루가 지나면 `unknown_expired`: Resend의 Emails에서 그 주소를 찾아보고, 안 나갔을 때만 새 `idempotencyKey`로 |
| `not_attempted` | 아직 안 보냈다. 하루 한도(`daily_quota_exceeded`)면 한국 시간 아침 9시(UTC 0시) 뒤에 다시 |

- 제목, 글, 사진, 머리글을 바꾸면 새 메일이라 모두에게 다시 간다. 예약 시각만 바꾸면 다시 가지 않는다(`emails.reschedule`로 옮긴다).
- 똑같은 메일을 일부러 다시 보내려면(매달 알림) `"idempotencyKey":"reminder-2027-02"`처럼 새 이름을 준다. 취소한 예약을 다시 보낼 때도 같다.
- `send`가 시간 초과나 5xx로 끝나면 바꾸지 말고 24시간 안에 다시 실행한다.

## 사진, 첨부, 머리글

- `<img src="images/a.jpg">`처럼 메일 옆에 있는 사진은 메일 안에 넣어 보낸다. `https://`는 링크로 남는다.
- `"attachments":"[{\"path\":\"/workspace/out/a.pdf\",\"filename\":\"견적서.pdf\"},\"https://example.com/guide.pdf\"]"`. 메일 하나에 40MB까지. 큰 파일은 링크가 낫다.
- 광고와 소식 메일에는 수신 거부 버튼을 단다. 키트의 `footer(unsubscribe=…)`가 `List-Unsubscribe`를 넣는다. 한 번 눌러 처리되는 주소(POST를 받는 https)라면 `headers`에 `"List-Unsubscribe-Post":"List-Unsubscribe=One-Click"`도 넣는다. 지메일과 야후는 하루 5,000통 넘게 보내는 곳에 이것을 요구한다.

## 받은 메일

도메인에 수신을 켜면(`domains.add`에 `"receiving":true`) `inbox.list`, `inbox.get`(`"outDir":"/workspace/in/1"`이면 본문과 첨부를 저장), `inbox.reply`(`id`, `from`, 글이나 파일)가 된다. 답장은 같은 대화로 묶인다. 이미 회사 메일을 쓰는 도메인이면 `reply.example.com`처럼 따로 등록한다. 그러지 않으면 회사 메일이 끊긴다.

## 나머지 기능

`api.request {"method":"POST","path":"/contacts","body":"{\"email\":\"kim@example.com\",\"segments\":[{\"id\":\"…\"}]}"}`. 주소록(`/contacts`), 묶음(`/segments`), 주제별 수신 동의(`/topics`), 방송 메일(`/broadcasts`, `/broadcasts/{id}/send`), 템플릿, 자동화, 웹훅, 수치(`/emails/metrics`), 사용량(`/usage`). 모양은 https://resend.com/docs/api-reference 에서 확인한다. 한 번만 보이는 비밀 값(웹훅 서명 등)은 답에서 가려지니 `outFile`로 받아 `memory_secret`에 옮기고 파일을 지운다.
