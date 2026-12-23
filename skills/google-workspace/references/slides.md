# Google Slides

## Templates (`scripts/slides/`)

| File | Slides | Theme, cover here |
|---|---|---|
| `report.py` | 실적 보고 6장: 결론 → 숫자 → 채널 → 비용 → 과제 → 결정 | cobalt, `dark` |
| `proposal.py` | 고객 제안 6장: 문제 → 제안 → 효과 → 일정·비용 → 다음 할 일 | ember, `split` |
| `kickoff.py` | 킥오프 6장: 왜 → 목표·범위 → 일정 → 역할 → 첫 2주 | pine, `dark` |
| `training.py` | 교육 7장: 큰 글자, 고치기 전과 후, 실습 | wine, `light` |

Any theme and cover works with any deck; take the company colour first (`Deck(title, theme="mono", accent="#0F4C81", soft="#EAF1F7", created=arg(2))`).

## Steps

```text
slides.presentations.create  {"account":"a","body":"{\"title\":\"2026년 3분기 실적 보고\"}","outputPath":"/workspace/out/created.json","overwrite":true}
slides.presentations.batch-update  {"account":"a","params":"{\"presentationId\":\"<id>\"}","inputPath":"/workspace/out/report_deck.json","fields":"presentationId"}
slides.presentations.get  {"account":"a","params":"{\"presentationId\":\"<id>\"}","fields":"slides(objectId,slideProperties(notesPage(notesProperties)))","outputPath":"/workspace/out/report_deck.got.json","overwrite":true}
```

1. Create the empty presentation; the result file holds the IDs of its master and layouts.
2. `python3 my_deck.py /workspace/out /workspace/out/created.json` writes the request file and prints the update call. The kit sets the theme colours and font in the master and the title position in the 제목만 layout, so slides the user adds later match.
3. Speaker notes need a second pass: `get` as above, run the script again with the result as the third argument, send the notes file it writes.

## The kit

The page is 720 x 405 pt, margins 40, body from y 104 to 368. Every method returns the y where it ended.

| Call | Use |
|---|---|
| `d.cover(종류, 제목, 부제, 만든 곳, style="dark"/"split"/"light")` `d.section(번호, 제목)` `d.page(bg="soft")` | 표지, 구분, 빈 화면 |
| `d.slide(주장 제목, kicker=, source=, notes=)` | 제목은 진짜 제목 자리. 40자 안쪽 한 줄, `\n`으로 줄을 직접 나눈다 |
| `p.stats` `p.points` `p.callout` `p.steps(now=)` | 큰 숫자, 주장과 설명, 강조 상자, 시간 순서 |
| `p.columns` `p.bars` | 도형으로 그린 막대: 하나만 강조, 음수는 붉게 아래로, 빈 값은 –. 기준선은 `target=("목표", 500)` |
| `p.table(…, hi_col=, total=, tones=)` | 편집되는 표. 행 높이는 30pt부터 |
| `p.linked_chart(x, y, w, h, 시트 ID, 차트 번호)` | Sheets 차트를 연결. gsheets 키트가 만든 첫 차트는 1001번 |
| `p.image(x, y, w, h, 주소)` | 누구나 열 수 있는 주소만 |
| `p.text` `p.rect` `p.hline` | 같은 격자 위의 나머지 |

If Google refuses a text change on a layout or master (`providerMessage` names the request), use run the script again with `--no-master`: colours stay in the theme, title styling goes on each slide. `--no-scheme` writes colours directly, `--plain` does both.

Slides has no automatic shrinking for text made by API. The kit estimates heights and prints a line starting with `!` when texts or tables overlap, leave the page, or a title runs to two lines; shorten the words. Long titles and big numbers are made a little smaller first. Slide numbers cannot be inserted by API: 삽입 → 슬라이드 번호 → 모두 적용.

## Native or converted?

Native (this kit) for decks the user keeps editing in Slides: theme colours, placeholders, tables, charts linked to Sheets. Converting a .pptx from the `powerpoint` skill is right when that richer kit is needed or the file exists already: shapes, tables, layouts and notes come over, PowerPoint charts are reported to become pictures, 맑은 고딕 is replaced. Set the font to Noto Sans KR first (`deckcraft-cli run --in deck.pptx --cmd 'font.replace={"from":"Malgun Gothic","to":"Noto Sans KR"}' --save up.pptx`), upload ([operations.md](operations.md#office-files-and-pdf)) and look at every slide.

Look at one slide: `slides.pages.get-thumbnail` returns a short-lived `contentUrl` to download with `curl -o`.
