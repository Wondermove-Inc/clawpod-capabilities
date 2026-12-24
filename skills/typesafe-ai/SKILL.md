---
name: "typesafe-ai"
description: "Use when the user asks to classify, choose among given options, or score supplied material with probabilities through TypeSafe: one item or a whole spreadsheet, mailbox, or folder. Not for the agent's own planning choices or simple answers."
---

# TypeSafe AI

TypeSafe의 모델 Jev는 주어진 자료(`state`)에 대해 정해 둔 질문에 답과 확률을 준다. 글을 쓰거나 계산하지는 못한다. 질문은 네 가지다: `choice`(선택지 중 하나), `score`(단계), `noul`(예일 확률), `box`(사진 속 위치).

키: TypeSafe 키 포인터를 `exec.useSecrets`로 `env:TYPESAFE_API_KEY`에 주입한다. 키가 없거나 호출이 실패하면 원인을 알리고 결과 없음으로 처리한다.

## 한 건: curl

예시 입력을 바꿔 실행하고 `answers.department.choice`와 `answers.department.probabilities`를 읽는다. 1순위 확률이 낮으면 근거를 보충하거나 보류한다. `confidence`는 정답률이 아니다.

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

## 파일 전체: `scripts/classify.py`

엑셀·CSV·JSONL, 글이나 메일(.eml) 폴더, 사진 폴더와 정의 파일 하나를 넣으면 팀이 바로 쓰는 엑셀이 나온다. 설치할 것은 없다.

1. **가까운 견본을 고른다.** 미리보기로 모양을 보고 `definition.json`을 작업 폴더에 복사해 고친다. 미리보기는 견본을 `--standin`으로 돌린 그대로이고, 답은 지어낸 것이다.

| 일 | 견본 | 미리보기 | 배울 점 |
|---|---|---|---|
| 고객 문의를 팀에 배정 | `samples/inquiry` | `references/previews/inquiry.jpg` | 선택지마다 맡는 일과 아닌 일, ‘해당 없음’ 가려내기, 팀별 기준 |
| 설문·리뷰 주관식 | `samples/survey` | `references/previews/survey.jpg` | 주제 × 감정 교차표 |
| 민원 긴급도 | `samples/complaint` | `references/previews/complaint.jpg` | 단계 채점, 놓치면 안 되는 답(`watch`, `words`), 가중 점수와 순위 |
| 카드 내역 계정과목 | `samples/expense` | `references/previews/expense.jpg` | 보류 선택지, 금액 합계, 앞 답에 따라 보는 질문 |
| 지원서 기준 확인 | `samples/resume` | `references/previews/resume.jpg` | 기준을 하나씩 나눠 묻기. 합격은 사람이 정한다 |
| 메일·문서 정리 | `samples/mail` | `references/previews/mail.jpg` | JSONL, 수상한 메일 먼저 거르기 |
| 광고 문구·사진 검수 | `samples/content` | `references/previews/content.jpg` | 예/아니오 점검표. 사진은 `samples/content/image.json` |

2. **정의를 쓴다.** 항목은 `references/definition.md`, 선택지 쓰는 법은 `references/guide.md`. `send`에 적은 열만, 적힌 그대로 밖으로 나간다. 이메일·전화번호·주민등록번호·카드번호를 가리려면 `"mask": true`.
3. **보낼 내용과 비용을 본다.** `python3 scripts/classify.py estimate 자료.xlsx 정의.json`
4. **처음 쓰는 정의는 정답과 견준다.** `label`로 40행을 뽑아 사용자에게 정답을 받고 `check`를 돌린다. 정확도, 헷갈리는 선택지, 놓친 행, 추천 기준이 나온다(`references/previews/check.jpg`). 고칠 설명을 고치고, 추천 기준은 `auto`에, 답한 모델 버전은 `model`에 적는다. 사용자가 바로 결과를 원하면 건너뛰고, 정확도를 확인하지 않았다고 알린다.

```bash
python3 scripts/classify.py label 자료.xlsx 정의.json -n 40 -o 정답표.xlsx
python3 scripts/classify.py check 정답표.xlsx 정의.json
```

5. **돌린다.** `python3 scripts/classify.py run 자료.xlsx 정의.json -o 결과.xlsx`. 먼저 `--limit 20`으로 답과 실제 비용을 보면 좋다. 끊기거나 실패한 행이 있으면 같은 명령을 다시 실행한다. 받은 답은 `결과.answers.jsonl`에 있어 다시 묻지 않고, 기준(`auto`, `--auto 0.9`)만 바꿀 때도 비용이 들지 않는다.
6. **전한다.** 몇 행이 기준 이상이고 몇 행을 사람이 봐야 하는지, 비용, 확인한 정확도를 말한다. ‘사람이 볼 것’의 노란 칸에서 답을 고르면 ‘결과’와 ‘요약’의 숫자와 차트가 따라 바뀐다. 행을 끼워 넣거나 정렬한 자료로 같은 이름의 파일을 다시 만들어도 적은 답은 따라간다. 행이나 질문이 없어져 옮길 수 없으면 앞 파일이 `결과_이전.xlsx`로 남는다. 전하기 전에 눈으로 볼 때는 `references/guide.md`의 ‘엑셀을 그림으로 보기’대로 한다.

결과 엑셀의 시트: 요약(건수, 차트, 비용) · 결과(원본 열 + 답, 확률, 2순위) · 사람이 볼 것(이유와 확정 칸) · 기준(질문, 선택지 설명, 기준값) · 실패(있을 때, 이유와 함께).

**“하나도 놓치면 안 돼요”**라고 하면 `references/guide.md`의 ‘놓치면 안 될 때’를 따른다.

**키가 없을 때** 사용자에게 줄 것: 완성한 정의 파일, 정답표(`label`), 비용 어림(`estimate`), 그리고 TypeSafe API 키를 연결해야 돌릴 수 있다는 말. 낱말 목록에 걸리는 급한 행이나 앞쪽 행은 에이전트가 직접 읽고 답할 수 있다(직접 읽은 답이라고 밝히고 확률은 붙이지 않는다). `--standin`은 표 모양을 스스로 확인할 때만 쓴다. 지어낸 답이라 파일도 숫자도 사용자에게 결과로 주지 않는다.

공식 규격: https://docs.typesafe.ai/llms.txt · https://docs.typesafe.ai/confidence.md · https://api.typesafe.ai/openapi.json
