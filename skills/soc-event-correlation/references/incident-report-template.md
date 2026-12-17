# Incident report template / 사고 보고서 템플릿

Copy the skeleton, fill it from the investigation, and delete rows you have no evidence for. Write in the reader's language (Korean labels below, English in parentheses). Rules:

- Every time is absolute: `YYYY-MM-DD HH:MM:SS` in UTC from the event, with KST (UTC+9) beside it. Never "T0+3m" or "어제 오후" in a report.
- Every row cites event ids. Unknowns are written as gaps, not filled.
- Defang indicators (`cdn-update[.]example`, `hxxps://`), never paste live links.
- The conclusion line states confidence (high / medium / low) and the weakest link that caps it.

## Skeleton

```markdown
# [보안 사고] <한 줄 결론> — <상태: 조사 중 / 봉쇄 / 종료>

| 항목 (Field) | 내용 |
|---|---|
| 사고 번호 (Case) | |
| 심각도 (Severity) | 긴급 Critical / 높음 High / 중간 Medium / 낮음 Low — 근거 한 줄 |
| 신뢰도 (Confidence) | 높음 / 중간 / 낮음 — 가장 약한 연결 |
| 최초 탐지 (Detected) | YYYY-MM-DD HH:MM KST (HH:MM UTC), 경보 id |
| 도달 단계 (Kill Chain) | |
| 영향 자산·계정 (Scope) | |
| 다음 업데이트 (Next update) | YYYY-MM-DD HH:MM KST, 담당 |

## 요약 (Summary)
3줄 이내: 무엇이, 어디까지, 지금 무엇을 하는가.

## 타임라인 (Timeline)
| UTC | KST | 호스트 | 사건 (Event) | ATT&CK | 근거 (Event id) |
|---|---|---|---|---|---|

## 침해 지표 (IOC)
| 유형 (Type) | 값 (Value, defanged) | 처음 본 시각 (UTC) | 출처 | 조치 |
|---|---|---|---|---|

## 영향 자산 (Assets)
| 자산·계정 | 역할·중요도 | 상태 (확인됨 / 의심 / 미확인) | 근거 |
|---|---|---|---|

## 조치 (Actions)
| 구분 | 조치 | 대상 | 담당 (Owner) | 기한 / 완료 시각 (KST) | 근거 |
|---|---|---|---|---|---|
| 즉시 (Do now) | | | | | |
| 확인 후 (Verify first) | | | | | |

## 공백과 대안 가설 (Gaps and alternatives)
- 공백: …
- 대안: … (반박 근거 / 남은 확인)
```

## Filled example (absolute times)

The [worked example](worked-example.md) as a report, with `T0` = 2026-12-16 01:42:10 UTC (10:42:10 KST). Entities are placeholders.

