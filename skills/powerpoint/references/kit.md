# Deck kit reference

`createDeck({ theme, title, org, date, colors?, font?, lang?, footer? })` → deck `d`. Sizes are inches. In the examples `cats`, `[]` and '…' stand for your data.

Text that is too long for its place shrinks; when that is not enough the script prints which slide to split.

## Slides
| Call | Notes |
|---|---|
| `d.cover({ tag, title, subtitle, notes, style?, art?, image?, figures?, seed? })` | `style`: `type` (white, art strip), `plain` (white, type only), `band` (colour block above, `figures` below), `split` (dark, art right), `figures` (dark, key numbers), `poster` (full colour). `art`: `tiles`, `arcs`, `steps`; `image: 'photo.jpg'` replaces it in `type`, `split` and `poster`. `figures`: up to 4 `{ label, value, note? }`. Themes: `board`, `mono`, `wine`, `public`, `report`, `proposal`, `campus`; each has a default cover. `\n` in the title sets the line break. `seed` changes the tiles. |
| `d.section({ title, desc, items, current, notes })` | Divider that lists all sections; `current` is an index. |
| `d.slide({ title, lead?, section?, source?, notes, dark?, picture? })` | Returns page `p`. `dark: true` for a focus slide. `picture: { file, alt, side, w }` is a half-bleed photo; `picture: { value: '80%', label }` a number panel. |
| `d.save('out.pptx', { preview: 'preview.pptx' })` | Writes the deck, and a copy for looking and PDF. |

## Areas
Components take an area first. `p.body` is the free area under the title.
```js
const [left, right] = p.body.cols([8, 4]);        // widths by weight; second argument = gap
const [upper, lower] = p.body.rows([5, 4], 0.4);  // heights by weight
const [strip, rest] = p.body.top(1.2);            // first area 1.2 high
const [main, foot] = p.body.bottom(0.9);          // last area 0.9 high; always listed from top to bottom. Also .inset(dx, dy)
```

## Pick a component by message
| Message | Component |
|---|---|
| The whole deck in one slide | `summary` |
| A few results at a glance | `kpis` (+ `columns` or `table` below) |
| One number matters | `stat` |
| Two or three values, before and after, A against B | `change` |
| Trend, ranking, change, mix | `chart` + `insight` |
| Choose between options | `options` |
| Priorities | `matrix` + `insight` |
| How it works, step by step | `process` |
| Dates | `timeline` (few milestones), `gantt` (parallel work) |
| What changes | `beforeAfter` |
| Who, system structure | `org`, `layers` |
| Exact figures, budget, appendix | `table` |
| Risk | `risks` |
| A person's words | `quote` |
| Ask | `decision` on a `dark` slide |

## Text
```js
p.summary(p.body, [{ k: '배경', t: '주장', d: '근거', n: '94%', nl: '숫자의 뜻' }, { k: '제안', t: '…', d: '…', n: '48억 원', nl: '총투자', focus: true }]);  // 3-5 rows
p.insight(right, { head: '의미', points: [{ t: '굵은 한 줄', d: '설명' }], fill: true });   // fill: tint panel. 2-3 points
p.columns(p.body, [{ t: '소제목', d: '설명' }, { t: '소제목', d: '설명' }], { number: true });
p.takeaway(strip, { t: '한 줄 결론', d: '근거' });   // about 0.9 in high, under a chart or table
p.quote(left, { text: '…', who: '구매팀 책임', role: '협력사 180곳 담당' });
p.text(area, 'plain text', { size: 16, bold: true, color: 'sub', align: 'right', valign: 'middle' });
p.text(area, [{ t: '굵게', bold: true, size: 18, br: true }, { t: '설명', color: 'sub' }]);   // br ends the paragraph
```

