# From the user's facts to a finished document

Read this when the story is not obvious from the request: reports, proposals, one-pagers. Forms, certificates and short notices do not need it.

## 1. Decide before writing (two minutes)

Answer these in one line each. They set the length, the sample and the first page.
- **Who reads it, and what will they do afterwards?** Approve money, choose a supplier, follow a procedure, keep it on file.
- **The one sentence they must remember.** It becomes the summary headline, almost word for word: "3년 만에 경증 응급실 방문이 40% 줄었다. 남은 과제는 남부권이다."
- **How it is read.** Printed and handed out (portrait, more text), shown or mailed as an introduction (landscape, few words), looked up later (contents, tables).

## 2. Storyline

Write only the page headings first and read them in a row. They must tell the whole story by themselves. If a heading could sit in any other report ("추진 현황", "주요 성과"), it says nothing yet.

| Weak | Works |
|---|---|
| 매출 현황 | 온라인이 끌어올린 매출 412억 원 |
| 권역별 이용 분석 | 남부권 어린이는 중앙권의 4분의 1만 이용한다 |
| 향후 계획 | 4년 차에는 15.8억 원으로 남부권을 연다 |

Usual orders. Report: summary → what happened → why → what is still wrong → what to decide → method. Proposal: the customer's problem in one number → our answer → proof → a customer's result → price → next step. Guide: the answer on page one → steps → limits table → allowed / not allowed → questions → contact. One page: conclusion → 3-4 numbers → two figures → one table → decision.

## 3. Numbers and sentences

- Every number has a unit, a period and something to compare with: last year, target, average, another group. "28분" alone means nothing; "28분, 응급실은 112분" does.
- After the number, say what it means or what caused it. If the data does not give the cause, say that it is not known.
- Keep the user's figures as given. Compute the rest yourself (sum, share, change, per unit) and check that totals add up and that text, table and chart show the same value. Change between percentages is %p.
- Missing data: do not invent it and do not hide it. Leave the item out if the story works without it; otherwise write "집계 중(12월 확정)" in the cell or list it in your reply as something to fill in. Mark estimates as estimates, with the assumption beside them.
- Quotes, client names, awards and certificates only if the user supplied them.
- Leave out: greetings, the history of the department, definitions everybody knows, a second chart that says the same thing, adjectives without a number.
- Plain Korean, short sentences, one ending style through the document (이다 or 합니다). A printed page has 3 to 5 blocks, not 9.

## 4. Look of a page

- **One thing is seen first:** the headline plus one big number, one chart or one table. Everything else is clearly smaller. If two things compete, shrink one.
- **Vary the pages.** Chart wide on one, chart beside text on the next, a table, a big number, a quote. Same margins, colours and headings hold them together.
- **Colour means "look here".** The accent goes on the one bar, row, line or number the heading talks about; the rest is grey. No second accent.
- **Lines and space, not boxes.** Use at most one tinted block (`note`) on a page. No card grids, side stripes, icons as decoration, gradients, emoji.
- **Empty space.** The kit stretches a light page a little. If it still ends at two thirds, it says too little: add the table or the reason behind the chart, or merge two pages. If it is too full, cut words before shrinking type. Two lines alone on the last page of a `flow`: cut two lines.
- **Break headings by meaning** with `<br>`: "예산은 두 배가 됐지만 / 진료 1건에 드는 시비는 21% 줄었다". No line with a single short word.
- **Covers need an idea** from this document's subject. Choose the pattern in kit.md (Covers), or draw your own few SVG shapes. A user's real photo beats both: `<img style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover">`.

## 5. Which chart

| The heading says | Chart | |
|---|---|---|
| grew, fell, over 3 to 8 periods | `column` | highlight the last or the turning point |
| trend over many periods, against others or a target | `line` | one bold line, others grey |
| biggest, smallest, above the limit | `rank` | `ref` line for average or limit, `prev` for last year |
| why the total changed | `bridge` | budgets, profit |
| the mix changed | `stack`, `share` | 4 parts or fewer |
| before and after, one item | `pair` | not a two-bar chart |
| before and after, several items | `slope` | highlight one |
| one share matters | `donut`, `waffle` or just a big number | never more than 4 slices |
| exact values are looked up | a table | |

The caption says what is measured, the small line gives scope and unit, the note on the chart gives the reason ("구독 요금제 도입"). Column charts start at zero. For a line far from zero set `"min"` and keep the axis labels.