```markdown
# [보안 사고] WKS-2231 침해 후 SRV-DB1로 측면 이동 의심 — 봉쇄 진행 중

| 항목 (Field) | 내용 |
|---|---|
| 사고 번호 (Case) | IR-2026-1216-01 |
| 심각도 (Severity) | 높음 High — 핵심 DB 서버까지 측면 이동(Actions on Objectives) |
| 신뢰도 (Confidence) | 중간 — `proxy:77aa` → `wlog:22` 연결이 순서·최초 접근 근거뿐 |
| 최초 탐지 (Detected) | 2026-12-16 10:42 KST (01:42 UTC), EDR `edr:a1b2` |
| 도달 단계 (Kill Chain) | Actions on Objectives (측면 이동) |
| 영향 자산·계정 (Scope) | WKS-2231, 확산 의심 2대, 계정 j.kim, SRV-DB1 |
| 다음 업데이트 (Next update) | 2026-12-16 14:00 KST, SOC 당직 이OO |

## 요약 (Summary)
j.kim 계정으로 로그온한 WKS-2231에서 PowerShell이 rundll32를 실행해 위협 정보에 C2로 등록된 도메인과 통신했고, 9분 뒤 같은 계정이 처음으로 SRV-DB1에 네트워크 로그온함. WKS-2231 격리와 도메인 차단을 진행 중이며 최초 유입 경로는 아직 찾지 못함.

## 타임라인 (Timeline)
| UTC | KST | 호스트 | 사건 (Event) | ATT&CK | 근거 |
|---|---|---|---|---|---|
| 2026-12-16 01:30:10 | 10:30:10 | WKS-2231 | j.kim 대화형 로그온, logon id 0x3e7a | T1078 | `wlog:5f` |
| 01:42:10 | 10:42:10 | WKS-2231 | powershell.exe → rundll32.exe 실행 | T1059.001, T1218.011 | `edr:a1b2` |
| 01:45:12 | 10:45:12 | WKS-2231 | rundll32 → cdn-update[.]example HTTPS (EDR·프록시 같은 흐름) | T1071.001 | `edr:a1c0`, `proxy:77aa` |
| 01:51:40 | 10:51:40 | DC | j.kim이 SRV-DB1 Kerberos TGS 요청 | T1078 | `idp:6a` |
| 01:53:05 | 10:53:05 | SRV-DB1 | j.kim 네트워크 로그온(최근 30일 첫 접근) | T1021 | `wlog:22` |
| 01:58 ~ 02:02 | 10:58 ~ 11:02 | WKS-1187, WKS-3020 | 같은 도메인 조회 | T1071.001 | `proxy:81bd`, `proxy:83c1` |

## 침해 지표 (IOC)
| 유형 (Type) | 값 (defanged) | 처음 본 시각 (UTC) | 출처 | 조치 |
|---|---|---|---|---|
| 도메인 | cdn-update[.]example | 2026-12-16 01:45:12 | 프록시, 위협 정보 C2 등록 | 프록시·DNS 차단 |
| 파일 해시 (SHA-256) | 3f9a…c21e (rundll32가 불러온 DLL) | 2026-12-16 01:42:10 | EDR | EDR 차단 목록 |
| 계정 | `CORP\j.kim` | 2026-12-16 01:30:10 | Windows 로그온 | 세션 폐기·재설정 |

## 영향 자산 (Assets)
| 자산·계정 | 역할·중요도 | 상태 | 근거 |
|---|---|---|---|
| WKS-2231 | 사용자 PC, 중간 | 확인됨 | `edr:a1b2`, `edr:a1c0` |
| SRV-DB1 | 고객 DB, 핵심 | 의심(로그온만 확인, 실행 흔적 미확인) | `wlog:22` |
| WKS-1187, WKS-3020 | 사용자 PC, 중간 | 의심 | `proxy:81bd`, `proxy:83c1` |
| j.kim | IT 운영 계정, 높음 | 확인됨 | `wlog:5f`, `idp:6a` |
| EDR 미설치 서버 12대 | 다양 | 미확인(로그 없음) | 범위 점검 결과 |

## 조치 (Actions)
| 구분 | 조치 | 대상 | 담당 | 기한 / 완료 (KST) | 근거 |
|---|---|---|---|---|---|
| 즉시 | 네트워크 격리 | WKS-2231 | EDR 담당 박OO | 2026-12-16 11:20 완료 | `edr:a1b2` |
| 즉시 | 도메인 차단 | cdn-update[.]example | 네트워크 담당 최OO | 2026-12-16 11:25 완료 | `proxy:77aa` |
| 즉시 | 세션 폐기·비밀번호 재설정 | j.kim | IAM 담당 정OO | 2026-12-16 12:00 | `wlog:22` |
| 확인 후 | 메모리·디스크 이미지 수집 후 점검 | WKS-1187, WKS-3020 | SOC 이OO | 2026-12-16 15:00 | `proxy:81bd`, `proxy:83c1` |
| 확인 후 | 01:30 UTC 이전 메일·웹 로그에서 유입 경로 조사 | j.kim | SOC 이OO | 2026-12-16 15:00 | — |

## 공백과 대안 가설 (Gaps and alternatives)
- 공백: 최초 유입(Initial Access) 근거 없음. EDR 미설치 서버 12대는 깨끗함이 아니라 미확인. SRV-DB1의 프로세스 실행 기록 없음.
- 대안 H2(낮음): j.kim이 IT 운영자로서 스크립트를 실행 — 위협 정보 등록 도메인과 변경 티켓 부재로 약화됨, 본인 확인 전까지 열어 둠.
- 대안 H3(기각): 오탐 — 독립 출처 3곳(EDR, 프록시, Windows 로그)이 서로 확인함.
```