## Numbers
```js
p.kpis(upper, [{ label: '매출', value: '1,284', unit: '억 원', delta: '▲ 8.2%', good: true, note: '전년 동기 대비', focus: true },
  { label: '재고일수', value: '47', unit: '일', delta: '▲ 3일', good: false, spark: { cats: ['1Q', '2Q', '3Q'], values: [41, 44, 47] } }]);   // 3-5 items
p.stat(p.body, { value: '9.4', unit: '일', claim: '무엇의 숫자인가', detail: '비교 기준', facts: [{ v: '4.1일', t: '결재 대기' }] });
p.change(p.body, { labels: ['현재', '도입 후'], items: [{ label: '계약 소요일', note: '상반기 평균', before: 9.4, after: 1.9, unit: '일', delta: '△80%', good: true }] });   // 1-3 items; returns the area below
```
`good` colours the delta (true green, false red); it is about the meaning, not the direction.

## Charts (native: right-click → 데이터 편집)
```js
p.chart(left, { type: 'column', title: '분기 매출', unit: '억 원', cats: ['1Q', '2Q', '3Q', '4Q(추정)'], series: [{ name: '매출', values: [114, 123, 128, 134] }],
  highlight: 2, forecast: 3, target: { value: 125, label: '목표' }, callout: { at: 2, text: '첫 목표 달성' } });
p.chart(left, { type: 'combo', title: '매출과 이익률', unit: '억 원, %', cats, series: [{ name: '매출', values: [] }, { name: '이익률', values: [], fmt: '0.0"%"' }], highlight: -1 });
p.chart(left, { type: 'line', title: '점유율', unit: '%', cats, series: [{ name: '당사', values: [] }, { name: 'A사', values: [] }], highlight: '당사', min: 10 });
p.chart(left, { type: 'waterfall', title: '이익 변화', unit: '억 원', items: [{ name: '작년', value: 86, total: true }, { name: '판매량', value: 39 }, { name: '물류비', value: -29 }, { name: '올해', value: 96, total: true }], min: 40 });
p.chart(left, { type: 'bar', title: '사유별 건수', unit: '건', cats: ['결재자 부재', '우편'], series: [{ name: '건수', values: [168, 121] }], highlight: 0 });   // ranking: sort first
p.chart(left, { type: 'stacked', title: '채널별 매출', unit: '억 원', cats, series: [], totals: true });   // 'stackedBar' = horizontal; percent: true = 100%
```
- `highlight`: category index(es), negative counts from the end, or a series name (several columns per category: the last series by default, so put 계획 before 실적). `forecast`: first estimated category, hatched. `min`: cuts the axis and says so. `max`, `fmt` ('#,##0.0'), `labels: 'none'`, series `color`.
- Decimals are shown as given. A short `unit` (%, 년, 시간) goes on the values. Use `null` for a missing value.
- Waterfall: give the changes; it may start below zero or cross it. A total that differs from the running sum is drawn as given, with a warning. `upBad: true` when an increase is bad (cost); an item can set its own `color`.
- Up to about 12 columns or 8 bars.
- **Every value is a native label and follows 데이터 편집.** The chart's sheet has helper columns with formulas behind stacks, waterfalls and line ends: edit the series columns, and in a waterfall only 변동. The axis range is fixed, so after a much larger number the user resets it under 축 서식 > 최대값. Negatives print as △. Callouts and the target line are drawn on the slide and grouped with the chart, so move them by hand if the data changes a lot.

