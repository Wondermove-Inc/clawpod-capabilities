# xlkit 부품

`scripts/xlkit.py` 하나다. openpyxl 위의 얇은 층이라 `s.ws`(시트), `bk.wb`(통합 문서)로 언제든 openpyxl을 직접 쓴다.

```python
import sys; sys.path.insert(0, "<이 스킬>/scripts")
from xlkit import *

bk = Book("board", "10월 문의 처리 보고", org="고객지원팀")          # 테마는 여기 한 곳
s = bk.sheet("요약", one_page=True, colw=14)                        # 보고서: 12열 격자, 눈금선 끔, A4 가로 한 장
bk.data("데이터", "문의", ["접수일", "유형", Col("처리시간", fmt=NUM1)], rows, note="상담 시스템 내보내기, 2026-11-02")
c = bk.calc()                                                       # 차트용 중간 계산, 맨 뒤 회색 탭
t = c.table(["유형", Col("건수", fmt="#,##0")], [[k, f'=COUNTIF(문의_유형,B{{r}})'] for k in kinds])
s.title("10월 문의 처리 보고", sub="…", meta="기준일 2026-10-31")
s.message([f'="문의 "&TEXT(COUNTA(문의_유형),"#,##0")&"건, …"', "근거 한 줄"])
s.kpis([dict(label="문의", value="=COUNTA(문의_유형)", fmt='#,##0"건"', deltas=[("지난달 대비", "=…", UP_PCT)])])   # 3~6개
s.chart(t.col(0), [dict(name="건수", ref=t.col(1))], kind="bar", focus="max", title="배송 문의가 절반", note="건")
s.notes(["…"])
bk.save("out.xlsx")                                                 # 저장 + 재계산 + 오류 셀 알림
```

## 테마
| 이름 | 느낌 | 어울리는 문서 |
|---|---|---|
| `board` | 흰 바탕, 먹색 제목과 굵은 선, 코발트 한 색 | 임원·이사회 보고, 대시보드 |
| `ledger` | 짙은 초록 띠 제목 | 예산·손익·재무 모델 |
| `civic` | 가운데 제목과 위아래 선, 남색 | 공공기관 문서, 견적서 같은 서식 |
| `works` | 먹갈색 머리글, 적갈색 강조 | 프로젝트·생산·현장 |
| `plum` | 자주색 띠 제목 | 인사·고객·마케팅 |

회사 색이 있으면 `THEMES["ours"] = {**THEMES["board"], "accent": "0A5C8A", "dark": "0A3A57"}`처럼 바꾼다(흰 바탕에서 대비 4.5:1 이상).

## Sheet
격자 좌표 `at`(1부터)과 `span`을 쓴다. 모든 메서드는 커서 `s.r`에 쓰고 커서를 내린다.

| 메서드 | 쓰임 |
|---|---|
| `title(text, sub, meta)` | 테마 모양의 제목. 수식 가능 |
| `message([첫 줄, 근거…])` | 결론 상자 |
| `kpis([dict(label, value, fmt, deltas, good, spark)])` | 지표 띠. `good="down"`이면 줄어드는 쪽이 초록. 비교 기준이 없으면 "자료 없음" |
| `section(text, note)` | 표·차트 위 소제목. `note`는 오른쪽 단위 |
| `table(cols, rows, total=, groups=, highlight=, sub_rows=, indent_rows=)` | 표. 수식의 `{r}`은 그 행, `{f}`·`{l}`은 첫·끝 행. `highlight="$B{r}=선택"`은 살아 있는 강조. 돌려받은 `Ref`의 `.col(i)`, `.cell(행, i)`, `.cell("total", i)`로 참조 |
| `Col(head, span, fmt, align, kind, bar, strong, wrap, style)` | `kind="status"` 신호등, `kind="delta"` 증감 색, `bar=True` 셀 막대, `bar="only"` 막대만, `style="K 입력"` 입력 열 |
| `chart(cats, series, kind, focus, title, note, at, span, rows, …)` | 아래 |
| `spark(r, at, "'계산'!B5:M5", "line"｜"column")` · `heat("D5:I11")` | 스파크라인, 색 농도 |
| `select(label, options, value, name, at, span)` | 목록 선택 칸. `name`을 주면 수식에서 그 이름을 쓴다. "전체"는 `=IF(상권="전체","*",상권)` 칸을 만들어 SUMIFS 조건으로 |
| `legend(model=True)` | 입력 칸 안내(모델이면 글자색 규칙까지) |
| `notes([…])`, `text(…)`, `space()`, `page_break()` | |
| `with s.beside():` … `s.top()` | 나란히 놓기. `top()`이 시작 행으로 돌아간다 |
| `put(r, at, value, style, span, rows, fmt, bold=…)`, `border(r, at, span, bottom=("thin","색"))` | 직접 배치(서식 문서) |

