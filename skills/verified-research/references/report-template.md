# Report template

Write the answer the user reads in this order. Hashes, snapshot paths and line numbers stay in the bundle; the report shows the publisher, date, link and a short quote.

1. **결론 (Conclusion)**: 2-3 sentences that answer the question, with the key number, its unit and reference period.
2. **발견 (Findings)**: one row per claim. Status is the bundle status; confidence is your judgement.
3. **상충 (Conflicts)**: each `conflicted` pair, both sides with their source, and why they differ (definition, period, scope, nominal vs real). Do not average them.
4. **한계 (Limits)**: what was not checked, sources that could not be fetched, degraded mode, as-of date.
5. **출처 (Sources)**: numbered list, publisher, title, date, URL. Mark primary sources.
6. **검증 범위 (one line)**: e.g. "bundle.validate 통과, 주장 4건, 출처 2건, 2026-12-17 기준".

Status words for readers: `verified` 확인됨, `supported` 근거 있음(단일 출처), `conflicted` 상충, `unsupported` 근거 없음. Never show `unresolved` claims as findings; list them under 한계.

## Filled example (Korean)

```markdown
# 2025년 최저임금 확인

## 결론
2025년 최저임금은 시간급 10,030원으로, 2024년(9,860원)보다 170원(1.7%) 올랐다[1][2]. 명목 기준 인상이며, 노동계는 실질임금 기준으로는 인상이 아니라고 주장한다[2].

## 발견
| # | 주장 | 상태 | 신뢰도 | 근거 |
|---|---|---|---|---|
| 1 | 2025년 최저임금은 시간급 10,030원이다. | 확인됨 | 높음 | 고용노동부 고시[1], 언론 보도[2] |
| 2 | 2025. 1. 1.부터 12. 31.까지 모든 사업장에 적용된다. | 근거 있음 | 중간 | 고용노동부[1] |
| 3 | 2024년 대비 인상률은 1.7%다. | 근거 있음 | 높음 | 고용노동부[1] |

## 상충
- 인상 여부: 정부는 명목 인상률 1.7%를 발표했다[1]. 노동계는 실질임금 하락을 이유로 반발했다[2]. 두 주장은 기준(명목/실질)이 달라 둘 다 기록한다. 실질 인상률 수치는 확인하지 않았다.

## 한계
- 물가상승률 자료를 수집하지 않아 실질 기준 인상 여부는 판단하지 않았다.
- 기준일: 2026-12-17. 이후 개정은 반영하지 않았다.

## 출처
1. 고용노동부, 「2025년 적용 최저임금 고시」, 2024-08-05, https://www.moel.go.kr/news/a (1차 자료)
2. 예시일보, 「내년 최저임금 1만30원…처음 1만원 넘어」, 2024-07-12, https://news.example.co.kr/a/1

검증 범위: `bundle.validate` 통과(상충 1건 기록), 주장 4건, 출처 2건, 2026-12-17 기준.
```
