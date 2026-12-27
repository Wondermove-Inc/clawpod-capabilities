---
name: diagram
description: "Use when the user wants a diagram: org chart, process or swimlane, architecture, network, ERD, sequence, gantt, roadmap, timeline, SWOT, mind map, journey, sankey, relationship map or infographic, editable in PowerPoint or draw.io."
---

# Diagram

You think the subject through and write a short source; the kit in this folder arranges it, lays the lines and writes an editable PowerPoint, draw.io, SVG, PDF, PNG or HTML file. Nothing to install.

The first picture always looks finished. It is finished when it says everything on your list.

## 1. Write down what the picture has to say

Before choosing a kind, as a comment at the top of the script:

1. **Named**: every thing, person, step, number and condition in the request, in the user's words. Two things stay two ("웹과 앱" is two boxes).
2. **Expected**: what an expert of the field looks for besides: the answer to every request, the way back, who is told, what is recorded, the standby of every main part ([by subject](references/guide.md)).
3. **Goes wrong**: refused, expired, failed, late: who acts, where the way comes back. Draw it as a branch or a closed loop, not as a note.
4. **Figures**: amounts, deadlines, limits, totals and shares from the data; which one decides.
5. **Conclusion**: the one sentence to take away: title or subtitle.

From 2 and 3 add what is ordinary in the field; never invent names, figures, dates or products. Don't ask the user: name in the answer what you added.

## 2. Pick the kind

The one that carries the whole list. Open its page, the preview of the nearest sample (`references/previews/<sample>.jpg`) and its script in `samples/`.

| 사용자의 말 | Page | Kinds | Samples |
|---|---|---|---|
| 조직도, 본부·팀·인원, 매트릭스 조직, 비상연락망, 업무 분장, 이해관계자 | [organisation.md](references/organisation.md) | `org` `matrixorg` `contacts` `raci` `stakeholders` | `org_chart` `org_group` `alumni_org` `matrix_org` `contact_tree` `raci` `stakeholders` |
| 업무 절차, 부서별 흐름, 순서도, 결재선, 서비스 블루프린트, 고객 여정, 가치사슬, SIPOC | [work.md](references/work.md) | `process` `approval` `journey` `valuechain` `sipoc` | `complaint_process` `product_development` `hiring_steps` `service_blueprint` `approval_line` `customer_journey` `value_chain` `sipoc` |
| 인물 관계도, 관계망, 인맥, 가계도, 생태계, 공급망 | [relations.md](references/relations.md) | `people` `network` `family` `ecosystem` `supply` | `drama_people` `network` `family_tree` `ecosystem` `supply_chain` |
| 일정표, 간트, 로드맵, 교육·육성 과정(1개월차…), 연혁·연표, 마일스톤, WBS, 공정표, 칸반 | [plans.md](references/plans.md) | `gantt` `roadmap` `stages` `timeline` `milestones` `wbs` `pert` `kanban` | `gantt` `gantt_delay` `roadmap` `stages_training` `history` `eras` `milestones` `wbs` `pert` `kanban` |
| SWOT, 우선순위, 위험, 비교, 전후, 사업 모델, 이슈 트리, 의사결정, 목표·OKR, 원인 분석, 마인드맵, 깔때기, 순환, 벤 | [strategy.md](references/strategy.md) | `swot` `matrix` `risk` `compare` `before` `canvas` `issue` `decision` `goals` `fishbone` `mindmap` `forces` `funnel` `pyramid` `cycle` `flywheel` `venn` | `swot` `tows` `priority_matrix` `risk_map` `compare` `before_after` `canvas` `canvas_cafe` `issue_tree` `decision_tree` `goals` `fishbone` `mindmap` `five_forces` `funnel` `pyramid` `cycle` `flywheel` `venn` |
| 매출·비용이 왜 늘고 줄었나, 예산·돈·에너지의 흐름, 손익 흐름, 산키, 비중(트리맵) | [amounts.md](references/amounts.md) | `sankey` `treemap` `drivers` | `budget_flow` `income_flow` `treemap` `sales_drop` `cost_rise` |
| 물의 순환 같은 풍경 그림, 화산 단면, 개념도, 단면·층, 분류, 실험 장치, 수업 자료 | [teaching.md](references/teaching.md) | `scenery` `volcano` `concept` `strata` `classify` `setup` | `water_cycle` `carbon_flow` `power_sources` `water_supply` `volcano` `concept_map` `earth_layers` `soil_layers` `classification` `distillation` `gas_collection` |
| 안내문, 가정통신문, 공고, 이용 안내, 신청 절차, 안전 수칙, 층별 안내, 조리법, 행사 진행표, 자리 배치, 여행 일정 | [public.md](references/public.md) | `notice` `guide` `safety` `floors` `recipe` `runofshow` `seating` `trip` | `parent_notice` `clinic_notice` `support_guide` `application_guide` `fire_safety` `floor_guide` `recipe` `run_of_show` `seating` `trip` |
| 인포그래픽, 한 장 포스터, 숫자 요약 | [infographic.md](references/infographic.md) | `poster` | `poster_water` `poster_report` |
| 인프라 구성도, 클라우드(AWS·Azure·GCP·네이버), 쿠버네티스, 네트워크, 망분리, 재해 복구, 보안 구역, 랙 실장 | [infra.md](references/infra.md) | `infra` `topology` `rack` | `internet_banking` `hospital_infra` `factory_network` `aws_groupware` `aws_shop` `company_network` `k8s_cluster` `hybrid_azure` `dr_site` `ncloud_public` `zero_trust` `cloud_migration` `server_rack` |
| 소프트웨어 구성도, C4, 마이크로서비스, 이벤트, 데이터 플랫폼, RAG·에이전트, CI/CD, 연계, 계층, 의존 관계, 유스케이스, 브랜치 | [software.md](references/software.md) | `arch` `tiers` `depend` `usecase` `git` | `ai_chatbot` `microservices` `data_flow` `rag_agent` `event_driven` `data_platform` `cicd_pipeline` `container_view` `integration_hub` `software_tiers` `dependency_loop` `use_cases` `git_branches` |
| ERD, 테이블 정의서, 시퀀스, 상태, 클래스, 자료 흐름도(DFD), 타이밍 | [data.md](references/data.md) | `erd` `tabledef` `sequence` `state` `classes` `dfd` `timing` | `erd_clinic` `erd_shop` `table_definition` `sequence_signup` `sequence_delivery` `sequence_login` `sequence_payment` `order_states` `payment_classes` `order_dfd` `signal_timing` |