## Tables (native)
```js
p.table(lower, { title: '사업부별 실적', unit: '억 원', head: ['사업부', '계획', '실적', '달성률', '판정'], widths: [1.6, 1, 1, 1, 1],
  rows: [['주방', 420, 452, '107.6%', { t: '초과', tone: 'pos', bold: true }], ['합계', 420, 452, '107.6%', '']], total: true, hlCol: 3 });
```
Without `widths`, columns size themselves to the content. Columns whose cells are all numbers align right; override with `align: ['left', 'right', …]`. A cell is a value or `{ t, bold, tone: 'pos'|'neg'|'warn', color, fill, align, colspan }`, or `{ runs: [{ t, bold, br }, { t, color: 'sub', size: 12 }] }` for two lines. Also `hlRow`, `group: [row indexes]` for heading rows, `size`, and `note: '결론'` or `{ t, d }` for a conclusion under the table. Rows stretch to fill the area, so a table beside a chart ends level with it. A column with nothing in it is left out. It returns the area left below. Whole numbers in a 연도 column print without a comma. Over about 12 rows, continue on the next slide.
```js
p.options(p.body, { pick: 1, tag: '추천', options: [{ name: '증축', sub: '용인' }, { name: '신설', sub: '음성' }, { name: '위탁', sub: '5년' }],
  rows: [['총투자', '210억 원', '480억 원', '없음'], ['처리 능력', '62천 박스', { t: '82천 박스', sub: '2031년까지 충분' }, { t: '계약 물량', tone: 'neg' }]] });   // 2-4 options, 4-7 rows
p.risks(p.body, [{ risk: '공사비 상승', detail: '원인', level: '상', impact: '영향', plan: '대응', owner: '재무팀\n2027. 3.' }]);   // 상·중·하; detail, impact and owner are optional
```

## Diagrams
```js
p.process(p.body, [{ t: '작성', d: '설명\n둘째 줄', meta: '0.2일', focus: true }], { metaLabel: '평균 소요' });   // 3-5 steps
p.timeline(upper, [{ when: '1~2주', t: '설계', d: '설명', done: true }, { when: '3주', t: '시범', d: '설명', focus: true }]);   // about 3 in high; put a table below
p.gantt(p.body, { groups: [{ t: '2027년', span: 4 }], periods: ['1분기', '2분기', '3분기', '4분기'], now: 0.5,   // from, to, at, now: 0 = start of the first period
  rows: [{ t: '공사', owner: '시설팀', bars: [{ from: 1, to: 3.5, label: '토목·건축', focus: true }], marks: [{ at: 3.5, t: '준공' }] }] });   // owner and marks optional; overlapping bars stack, bars past the periods are cut with a warning
p.beforeAfter(p.body, { before: '현재', after: '개선 후', rows: [{ k: '처리 시간', from: '11.5시간', to: { t: '5.8시간', d: '보증 기준' } }] });
p.matrix(left, { x: { label: '실행 용이성' }, y: { label: '효과' }, quads: ['준비 후 추진', '지금 시작', '보류', '여유 있을 때'], hot: 1, items: [{ label: '자동 분류', x: 0.7, y: 0.8, focus: true }] });
p.org(p.body, { t: '추진단장', d: '최고운영책임자', children: [{ t: '건설', d: '시설팀', members: ['인허가', '감리'], focus: true }] });
p.layers(p.body, [{ k: '화면', items: ['작성', { t: '서명', d: '본인 확인' }], focus: true }, { k: '연계', items: ['ERP', '메신저'] }], { side: { t: '보안', items: ['접근 통제'] } });
p.decision(p.body, [{ t: '투자 한도 승인', d: '조건', amount: '480억 원', owner: '재무본부장', due: '오늘' }]);   // only t is required
p.image(area, 'photo.jpg', '대체 텍스트');   // cropped to fill
```

## Drawing your own
`p.rect(area, color, { line, shape: 'ellipse' })`, `p.hline(x, y, w)`, `p.vline(x, y, h)`, `p.arrow(x1, y1, x2, y2)`, and `new Area(x, y, w, h)` (exported). `mail()` in `training_visual.js` draws a mail window this way.
Colour names: `ink`, `sub` (secondary text), `line`, `tint`, `deep`, `accent`, `accentText`, `onAccent`, `pop`, `mute`, `pos`, `neg`, `warn`, `paper`. They follow the theme and dark slides, and most sit in PowerPoint's own theme palette, so the user can recolour the deck under 디자인 → 색.
