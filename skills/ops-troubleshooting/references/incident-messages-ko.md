# Incident updates and handoffs

For the people waiting on a fix or taking it over, while the full write-up follows [reporting.md](reporting.md). Short message in the room's language: status or request first, no field labels, leave out what does not apply. Take the owner and decision maker from `ORGANIZATIONS.md` and `WORKFLOW.md`, and record shared work where those files or the active execution settings say (ClawPod Tasks when that is the shared record).

What the reader needs:

- **Update:** severity and state, impact in numbers with their source, confirmed facts apart from what is still unknown, action under way and who does it, time or condition of the next update. Send one when something changed or the promised time comes.
- **Handoff:** last checked state and time, done and pending work, the next step, how to tell it is finished, risks and rollback, contact. Responsibility moves when the other side accepts; say what happens if they don't answer.
- **Escalation:** what is blocked, what gets worse and when, what was tried, the one decision needed, from whom, by when.
- **Closing:** recovery evidence from a fresh run, what remains, follow-ups with owner and date.
- **Security incidents** also name the affected assets and accounts, containment, and where the evidence is kept; point to restricted evidence instead of pasting it. The analysis comes from `soc-event-correlation`.

## Example: update

> **[SEV2 진행 중] 결제 API 응답 지연, 2차 업데이트 (2026-12-17 02:40 KST)**
>
> - 영향: 02:10부터 결제 요청 약 18%가 5초 이상 지연, 실패는 0.4%(결제 대시보드 기준). 조회·로그인은 정상
> - 확인된 사실: DB 커넥션 풀 50개가 모두 사용 중. 02:00 시작한 정산 배치와 겹침
> - 조치 중: 02:34 정산 배치 일시 중지, 결제 지연률 18% → 3%로 감소 중(박준호)
> - 아직 모름: 배치가 평소보다 커넥션을 많이 잡은 이유
> - 역할: 사고 지휘 김민수, 조치 박준호, 고객 공지 이지은
>
> 다음 업데이트: **03:10 KST** 또는 지연률이 1% 아래로 내려가면 즉시.

## Example: handoff

> 서연님, **결제 API 지연 후속 작업을 인계**드립니다. "인수합니다"라고 답해 주시면 그때부터 서연님 담당입니다.
>
> - 현재 상태(18:30 KST 확인): 지연률 0.2%로 정상, 정산 배치는 중지한 상태
> - 다음 할 일: 21:00에 정산 배치를 커넥션 10개 제한으로 다시 실행
> - 끝난 기준: 배치 완료, 실행 중 결제 지연률 1% 미만 유지
> - 위험: 지연률이 1%를 넘으면 배치를 다시 중지해 주세요. 되돌리는 방법은 런북 4장에 있습니다
> - 연락: 저는 내일 09:00 KST부터 확인합니다. 급하면 운영 당직 박준호
>
> 20:30까지 답이 없으면 배치는 다시 실행하지 않고 내일 아침 제가 진행하겠습니다.