Plans to scale: `cad-2d`. Ordinary charts, whole decks: `powerpoint`, `excel`. App screens: `figma-design`. 3D: `3d-render`. Not in the table, or something to add to a finished kind: [draw.md](references/draw.md).

## 3. Draw

```js
/* 이름: 요청 부서, 팀장, 구매팀, 재무팀 / 요청, 승인, 견적 3곳, 500만 원, 예산 확인, 발주, 검수, 지급
   기대: 돌아온 이유를 안다 / 어긋나면: 반려 → 다시 요청, 예산 부족 → 다시 견적, 검수 불합격 → 반품
   숫자: 500만 원, 3곳 / 결론: 500만 원이 갈림길 */
const { draw } = require('/abs/path/to/diagram/kit');
draw('out/구매절차', {
  kind: 'process', title: '구매 절차', subtitle: '500만 원이 갈림길입니다',
  steps: `
요청 부서
  요청 = (구매 요청)
  검수 = <검수 합격?>
팀장
  승인 = <승인?>
구매팀
  견적 = 견적 비교 | 3곳 이상
  금액 = <500만 원 이상?>
  발주 = *발주
재무팀
  예산 = <예산 있음?>
  지급 = 대금 지급`,
  links: `
요청 => 승인
승인 ..> 요청: 반려
승인 => 견적: 승인
견적 => 금액
금액 > 예산: 예
예산 > 발주: 예
예산 ..> 견적: 부족
금액 => 발주: 아니오
발주 => 검수
검수 ..> 발주: 반품
검수 => 지급: 합격`,
});
```

For all kinds: indented lines are the structure, `이름 | 둘째 | 셋째` its details, `아이디 = 보이는 이름` a short name for links, `*` the one emphasis, `{icon:truck, photo:kim.jpg, focus}` extras. Links: `=>` main way, `>` side way, `..>` return or exception, `--` without a head, `a > b: 글` words on the line. Icons: `node -e "console.log(require('<skill>/kit').iconNames('병원').join(' '))"`.

- **Page** `page`: `'slide'` (default) `'a4'` `'a3-wide'` `'poster'` `'fit'` (Word) …; **look** `theme`: `clean` `editorial` `night` `warm` `public` `blueprint` `print`; **company** `brand: '#E4002B'` or the logo file, `logo: 'logo.png'`.
- **Several in one file** `draw('out/세장', [first, second])`; **formats** `{ formats: ['pptx', 'drawio', 'svg', 'pdf', 'png', 'html'] }`, default pptx, svg, pdf, png.
- **From data** `people('명단.xlsx')`, `table('파일.csv')`; `from('schema.sql')` (also Terraform, Kubernetes, compose, OpenAPI, Mermaid, PlantUML, draw.io, Excalidraw) gives a first source to tidy. A photo: read it yourself.

## 4. Hold the picture against the list

1. Open the PNG at full size. Go through the list and the request **line by line** and point at the place in it. Missing or only hinted at: add it, draw again. The first run almost always lacks something.
2. Follow every line: does each request get its answer, does every branch end somewhere? `참고: 생각할 점` (IT kinds) names what the source leaves open: answer it in the source and draw again, or say in the reply why it stays open.
3. Then the looks: smallest words, crowding, what is seen first. `참고:` lines are advice. Too full: shorter names, a larger page, several pages; never fewer things.

**Deliver** the `.pptx` (or what was asked for) and the PNG; answer with the conclusion, what you added or assumed, what to check. Keep the script: a change is a changed line and a new run, the rest stays in place.

In PowerPoint boxes move with their icon and words, and the lines follow; lanes and zones are locked (잠금 해제). After a large move a line with several bends may bulge or cross a box: change the source, or use `connectors: 'native'`. Tried in DeckCraft, not in Microsoft PowerPoint. A file the user edited is never overwritten; the new one is `이름-2`.

_Made by Wondermove. Icons: Tabler Icons (MIT), see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)._
