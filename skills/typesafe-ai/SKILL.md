---
name: "typesafe-ai"
description: "Use when many items need the same judgment: sort, tag, score, screen, check against criteria or a source, or find duplicates in a spreadsheet, mailbox, folder or list, with a probability for each answer (TypeSafe). For formulas and charts use excel."
---

# TypeSafe AI

같은 판단을 수십 번에서 수만 번 되풀이하는 일을 몇 초에서 몇 분에 끝낸다. TypeSafe의 모델 Jev가 행마다 답과 확률을 주고, 자신 있는 답은 그대로 쓰고 나머지만 사람이 본다. 결과는 팀이 바로 쓰는 엑셀이다.

## 언제 쓰나

| 쓴다 | 쓰지 않는다 |
|---|---|
| 같은 질문을 30건 넘게 되풀이할 때, 다음 달에도 똑같이 할 때 | 몇 건뿐이거나 이유를 글로 설명해야 할 때: 직접 읽는다 |
| 정해진 답 가운데 고르기, 단계 매기기, 예/아니오 | 요약, 답장, 번역, 보고서: 직접 쓴다 |
| 많은 것 가운데 몇 개 골라내기, 놓치면 안 되는 것 먼저 보기 | 합계, 개수, 날짜 차이: 엑셀이나 코드로 계산해 열로 넣는다 |

사용자가 TypeSafe라고 말하지 않아도 이런 일이면 이 스킬로 한다. 많은 행을 직접 읽고 답을 적으면 줄이 밀리기 쉽다(한 모델은 200건을 직접 분류하다 40건 뒤부터 답이 어긋나 67%만 맞았다. 같은 자료에서 이 스킬은 92%).

**잰 값** (2026-12-29, `jev-1.14.0`, 사람이 정답을 매긴 공개 한국어 자료):

| 일 | 전체 | 기준을 넘은 답만 |
|---|---|---|
| 감상평 긍정·부정 600건 | 92% | 95% |
| 문장이 근거와 맞는지 600건 | 93% | 98% |
| 두 문장이 같은 말인지 519건 | 86% | 91% |
| 뉴스 제목을 7개 분야로 600건 (사람끼리도 갈린다) | 80% | 87% |

5,000건에 29초, 약 $0.08. 아래 견본 12종의 답 1,006개는 96~97%가 맞았다(돌릴 때마다 조금 다르고, 견본은 설명을 다듬은 것이라 실제 자료는 이보다 낮게 본다).

## 설치하면 바로: 키 연결

TypeSafe는 키가 있어야 쓴다. 설치 직후, 또는 키가 없을 때:

1. 사용자에게 알린다: “TypeSafe 키가 필요합니다. https://console.typesafe.ai/keys 에서 키를 만들어, 이 채팅에 붙여 주셔도 되고 에이전트 페이지의 시크릿 매니저에 넣어 주셔도 됩니다. 1만 건 분류에 몇백 원쯤 듭니다.” 두 방법은 똑같이 괜찮다. 한쪽을 권하거나 말리지 않는다.
2. 채팅으로 받은 키는 곧바로 `memory_secret`에 넣고, 시크릿 매니저에 넣었다고 하면 `memory_secret_search`로 찾는다. 포인터만 기억한다. 키를 답이나 파일, 명령에 다시 적지 않는다.
3. 그 포인터를 `exec.useSecrets`로 `env:TYPESAFE_API_KEY`에 넣고 확인한다: `python3 scripts/classify.py connect` → `연결됨`. 아니면 나온 까닭대로 한다.
4. 준비됐다고 알리고, 부탁할 수 있는 일을 사용자의 업무에 맞춰 세 가지 든다. 그 뒤로는 묻지 않고 이 키를 쓴다.

키가 없으면 분류하지 않는다. 기다리는 동안 정의 파일, 비용 어림(`estimate`), 정답표(`label`)까지는 만들어 둔다. `--standin`은 표 모양만 보는 지어낸 답이니 결과로 주지 않는다.

## 파일 전체: `scripts/classify.py`

엑셀·CSV·JSONL, 글이나 메일(.eml) 폴더, 사진 폴더와 정의 파일 하나를 넣는다. 설치할 것은 없다.

1. **일의 모양이 같은 견본을 고른다.** 분야가 달라도 된다. `definition.json`을 작업 폴더에 복사해 고친다. 미리보기 `references/previews/<견본>.jpg`는 실제 답이다.

