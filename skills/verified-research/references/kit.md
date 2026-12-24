# 보고서 kit

`const r = require('…/kit/report.js')({ notes, theme, title, org, brief, numbered })`, 그리고 `r.save('out/이름', [ … ], { xlsx, footer, footnotes, pdf: false })`.

- `notes`: 노트 파일, 폴더, 또는 그 배열. 출처 번호는 본문에 처음 나온 순서로 매겨진다.
- `title`, `org`: 머리글과 표지에 들어간다. `brief: true`는 첫 쪽 머리글을 없앤다. `numbered: false`는 제목 번호를 없앤다.
- 글에는 `**굵게**`, `[@id]`(출처 번호, 누르면 목록으로 간다), `[^1]`(각주, `footnotes: { 1: '…' }`), `\n`을 쓴다. 표 칸과 차트 출처에도 된다.
- `theme`: `pine` 짙은 녹색 · `ember` 주홍 · `wine` 자주 · `ochre` 황토 · `navy` 남색(공공·법령) · `cobalt` 파랑, 촘촘함(짧은 브리프). 회사 색이 있으면 `theme: { ...require('…/kit/report.js').themes.pine, accent: 'C8102E', mid: 'E08A98', pale: 'FBF0F2' }`. 흰 글자가 읽힐 만큼 짙은 색으로.

## 숫자

원자료는 스크립트 위쪽에 한 번 적고, 본문·표·차트는 그 변수를 쓴다.
`r.num(v, 1)` 1,234.5 · `r.growth(지금, 전)` "+10.2%" · `r.rate(지금, 전)` 10.2 · `r.share(부분, 전체)` "28.5%" · `r.cagr(끝, 처음, 해)` 연평균 · `r.won(27780000)` "2,778만 원"(원 단위 값을 받아 만·억·조로 쓴다. `r.won(v, '억', 1)`처럼 고정할 수도 있다) · `r.km(a, b)` 두 좌표 `{ lat, lon }`의 직선거리.

## 첫 쪽

| 호출 | 쓰임 |
|---|---|
| `brief({ kind, question, answer, lead, date, band: true })` | 한두 장짜리 문서의 머리. `answer`가 가장 크게 나온다. 두 줄이면 `\n`으로 끊는다. `band`는 어두운 띠 |
| `cover.answer({ kind, question, answer, caption, figure: () => 차트, meta })` | 질문, 답, 답을 보여 주는 차트 하나. `figure` 대신 `numbers: [{ label, value, unit, note }]` |
| `cover.number({ kind, question, value, unit, answer, meta })` | 결정을 가르는 숫자 하나를 온 쪽에 |
| `cover.editorial` `cover.block` `cover.side` `cover.official` | `{ kind, title, message 또는 subtitle, meta }`. 제목형 표지 |

주제에서 나온 그림이나 숫자로 표지를 만들면 문서마다 얼굴이 달라진다. `toc({ levels: '1-1' })`은 다섯 쪽이 넘을 때, `summary`와 한 쪽에 둔다.

## 조사 보고서 블록

- `summary({ message, points: [[이름, 글]…], ask })`: 결론, 근거, 결정 요청.
- `verdict({ claim, by, at: '사실 아님' })`: 척도는 사실 / 대체로 사실 / 절반만 사실 / 대체로 사실 아님 / 사실 아님. 다른 척도는 `scale: [...]`.
- `answers([{ q, a, sure: '높음' | '중간' | '낮음' }])`: 하위 질문별 답.
- `certainty({ sure, split, unknown })`: 확실한 것 / 엇갈리는 것 / 모르는 것. 항목은 글 또는 `[소제목, 글]`.
- `timeline([{ date, text, on }], { title, source })`: 세 개에서 여섯 개. `on`은 독자가 챙길 때.
- `steps([{ what, who, when }], { title })`: 다음 할 일. `who`나 `when`이 없으면 열이 빠진다.
- `sources({ note, columns })`: 본문에 쓴 출처만 번호 순서로. 여덟 건부터 한 단이 다음 쪽으로 넘치면 두 단, 13건부터는 늘 두 단. 맨 끝에 한 번.
- `from('id', 'id2', '덧붙일 말')`: 표와 차트 아래 "자료: 기관[번호]. 덧붙일 말".

## 지도

- 위치: `map({ points: [{ name, lat, lon, pick, ref, side }], links: [[이름, 이름]], title, source, height })`. 실제 좌표 위에 축척과 함께 그리고, `links`는 직선거리를 적는다. `pick`은 권하는 곳, `ref`는 공항·역 같은 기준점, `side`는 이름을 둘 쪽(`right` `left` `up` `down`). 좌표는 Wikidata나 OpenStreetMap에서 확인해 출처로 남긴다. 해안선이 거칠어 동네 안의 길 안내에는 맞지 않는다.
- 시·도별 값: `map({ values: { 서울: 9.3, 경기: 13.7, 전남광주: 3.2, … }, digits: 1, unit, title, source, aside: { big, text } })`. 이름은 서울, 충남이나 서울특별시, 충청남도 모두 된다. 통합된 값은 `전남광주` 하나로 준다. 값이 없는 곳은 `null`이나 빼 두면 회색. 색이 짙을수록 크다. 절대 수보다 비율이 지도에 맞는다.

