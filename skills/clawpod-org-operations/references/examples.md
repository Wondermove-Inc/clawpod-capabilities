# Filled examples

The template fields are a checklist to think through, not the message. The reader gets a short message in the language of the room: the ask and the deadline first, then only the fields that change what they do. Leave out empty fields, `해당 없음`, field labels, and `[system-of-record reference]` placeholders; when no task service is designated, say so in one line and deliver in the room. Check every date against the calendar (요일 included) and use KST.

## 1. Review request (family 6, Engineering pack)

Brief: the marketing team asked the agent to get design review of landing page draft v2 so development can start Monday.

> 지은님, 12월 프로모션 랜딩페이지 **시안 v2 리뷰**를 부탁드립니다. **12/18(금) 18:00 KST까지** 승인 또는 수정 의견을 주시면 12/21(월)에 개발을 시작합니다.
>
> - 바뀐 점: 히어로 카피 교체, CTA 버튼 색상 변경(데스크톱·모바일 1페이지)
> - 봐 주셨으면 하는 부분: 브랜드 가이드 준수, CTA 글자와 배경 대비
> - 시안: https://www.figma.com/design/abc123/promo-landing (v2 페이지)
>
> 금요일 18시까지 의견이 없으면 v1 기준으로 개발을 시작하고, v2 반영은 다음 주에 다시 여쭙겠습니다. 이 조직에는 지정된 작업 관리 서비스가 없어 이 방에서 요청드립니다.

Fields used: decision authority (지은님), deadline, change summary, review focus, evidence link, default action if no response. Dropped: priority, tests, rollback, merge criteria (none apply).

## 2. Incident update (family 7, SRE pack)

Brief: payment API latency incident, second update to the incident channel.

> **[SEV2 진행 중] 결제 API 응답 지연, 2차 업데이트 (2026-12-17 02:40 KST)**
>
> - 영향: 02:10부터 결제 요청 약 18%가 5초 이상 지연, 실패는 0.4%(결제 대시보드 기준). 조회·로그인은 정상
> - 확인된 사실: DB 커넥션 풀 50개가 모두 사용 중. 02:00 시작한 정산 배치와 겹침
> - 조치 중: 02:34 정산 배치 일시 중지, 결제 지연률 18% → 3%로 감소 중(박준호)
> - 아직 모름: 배치가 평소보다 커넥션을 많이 잡은 이유
> - 역할: 사고 지휘 김민수, 조치 박준호, 고객 공지 이지은
>
> 다음 업데이트: **03:10 KST** 또는 지연률이 1% 아래로 내려가면 즉시.

Fields used: status/severity, impact with numbers and source, confirmed facts separate from unknowns, actions with owners, roles, next update time.

## 3. Handoff (family 5, common)

Brief: the agent's working day ends; it hands the customer data migration to the night operator.

> 서연님, **고객 데이터 이전 작업을 인계**드립니다. 이 메시지에 "인수합니다"라고 답해 주시면 그때부터 서연님 담당입니다.
>
> - 현재 상태(18:30 KST 확인): 3개 배치 중 1·2번 완료(고객 412,000건), 3번 배치 대기
> - 다음 할 일: 3번 배치를 21:00에 시작(`migrate --batch 3`), 끝나면 건수 대조 스크립트 실행
> - 확인 기준: 원본과 이전 대상의 고객 수가 같고 대조 스크립트 불일치 0건
> - 위험: 3번 배치 중 오류율 1%를 넘으면 중지하고 저에게 알려 주세요. 되돌리기 절차는 런북 4장에 있습니다
> - 연락: 저는 내일 09:00 KST부터 다시 확인합니다. 급하면 운영 당직 박준호
>
> 인수 답변이 20:30까지 없으면 3번 배치는 시작하지 않고 내일 아침 제가 진행하겠습니다.

Fields used: last-verified state and time, completed/pending work, next actions, acceptance criteria, risks, contact map, explicit acceptance and the default if it does not come.
