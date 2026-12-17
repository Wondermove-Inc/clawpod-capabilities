# 장애 보고서 예시 (한국어, 채운 예)

[reporting.md](reporting.md)의 구조를 한국어로 채운 예시다. 호스트명·시각·명령은 예시 값이다. 시각은 KST를 먼저 쓰고 증거 기록의 UTC를 함께 둔다. 사실, 추론, 권고를 섞지 않는다.

---

## wm-build-01 nginx 중단 (디스크 가득 참) — 복구 완료

**요약:** 루트 디스크가 100%까지 차 nginx가 로그를 쓰지 못하고 종료됨(원인 확정). 로그 정리는 담당자가 수행했고 nginx 재시작 후 정상 응답을 확인함(복구).

| 항목 | 내용 |
|---|---|
| 대상 | `wm-build-01` (`exec host:"node"`, `hostname` 일치 확인 2026-12-17 14:06 KST) |
| 영향 | 사내 빌드 포털 접속 불가, 14:02~14:31 KST 약 29분 |
| 상태 | 복구, 후속 조치 2건 진행 중 |
| 확인 범위 | overview, disk, services, journal, ports 모두 확인(미확인 구간 없음) |

### 타임라인

| KST (2026-12-17) | UTC | 사건 | 근거 |
|---|---|---|---|
| 13:58 | 04:58Z | `/` 사용률 100% 첫 기록 | journal "No space left on device" |
| 14:02 | 05:02Z | nginx 종료(`failed`, result `exit-code`) | `host.services --unit nginx` |
| 14:05 | 05:05Z | 사용자 신고 "빌드 포털이 안 열림" | 방 메시지 |
| 14:07 | 05:07Z | `triage.host`: `DISK_SPACE`·`FAILED_UNITS` critical | evidence `collectedAt` 05:07:12Z |
| 14:24 | 05:24Z | 담당자 김OO이 `/var/log/app/debug-*.log` 41GB 삭제, 사용률 63% | `host.disk` 재실행 |
| 14:27 | 05:27Z | `remediate.plan` → 같은 턴에 `remediate.apply` (nginx 재시작) | plan `7c1e…`, `verified:true` |
| 14:31 | 05:31Z | 포털 HTTP 200, 15분간 재시작 0회 | `net.reach --port 443`, `host.services --unit nginx` |

### 증거

- `DISK_SPACE` (critical): `/` 100.0%, `df -P -k -l` (05:07:12Z, `wm-build-01`).
- `FAILED_UNITS` (critical): `nginx.service loaded failed failed`, `systemctl list-units --state=failed`.
- journal: `nginx[2211]: open() "/var/log/nginx/access.log" failed (28: No space left on device)`.

### 원인

- **확정:** 디스크 100% → nginx 로그 열기 실패(errno 28) → 프로세스 종료. 근거 두 가지: `DISK_SPACE` 발견과 같은 시각 journal의 errno 28 행.
- **추론:** 12-15 배포에서 `app` 서비스의 디버그 로그 레벨이 켜진 채 남은 것으로 보임(`change.recent`에서 `/etc/app/app.yaml` 12-15 수정). 배포 담당 확인 전까지 추론으로 둔다.

### 조치

- 담당자 수행: 디버그 로그 41GB 삭제(허용 목록 밖이라 권고로 전달, 김OO 수행).
- 에이전트 수행: `service.restart nginx` (plan `7c1e…`), `effects`: `restarted systemd unit nginx.service`, 검증 통과.

### 권고

| 담당 | 변경 | 기대 효과 | 되돌리기 |
|---|---|---|---|
| 앱 담당 | `/etc/app/app.yaml`의 `log.level`을 `info`로 복원 후 `systemctl restart app` | 로그 증가 하루 3GB → 0.2GB 수준 | 이전 파일로 복원 |
| 인프라 담당 | `/etc/logrotate.d/app`에 `daily`, `rotate 7`, `compress`, `maxsize 1G` | 같은 장애 재발 방지 | 파일 삭제 |

### 후속

- 디스크 85% 경고 알림 추가(현재 95%에서만 알림).
- 배포 체크리스트에 로그 레벨 확인 항목 추가.

---

## 미확인 구간이 있을 때의 요약 문구

systemd나 journal을 읽지 못한 경우(`summary.status: "degraded"`, `healthy: null`):

> **요약:** 디스크·메모리·포트에서는 문제를 찾지 못함. 단, 이 환경에서 systemd와 journal을 읽을 수 없어(`SYSTEMD_UNAVAILABLE`, `JOURNAL_UNAVAILABLE`) 서비스 상태와 오류 로그는 **미확인**. 정상으로 판단하지 않음. 사용자 노드에서 `exec host:"node"`로 다시 확인 필요.
