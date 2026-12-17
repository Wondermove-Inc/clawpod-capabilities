# 제안 작성 가이드 (한국어 예시)

에이전트가 주장 문장을 읽고 "문장이 직접 말하는 관계"만 spec JSON으로 적는다. 오프셋·ID·해시는 `scripts/build_proposals.py`가 채우고, 최종 판단은 `semantic-validate-proposals`가 한다.

## 원칙

- 모든 텍스트는 주장 문장의 정확한 부분 문자열이다. 조사(은/는/을/를)는 빼고 이름·구만 쓴다: `김민수`, `3.2 릴리스 배포`.
- `cue`는 관계를 말하는 낱말이다. 한국어는 동사가 끝에 오므로 `김민수는 [결정]을 선택했다`처럼 주어→목적어→서술어 순서도 받는다.
- `decided`의 cue로 받는 한국어 낱말: 결정, 선택, 중단, 취소, 포기, 승인, 금지, 요구한다, 채택, 수정, 업데이트, 연기, 보류, 도입, 변경, 확정(활용형 포함: `연기했다`, `확정했다`). 영어는 decided, chose, stopped, cancelled, abandoned, approved, prohibited, required, adopted, updated, requires, must, should. 이 목록에 없는 낱말은 `unsupported_decision`으로 격리된다.
- 같은 대상은 주장마다 같은 텍스트로 적어야 한 노드로 합쳐진다. `결정`을 `decided`의 목적어와 `motivated_by`의 주어로 같이 쓴다.
- "왜냐하면 …때문이다"는 결정(Decision)과 원인(Cause)을 나눈다. 결정은 `decided`로 사람과, 원인은 `motivated_by`로 결정과 잇는다.
- "X 때문에 Y가 발생했다"는 `caused` Cause→Effect다. 시간 순서, 같은 문서에 나옴, 그럴듯한 설명은 인과가 아니다.
- 팀·부서는 Person이 아니다. 맞는 술어가 없으면 엔티티만 제안하고 관계를 지어내지 않는다.

## 예시 코퍼스 (`examples/memory/topic-decisions.md`, 8문장)

| claim_id | 문장 | 제안 |
|---|---|---|
| cl_db_choice | 김민수는 결제 서비스 DB로 PostgreSQL을 선택했다 왜냐하면 트랜잭션 격리 수준과 JSONB 인덱스가 필요했기 때문이다. | 김민수 `decided`(선택했다) 결제 서비스 DB로 PostgreSQL; 그 결정 `motivated_by`(왜냐하면) 트랜잭션 격리 수준과 JSONB 인덱스가 필요했기 |
| cl_release_stop | 박지영은 3.2 릴리스 배포를 중단했다 왜냐하면 결제 API 응답 지연이 2초를 넘었기 때문이다. | 박지영 `decided`(중단했다) 3.2 릴리스 배포; `motivated_by`(왜냐하면) 결제 API 응답 지연이 2초를 넘었기 |
| cl_latency_cause | 커넥션 풀 크기를 10으로 줄인 설정 변경 때문에 결제 API 응답 지연이 발생했다. | 설정 변경(Cause) `caused`(때문에) 결제 API 응답 지연이 발생했다(Effect) |
| cl_policy | 이서연은 모든 DB 마이그레이션에 2인 리뷰를 요구한다. | 이서연 `decided`(요구한다) 모든 DB 마이그레이션에 2인 리뷰 |
| cl_en_decision | Alex decided to adopt Redis for session caching because login latency was above 800 ms. | Alex `decided` adopt Redis…; `motivated_by`(because) login latency was above 800 ms |
| cl_project | Mina leads the Payments Revamp project. | Mina `participates_in`(leads) Payments Revamp |
| cl_join | 김민수는 Payments Revamp 프로젝트에 참여한다. | 김민수 `participates_in`(참여한다) Payments Revamp — 김민수와 Payments Revamp는 다른 주장과 같은 텍스트라 한 노드로 합쳐진다 |
| cl_meeting | 2025-10-02 회고에서 팀은 배포 전 부하 테스트를 필수로 하기로 합의했다. | Event 2025-10-02 회고, Decision 배포 전 부하 테스트를 필수로 하기로 합의했다 (관계 없음: 주체가 팀) |

spec 전체는 `examples/spec-ko.json`에 있다.

## 실행 순서 (Gateway prepare→run, 아래는 같은 인자)

```bash
semantic-extractor-input  --root W --agent-id A --workspace-id WS --limit 20   # next_cursor가 null일 때까지
semantic-seal-extraction  --root W --agent-id A --workspace-id WS --input pages.json
python3 scripts/build_proposals.py pages.json seal.json spec.json > proposals.json
semantic-validate-proposals --root W --agent-id A --workspace-id WS --input proposals.json
```

검증된 결과(에이전트 이미지에서 실행): 엔티티 17, 관계 9, quarantine 0. 이어서 검토 매니페스트(`agent:A`, `caused`는 `causal-evidence:<claim_content_hash>`) → `semantic-approve` → `semantic-build` → `semantic-export-html --root W`로 그래프를 렌더해 노드 이름이 한글로 보이고, 노드를 누르면 주장 문장과 날짜가 나오는지 본다.

## quarantine 읽는 법

| 코드 | 뜻 | 고치는 법 |
|---|---|---|
| invalid_grounding_evidence | 텍스트가 문장에 없거나 순서가 어긋남 | 부분 문자열을 정확히, 주어→서술어→목적어 또는 주어→목적어→한국어 서술어 |
| invalid_endpoints | 술어에 맞지 않는 타입 | SKILL.md의 술어·타입 표를 따른다 |
| unsupported_decision, chronology_only_cause | cue가 관계를 말하지 않음 | 결정·인과를 직접 말하는 낱말을 cue로 |
| dangling_endpoints | 관계의 끝점 엔티티가 없음 | build_proposals.py를 쓰면 자동으로 생긴다 |
