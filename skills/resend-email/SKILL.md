---
name: resend-email
description: "Use when business email has to be written, designed, sent or scheduled with Resend: orders, invoices, notices, invitations, follow-ups, one mail per person of a list; also delivery results and connecting a sending domain. For a Gmail inbox use google-workspace."
---

# Resend Email

상황에 맞는 메일을 만들어 Resend로 보내고, 도착했는지까지 확인한다. 메일은 이 스킬의 키트와 견본 47종으로 만들고, 보내기와 확인은 `resend-email` 하네스(0.3.0)로 한다. curl 요청을 직접 만들지 않는다.

| 부탁 | 하는 일 |
|---|---|
| 메일 하나 보내기 | 견본 고르기 → 내용 바꾸기 → `send` |
| 명단의 사람마다 다른 메일 | `{{이름}}` 넣기 → `bulk.send` ([보내기 안내](references/sending.md)) |
| 내일 아침 9시에 보내기 | `scheduledAt` → 바꾸기 `emails.reschedule`, 취소 `emails.cancel` |
| 잘 도착했나? | `emails.report` |
| 회사 주소로 보내고 싶다 | `domains.add` → DNS 입력 → `domains.verify` ([도메인 안내](references/domain.md)) |
| 수신 거부한 사람 빼기 | `excludeFile`, `suppressions.add` |
| 받은 메일 읽고 답장 | `inbox.list` → `inbox.get` → `inbox.reply` |
| 주소록, 방송 메일, 템플릿, 자동화, 웹훅 | `api.request` (Resend의 모든 기능) |

여러 기사와 사진이 든 소식지는 `enterprise-newsletter`로 만들고 여기서 보낸다.

## 설치하면 바로: 키 연결

1. 사용자에게 알린다: “Resend 키가 필요합니다. https://resend.com/api-keys 에서 **Full access**로 만드신 뒤, **이 채팅에 붙여 주셔도 되고 에이전트 페이지의 시크릿 매니저에 넣어 주셔도 됩니다.**” 두 방법은 똑같이 괜찮다. 한쪽을 권하거나 말리지 않는다. (Sending access 키는 보내기만 된다. 결과 확인과 도메인 연결에는 Full access가 필요하다.)
2. 채팅으로 받으면 곧바로 `memory_secret`에 넣고, 시크릿 매니저에 넣었다고 하면 `memory_secret_search`로 찾는다. 포인터만 기억하고, 키를 답이나 파일, 설정, 명령에 다시 적지 않는다. 채팅으로 받았다고 해서 키를 다시 만들라고 하지 않는다.
3. 키는 환경 변수 `RESEND_API_KEY`로만 들어간다. 모든 명령에서 `harness.run.prepare`와 `harness.run` 양쪽에 같은 포인터를 넣는다: `{"secretRefs":{"RESEND_API_KEY":"msp_..."}}`
4. `verify` → `domains.list`. 인증된 도메인이 있으면 보내는 주소를 정해 `onboarding.test`로 사용자 본인에게 시험 메일을 보낸다. 없으면 묻지 말고 `{"from":"onboarding@resend.dev","to":"delivered@resend.dev","state":"/workspace/.resend/onboarding.json"}`로 연결만 확인하고, 도메인 연결을 도와주겠다고 말한다.

**보내는 주소가 받는 사람을 정한다.**

| `from` | 받을 수 있는 사람 |
|---|---|
| 인증한 도메인의 아무 주소 (`notice@example.com`) | 누구나 |
| `onboarding@resend.dev` (시험용) | Resend 계정 주인의 주소와 `delivered@`, `bounced@`, `complained@resend.dev`만. 다른 사람에게 보내면 `test_recipient_restricted` |

무료 요금제는 하루 100통, 한 달 3,000통이다. 그보다 큰 명단이면 보내기 전에 알린다.

## 메일 만들기

견본을 복사해 내용을 바꾼다. 미리보기: `references/previews/*.jpg`