셀 스타일은 `K 제목 · K 표머리 · K 본문 · K 숫자 · K 합계 · K 입력 · K 주석 …`으로 등록되어 엑셀의 [셀 스타일]에서도 고칠 수 있다.

## 차트
- `kind`: `column` `bar` `stacked` `stacked100` `barstacked` `line` `area`. 막대에 선을 얹으려면 계열에 `type="line"`, 오른쪽 축은 `axis=2`.
- 계열: `dict(name, ref, role, fmt, labels, color)`. `role`은 `focus`·`mute`·`second`·`target`.
- `focus`: 강조색이 갈 곳. 손봐야 할 항목을 가리키게 한다. 값이 바뀌면 강조도 옮겨간다.
  - 막대(계열 하나): `-1`(값이 있는 마지막), `"max"`, `"min"`, 또는 `"{v}<0"`·`"{cat}='계산'!$C$9"` 같은 수식.
  - 선 여러 개: 계열 이름이나 그 이름이 든 셀 주소. 그 선만 강조색과 끝값 라벨을 받고 나머지는 회색이 된다.
- 아직 오지 않은 달은 0이 아니라 `""`로 둔다. 빈칸은 선이 끊기고 막대가 없으며, 진짜 0은 "0"으로 찍힌다. `labels="last"`는 값이 있는 마지막 점에 붙는다.
- `bar`는 큰 것부터 넘기면 큰 것이 위에 온다. `ranking()`의 `.names`, `.values`를 그대로 넘긴다.
- 차트가 읽는 값은 `차트 데이터` 시트에 링크로 놓인다.
- GridCraft로 본 그림과 엑셀의 차이: GridCraft는 점선을 실선으로, 막대 굵기·축 최댓값·글자 크기·라벨 위치를 자기 기본값으로 그리고, 끝값 라벨용 계열 '최근 값'을 범례에 남긴다. 막대와 라벨 붙은 선을 함께 쓰면 왼쪽 축 숫자가 비어 보인다. 엑셀에는 지정한 대로 저장되어 있다.

## 그 밖
- `bk.ranking(이름열, "SUMIFS(실적_매출,실적_매장,{k})", top=10)` → 살아 있는 순위.
- `d = bk.data(…)`의 `d["매출"]`은 그 열의 이름(`실적_매출`). 표 이름이 엑셀 규칙에 어긋나면(`Q1`, `2026실적`) `표_Q1`처럼 바뀌고 화면에 알려 주므로, 수식에는 `d["매출"]`을 쓰는 편이 안전하다.
- `bk.monthly("입력", "장부", 지점들, 항목들, 시작월, 값, months=36, carry=["임차료"])` → 달마다 한 줄 채우는 입력 시트. `m.now(지점, "매출")`, `m.now(지점, "{매출}-{인건비}", 3)`(석 달 전)은 수식 조각, `m.cats()`·`m.window(지점, 항목)`은 차트용 최근 12개월, `m.label()`은 "2026년 8월". 모든 칸을 채운 마지막 달을 스스로 찾고, 비었거나 글자가 든 칸 때문에 멈추면 `m.notice` 문장이 그 칸을 말해 준다(입력 시트 위에는 자동, 요약에도 한 줄 놓는다). 석 달 전처럼 없는 달은 오류 값이므로 `IFERROR`로 감싼다(지표와 증감 열은 알아서 "자료 없음").
- `bk.derive("정리", "정리", raw, [(열, 수식), …], key="주문번호", skip=…)` → 원본 한 행마다 수식 한 행. `{주문일}`은 원본의 그 칸, `{주문번호:all}`은 열 전체, `{n}`은 행 번호. 기본 5,000행. 넘은 행 수는 `v.overflow`, 안내 문장은 `v.warning`(`bk.data()`의 결과에도 있다)을 요약에 놓는다. 수식 조각: `clean_date` `clean_num` `clean_text` `clean_map(x, 정리표.block())`.
- `status("H{r}", good=1, warn=.95)` → "● 달성/주의/미달" 수식. `hangul_amount("B5")` → "일백이십만" 수식 문자열(0은 "영", 999조까지).
- `recalc(path)`, `edit(src, dst, {"시트!B3": 값})` → [editing.md](editing.md).
- 시트 이동 링크(1행), 틀 고정, A4 인쇄, 바닥글 쪽 번호는 저장할 때 붙는다. 링크 줄이 필요 없으면 `bk.sheet(…, nav=False)`.