## 차트와 표 (Word에서 고칠 수 있는 진짜 차트)

`figure({ title, unit, chart: () => r.bar({…}), source, aside: { big, text } })`. 제목은 차트가 말하는 결론. `image: { file, width, alt }`로 사진도 된다.

| 차트 | 주는 것 (모두 `fmt` 예: `'0.0'`, `height` mm, `alt`) |
|---|---|
| `column` | `cats`, `values`, `highlight: 번호나 [번호…]` 또는 `series: [{ name, values }]` |
| `bar` | 큰 것부터 적은 `cats`, `values`, `highlight` |
| `line` | `series: [{ name, values, strong }]`, `target: { name, value }`(목표선), `min`, `max`, `interval`. 끝점이 서로 가까우면 `column`이 낫다 |
| `stack` | `series` 둘이나 셋, `percent`, `horizontal`. 계열 이름은 짧게 |
| `scatter` | `points: [{ name, x, y, pick, side: 'left' }]`, `x: { title, min, max, interval }`, `y`. 후보를 두 기준 위에 놓을 때. 점마다 이름과 y값이 붙고, 겹치면 이름을 다른 쪽에 둔다 |
| `waterfall` | `cats`, `values`: 처음 값, 늘고 준 값, 합계 자리는 `null` |

- `table({ title, unit, head, rows, source, widths, align: 'lrrc', emphasis: 행, pick: 열, total, valign: 'top' })`. 번호는 0부터. 숫자는 자동으로 오른쪽. 칸은 글, 숫자, `{ text, bold, color, fill, align }`. `compare`는 권하는 열을 `pick`으로 준 표.
- `change({ title, labels, items: [{ label, note, before, after, unit, delta, tone: 'bad' }], source })`: 전과 후. `kpis([{ label, value, unit, note }])`: 숫자 서넛. `schedule({ title, periods, tasks: [{ name, bars: [[시작 칸, 끝 칸, 글, 강조]] }], source })`: 달력·일정 막대. `risks`, `callout(이름, 글)`, `note(글)`, `list(항목, 'number')`, `split([2, 1], () => …, () => …)`, `landscape(() => [...])`.
- `h1`은 앞 장에 이어서 시작한다. `{ newPage: true }`는 그 장이 한 쪽을 채울 때만. `lead`는 제목 아래 요지 한두 문장, `p`는 본문.

**쪽이 빈다고 나오면**(`참고: 3쪽 아래 35%가 비어 있음`) 그 쪽 차트의 `height`를 60~100 사이에서 키우거나, 다음 쪽의 짧은 문단을 앞으로 옮긴다. 마지막 쪽은 비어도 된다.

## 엑셀

`save(…, { xlsx: [{ name, title, note, inputs, head, rows, formats, widths, pick, total, source }] })`

- `inputs: [[이름, 값, '변수', 설명, 서식]]`: 사용자가 바꾸는 파란 칸. 변수 이름은 영문 낱말(`won_kwh`). `fx26`, `q1`, `R`, `C`는 엑셀이 칸 주소로 읽으므로 kit가 앞에 `in_`을 붙이고 알려 준다.
- `rows`의 `'=…'`는 수식이다. `{r}` 자기 행, `{first}` `{last}` 표의 첫 행과 끝 행(`total: true`인 합계 행에서 `{last}`는 바로 윗줄). 표는 B열에서 시작한다: 첫 열은 `B{r}`, 둘째 열은 `C{r}`. 예: `'=km_day*days/F{r}*won_kwh/10000'`.
- `출처` 시트는 저절로 붙는다. 문서의 계산과 엑셀의 수식이 같은 값인지 한 칸은 견줘 본다.

## 다른 도구

- `python3 kit/check.py notes.md 보고서.docx report.js`: 링크를 다시 열어 인용문을 찾고, 스크립트에 직접 적은 숫자 중 노트에 없는 것을 보인다. 숫자만 보는 확인은 저장할 때마다 저절로 돈다. 노트에 `- 확인: …`을 적어 두면 못 연 링크 옆에 함께 나온다.
- `python3 kit/pdf.py 보고서.docx`: Word에서 고친 문서로 PDF를 다시 만든다. `wordcraft-cli convert`를 바로 쓰면 한글 굵은 글씨가 빠지고 낱말 가운데서 줄이 바뀐다.
- `python3 kit/kosis.py 낱말` / `기관 표번호 시점`: KOSIS 값.
