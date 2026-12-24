# 문서 만들기: kit/video.js

`const v = require('…/kit/video.js')({ video, tag, sources, theme, title, org, brief, numbered })`, 그리고 `v.save('out/이름', [ … ], { xlsx, footer, footnotes, pdf: false })`.

- `video`: `yt.py`가 만든 폴더. 여럿이면 `{ jul: 'yt/ID1', nov: 'yt/ID2' }`와 보일 이름 `tag: { jul: '7월', nov: '11월' }`.
- `sources`: 밖의 출처. `{ omb: { org, title, date, url, seen } }` 또는 verified-research 형식의 `notes.md`. 글에서는 `[@omb]`.
- `title`, `org`: 머리글. `brief: true`는 첫 쪽 머리글을 없앤다. `numbered: false`는 제목 번호를 없앤다.
- `theme`: `navy` 교육·공공 · `cobalt` 촘촘한 실무 정리 · `pine` 분석·비교 · `ember` 기사·이야기 · `wine` 확인·감사 · `ochre` 지역·문화. 회사 색은 `theme: { ...require('…/kit/video.js').themes.pine, accent: 'C8102E', mid: 'E08A98', pale: 'FBF0F2' }`.
- 글에는 `**굵게**`, `[12:30]`, `[12:30-13:10]`, 영상이 여럿이면 `[nov 12:30]`, `[@id]`, `[^1]`(각주), `\n`. 시각은 문장 끝에 두면 마침표 뒤로 간다. 굵은 글씨 안에는 넣지 않는다.

## 첫 쪽

| 호출 | 쓰임 |
|---|---|
| `brief({ kind, question, answer, lead, date, band })` | 문서의 머리. `answer`가 가장 크다. 두 줄이면 `\n`으로 끊는다. `band: true`는 어두운 띠 |
| `cover.frame({ at 또는 file, alt, kind, title, message, meta, high })` | 영상의 한 장면이 위를 채우는 표지. 1080p로 받은 사진이 어울리고 글자가 많은 슬라이드는 맞지 않는다 |
| `cover.editorial` `cover.block` `cover.side` | 그림 없는 표지. `{ kind, title, message 또는 subtitle, meta }` |
| `card({ image: { at }, note })` | 어떤 영상인지: 작은 그림, 제목(링크), 채널, 날짜, 길이, 나온 사람 |
| `points([{ title, text, at }])` | 요점 셋에서 다섯. `at`은 하나나 여럿 |
| `outline([{ at, title, text, key }], { title, end })` | 영상 전체를 실제 비율의 막대로, 아래에 부분마다 한 줄. `key`는 볼 만한 곳. 열 줄 안쪽이면 첫 쪽에 들어간다 |

## 본문

- `h1`, `h2`, `p`, `lead`, `list(항목, 'number')`, `callout(이름, 글)`, `note(글)`. `part('9:27', '10:52')`는 제목 아래 "영상 어디인지" 한 줄.
- `scene({ at, caption, text: [글…], wide: 58, credit, alt })`: 화면과 설명을 나란히. `text`가 없으면 그림만 크게(`width` mm). 그림 파일이 없으면 그 자리에서 받아 온다. 내 그림은 `file: '경로'`.
- `scenes([{ at, caption }…], { title })`: 그림 둘에서 넷을 한 줄로. 전과 후, 순서.
- `quote({ at, text, ko, by })`: 원문과 우리말. 틀린 자막은 `{들린 말→바른 말}`.
- `qa([{ at, q, a, by }])`, `terms([{ term, text, at }])`, `steps([{ what, who, when, at }], { title })`.
- `checklist([{ what, who, by, at, basis }], { title })`: □ 할 일 / 누가 / 언제까지 / 근거. Word에서 네모를 눌러 표시할 수 있다. 근거는 영상의 시각(`at`)이나 `basis: '법 제34조[@law]'`. 영상에 없는데 더한 줄은 `**[법]**`처럼 앞에 적는다. 비어 있는 열은 빠진다.
- `table({ title, unit, head, rows, source, widths, align: 'lrrc', emphasis: 행, pick: 열, valign: 'top' })`: 번호는 0부터. 칸은 글, 숫자, `{ text, bold, color, fill, align }`. `change({ title, labels, items: [{ label, before, after, unit, delta, tone: 'bad' }], source })`: 전과 후. `kpis([{ label, value, unit, note }])`.
- `figure({ title, unit, chart: () => v.column({…}), source, aside: { big, text } })`: Word에서 고칠 수 있는 진짜 차트. `column`·`bar`는 `cats, values, highlight`, `line`은 `cats, series: [{ name, values, strong }], target`, `stack`은 `cats, series, percent`. 공통 `fmt: '0.0'`, `height`(mm), `alt`.

## 확인

- `claims([{ said, at, verdict, why }], { title })`: 영상에서 한 말 / 판정 / 확인한 것.
- `verdict({ claim, by, at: '틀림' })`: 가장 중요한 주장 하나를 척도 위에. 맞음 / 대체로 맞음 / 절반만 맞음 / 대체로 틀림 / 틀림.
- `certainty({ sure, split, unknown, notes })`, `from('omb', '덧붙일 말')`(표와 차트의 자료 줄).
- `about({ notes, credit })`: 맨 끝에 한 번. 영상, 어떤 자막인지, 바로잡은 표시, 밖의 출처가 저절로 들어간다. 앞 쪽에 조금 모자라 넘칠 것 같으면 스스로 두 단으로 줄인다. 출처의 `title`은 그 페이지에 적힌 제목 그대로. 그림의 권리는 `credit`에.

## 엑셀

`save(이름, 본문, { xlsx: [v.clips([{ from, to, text, ko, by, use, care, frame }], { title })] })`. 본문을 `null`로 주면 엑셀만 만든다. 시작 시각은 링크, 길이는 수식, `frame: true`나 `frame: '20:40'`이면 그 화면이 칸에 들어간다. 비어 있는 열은 빠진다. 다른 시트는 `{ name, title, note, head, rows, formats, widths, total }`로 더하고, `'=…'`는 수식이다(표는 B열에서 시작, `{r}` 자기 행, `{first}` `{last}`).

## 쪽을 다듬을 때

- `참고: 3쪽 아래 35%가 비어 있음`: 다음 쪽 그림의 `wide`를 줄여 당겨 오거나, 문단을 옮긴다. 마지막 쪽은 비어도 된다.
- `마지막 쪽에 영상과 출처 목록만 있음`: 앞 쪽의 그림이나 문단을 조금 줄인다.
- `대본에 없는 인용`: 틀린 말을 고치거나 따옴표를 뺀다. 밖의 자료에서 온 말이면 바로 뒤에 `[@id]`를 붙인다. `인용에서 고친 말`은 [ ]로 바꾼 말과 대본의 말을 나란히 보여 준다.
- Word에서 고친 뒤 PDF만 다시: `python3 kit/pdf.py 문서.docx`.
- 저장할 때 `가리키는 시각이 없는 구간`이 나오면 그 부분을 읽고 뺀 것인지 확인한다. 비교나 팩트체크에서는 나오는 것이 보통이다.