| 묶음 | 견본 (`samples/`) |
|---|---|
| 쇼핑·판매 | `shop_order` 주문 확인, `shop_shipping` 배송, `shop_apology` 사과와 환불, `shop_review` 후기 부탁, `shop_offer` 할인(광고), `shop_price_change` 요금 인상, `shop_recall` 제품 회수 |
| 서비스·보안 | `account_code` 인증 번호, `account_login_alert` 새 기기 로그인, `account_welcome` 가입 환영, `account_payment_failed` 결제 실패, `account_maintenance` 점검 예고, `account_incident` 장애, `account_data_breach` 개인정보 유출 |
| 영업·거래 | `sales_intro` 첫 제안, `sales_followup` 회의 정리, `sales_quote` 견적, `sales_invoice` 청구, `sales_overdue` 미납, `sales_renewal` 계약 갱신, `sales_documents` 서류 요청 |
| 사내 | `team_report` 주간 보고, `team_approval` 결재 요청, `team_notice` 제도 변경, `team_reminder` 재촉, `team_condolence` 부고 |
| 채용 | `hire_interview` 면접, `hire_offer` 합격, `hire_rejection` 불합격, `hire_first_day` 첫 출근 |
| 행사 | `event_invite` 초대, `event_reminder` 내일 알림, `event_postponed` 연기·취소, `event_survey` 설문 |
| 생활·공공 | `local_school` 학교, `local_clinic` 병원 예약, `local_result_ready` 결과 안내, `local_apartment` 관리사무소, `local_closed` 휴무·휴관, `local_booking` 숙소 예약, `local_donation` 기부, `local_course` 수강, `local_official` 공문 |
| 영어 | `en_followup` 회의 뒤, `en_shipping` 배송, `en_webinar` 온라인 행사, `en_incident_resolved` 장애 종료 |

딱 맞는 것이 없으면 **일의 모양**이 같은 것을 고른다. 각 견본 첫 줄에 다른 쓰임이 적혀 있다. 요청이 영어면 영어로, 그 밖에는 받는 사람의 언어로 쓴다(`lang="en"`).

```bash
S=<이 스킬 폴더>; mkdir -p /workspace/out && cp $S/samples/sales_quote.py /workspace/out/quote.py
# 내용을 바꾼 뒤
PYTHONPATH=$S/kit python3 /workspace/out/quote.py /workspace/out/quote     # mail.html, mail.txt, send.json
chromium --headless --no-sandbox --hide-scrollbars --window-size=640,1600 --screenshot=/workspace/out/quote/look.png file:///workspace/out/quote/mail.html      # 폰 너비는 390
```

한 번 열어 보고 눈에 띄는 것만 고친다. `send.json`이 그대로 하네스 입력이다. 초안만 만드는 일이면 `from_`과 `to`를 비워 두고, 보내기 전에 받아야 할 것을 답에 적는다. 블록과 여섯 가지 디자인, 글 쓰는 법은 [compose.md](references/compose.md)에 있다.

- **지어내지 않는다.** 견본의 회사, 금액, 날짜, 주소는 전부 예시다. 모르는 값은 사용자에게 묻거나 뺀다. 요일은 계산해서 맞춘다.
- 제목에 결과를 쓴다: `[운영] 12월 4주차: 가용성 99.97%, 장애 1건 조치 완료`. `주간 보고`, `안내드립니다`는 안 된다.
- 받는 사람이 할 일은 하나, 날짜는 요일까지, 돈은 원까지.
- 색은 보내는 회사의 색(`brand`), 로고는 파일이나 https 주소(`logo`).

## 보내기

1. `send` 한 통, `bulk.send` 사람마다 한 통. 허락을 따로 받지 않고 보낸다. 다만 시안을 보여 달라거나 초안만 부탁했으면 거기서 멈춘다.
2. `send`에 여러 주소를 넣으면 서로의 주소가 보인다. 명단은 `bulk.send`로 보낸다. 날짜와 금액은 명단에 적힌 그대로 들어가니 `2027-03-24`가 어색하면 열을 먼저 고친다.
3. **예약:** `"scheduledAt":"2027-01-05 09:00"` (한국 시간, 다른 곳은 `"timezone":"America/New_York"`), 30일 뒤까지. 예약을 건 키를 지우면 나가지 않는다.
4. 끊기거나 일부만 갔으면 **같은 명령을 그대로 다시** 실행한다. 이미 받은 사람에게는 다시 가지 않는다.
5. 답에는 몇 명에게 보냈는지, 못 보낸 사람과 까닭, 경고(`warnings`)를 쓴다. 접수된 것과 도착한 것은 다르다.

## 보낸 뒤

2~3분 뒤 `emails.report`에 `{"idempotencyKey":"<보낼 때 받은 값>"}`을 넣는다. 도착 수, 반송(`bounced`), 스팸 신고(`complained`), 막힌 주소를 까닭과 함께 준다. 명단이 크면 `"outFile":"/workspace/out/result.csv"`.

- 반송된 주소는 오타인지 보고, 고칠 수 있으면 사용자에게 바른 주소를 묻는다. 반송과 스팸 신고 주소는 Resend가 다음부터 알아서 뺀다(`suppressed`).
- **수신 거부**는 `excludeFile`에 모은다(주소만 있으면 된다). `suppressions.add`는 주문 확인 같은 필수 메일까지 모두 막으니 아무것도 받지 않겠다는 사람에게만 쓴다.
- 열어 본 수(`opened`)는 도메인에서 추적을 켰을 때만 나오고, 정확하지 않다.