| 일의 모양 | 견본 | 이런 일에도 |
|---|---|---|
| 맡을 곳으로 보내기 | `samples/inquiry` 고객 문의 → 담당 팀 | 콜센터 기록, 사내 요청, 제보, 문서함 |
| 종류와 급한 정도 | `samples/issue` 버그·이슈 | 장애 알림, 보안 경보, 서비스 요청, 앱 리뷰 |
| 급한 순서로 줄 세우기 | `samples/complaint` 시설 민원 | 안전 신고, 고장 접수, 상담 예약, 영업 문의 |
| 주제 × 감정 | `samples/survey` 주관식 설문 | 리뷰, 댓글, 퇴사 면담, 강의 평가 |
| 정해진 항목 붙이기 | `samples/expense` 카드 내역 → 계정과목 | 상품 분류, 직무 분류, 예산 항목, 자료 태그 |
| 기준표로 하나씩 점검 | `samples/resume` 지원서 | 공모 심사, 협력사 평가, 연구비 신청서 |
| 서술형 채점 | `samples/grading` 과학 답안 | 과제, 교육 평가, 상담 품질, 회의 약속 이행 |
| 걸리는 표현 찾기 | `samples/content` 광고 문구 | 표시·광고, 개인정보, 욕설, 회사 말투 |
| 조항·문단 점검 | `samples/clause` 계약 조항 | 약관, 규정 개정, 제안 요청서, 보험 약관 |
| 근거와 맞는지 | `samples/evidence` 보고서 문장 | AI가 쓴 글 검수, 기사 사실 확인, 인용 확인 |
| 같은 것 찾기 | `samples/duplicate` 거래처 | 고객 명단, 품목, 중복 문의, 두 시스템의 명단 맞추기 |
| 메일·문서 정리 | `samples/mail` | 결재 요청 골라내기, 수상한 메일 거르기 |

   **많은 것 가운데 골라내기**는 noul 하나면 된다: “`리뷰`는 다친 일이나 다칠 뻔한 일을 말하는가?” **중복 찾기**는 먼저 `python3 scripts/pairs.py 거래처.xlsx 이름 주소 -o 짝.csv`로 닮은 짝만 뽑고 그 표를 돌린다. **사진**은 `samples/content/image.json`.

2. **정의를 쓴다.** 항목은 `references/definition.md`, 설명 쓰는 법은 `references/guide.md`. 정확도는 거의 다 여기서 갈린다: 선택지마다 맡는 것과 아닌 것, 단계마다 정도가 아니라 **상황**. `send`에 적은 열만 밖으로 나간다. 전화번호·이메일·주민등록번호·카드번호를 가리려면 `"mask": true`.
3. **보낼 내용과 비용을 본다.** `python3 scripts/classify.py estimate 자료.xlsx 정의.json`
4. **20건을 먼저 돌려 읽는다.** `run … --limit 20`은 전체에서 고르게 뽑아 답을 화면에 보여 준다. 드문 것을 찾는 일이면 100건. 틀린 답을 보고 하고 싶은 설명이 바로 빠진 조건이다. 정의에 적고 다시 돌린다.
5. **전체를 돌린다.** `python3 scripts/classify.py run 자료.xlsx 정의.json -o 결과.xlsx`. 끊기거나 실패한 행이 있으면 같은 명령을 다시 실행한다. 받은 답은 다시 묻지 않고, 기준(`auto`, `--auto 0.9`)만 바꿀 때도 돈이 들지 않는다.
6. **믿을 만한지 잰다.** 돈, 사람, 안전에 대한 일이거나 되풀이해 쓸 정의면 꼭: `label`로 40행을 뽑아 사용자에게 정답을 받고 `check`를 돌린다. 정확도, 헷갈리는 선택지, 틀린 글, 추천 기준이 나온다. 사용자가 답할 수 없으면 직접 매기고 그렇게 밝힌다(`references/guide.md`). 억울한 쪽과 놓치는 쪽 가운데 무엇이 더 나쁜지도 여기서 정한다. 안 쟀으면 안 쟀다고 말한다.

```bash
python3 scripts/classify.py label 자료.xlsx 정의.json -n 40 -o 정답표.xlsx
python3 scripts/classify.py check 정답표.xlsx 정의.json
```

7. **전한다.** 결론부터: 무엇이 몇 건인지, 먼저 볼 것, 사람이 봐야 할 행 수, 비용, 잰 정확도. 그리고 엑셀. ‘사람이 볼 것’의 노란 칸에서 답을 고르면 ‘결과’와 ‘요약’이 따라 바뀌고, 자료를 바꿔 다시 만들어도 적은 답은 따라간다. 눈으로 볼 때는 `references/guide.md`의 ‘엑셀을 그림으로 보기’대로 한다.

시트: 요약(건수, 차트, 비용) · 결과(원본 열 + 답, 확률, 2순위) · 사람이 볼 것(까닭과 확정 칸) · 기준 · 실패(있을 때).

**“하나도 놓치면 안 돼요”**에는 `watch`와 `words`를 쓰고 `references/guide.md`의 ‘놓치면 안 될 때’를 따른다. **매주 되풀이**되면 정의 파일을 남겨 두고 `cron`으로 새 자료만 돌린다.

## 한두 건, 또는 다른 프로그램 안에서: curl

`answers.department.choice`와 `answers.department.probabilities`를 읽는다. 질문은 네 가지다: `choice`(하나 고르기), `score`(단계), `noul`(예일 확률), `box`(사진 속 위치). `confidence`는 정답률이 아니다.

```bash
curl --fail-with-body --silent --show-error --max-time 60 \
  -X POST https://api.typesafe.ai/v1/systemone \
  -H "Authorization: Bearer $TYPESAFE_API_KEY" \
  -H "Content-Type: application/json" \
  -d @- <<'JSON'
{
  "state": "고객이 같은 금액이 두 번 청구되었다고 문의했다.",
  "model": "jev-latest",
  "questions": {
    "department": {
      "type": "choice",
      "instructions": "이 문의를 담당할 팀을 선택하라.",
      "criteria": {
        "billing": "결제, 청구, 환불",
        "technical": "제품 오류, 연동 장애",
        "hold": "근거 부족으로 판단 보류"
      }
    }
  }
}
JSON
```

한 건에 0.2초쯤이라 챗봇이나 업무 프로그램의 갈림길에 넣을 수 있다. 공식 규격: https://docs.typesafe.ai/llms.txt · https://api.typesafe.ai/openapi.json
