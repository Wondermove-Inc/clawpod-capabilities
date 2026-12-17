# Status mapping and filled report example

## Status mapping (verified-research → this bundle)

| verified-research claim status | YouTube bundle `status` | Report verdict |
|---|---|---|
| `verified` (two independent or one authoritative primary source) | `supported` | 사실 확인 |
| `supported` (one direct source) | `supported` | 근거 있음(단일 출처) |
| `conflicted` (both sides recorded) | `contradicted` | 상충 |
| `unsupported` | `unsupported` | 근거 없음 |
| `unresolved`, or only the video itself says it | `partial` or `ambiguous` | 확인 안 됨 |

What the video says is evidence that it *was said* (timestamp + quote), not that it is true. A `fact` claim is `supported` only when verified-research backs it.

## Filled example (Korean)

Brief: "이 영상(https://youtu.be/dQw4w9WgXcQ)에서 배터리 수명 주장을 검증해 줘." Transcript imported from the transcript panel (`browser-transcript-panel`, ko).

```markdown
# 전기차 배터리 수명 영상 검증

## 요약
영상은 "20만 km를 달려도 배터리 용량 90% 유지"를 연구 결과로 제시하지만(0:06), 출처를 밝히지 않았고 독립 자료로 확인하지 못했다. 영상은 OO배터리 협찬 콘텐츠다(0:14). 핵심 주장은 **확인 안 됨**이다.

## 영상 및 자료 범위
- 영상: https://www.youtube.com/watch?v=dQw4w9WgXcQ (oEmbed 제목·채널만 확인)
- 자막: 스크립트 패널 수동 수집, 한국어, 3구간(0:00–0:20). 자동 자막 여부 미표시.
- 화면 속 그래프·수치는 보지 않았다(프레임 확인 도구 없음).

## 핵심 주장별 검증
| # | 주장 | 분류 | 영상 위치 | 외부 근거 | 판정 | 신뢰도 |
|---|---|---|---|---|---|---|
| 1 | 20만 km 주행 후에도 배터리 용량 90% 유지 | 사실 주장 | [0:06](https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=6s) "전기차 배터리는 20만 킬로미터를 달려도 용량의 90%를 유지합니다" | 영상이 말한 "최근 연구"를 찾지 못함 | 확인 안 됨 | 낮음 |
| 2 | OO배터리 협찬 | 협찬 | [0:14](https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=14s) "이 영상은 OO배터리의 협찬을 받아 제작되었습니다" | 영상 자체 고지 | 협찬 사실 확인 | 높음 |

## 의견·마케팅·협찬 구분
- 주장 1은 협찬사 제품과 관련된 수치이므로 마케팅 성격이 있다. 협찬 고지(0:14)는 주장 뒤에 나온다.

## 상충·불확실성·접근성 한계
- "최근 연구"의 저자·기관·연도가 없다. 차종·기후·충전 습관에 따라 결과가 달라질 수 있으나 이 영상은 조건을 밝히지 않았다.
- 자막 외 화면 자료는 확인하지 않았다.

## 시각 자료 확인
- 확인하지 않음(프레임 추출 미사용).

## 출처
1. 영상 스크립트 패널(한국어), 0:06, 0:14

검증 범위: `bundle.validate --transcript` 통과(주장 2건, 인용 2건 대조, 주장 1은 partial), 외부 출처 0건, 2026-12-17 KST 기준.
```
