# Newsletter JSON contract

UTF-8 JSON. Required top-level fields: `schemaVersion` (number `1`), `profile`, `brand`, `edition`, `headline`, `preheader`, `executiveLead`, `atAGlance`, `keyNumbers`, `sections`, `synthesis`, `methodology`, `footer`, and `sources`. Optional: `locale`. Other fields are ignored with a warning. The lengths and counts below are editorial guidance: going outside them produces a warning, not an error. `render --template` takes `enterprise-light-v1` (default); the old name `enterprise-dark-v1` renders the same light template. Working examples: `examples/newsletter.json` (English) and `examples/newsletter-ko.json` (Korean).

| Field | Rule |
|---|---|
| `profile` | `brief` (1–4 sections, 2–8 cards), `newsletter` (2–6 sections, 3–12 cards), or `capability-catalog` (1–6 sections, 4–24 cards) |
| `locale` | `en` (default) or `ko` (any other value renders English labels with a warning). Sets `<html lang>` and every built-in label (핵심 요약, 한눈에 보기, 주요 수치, 섹션, 주요 사실, 왜 중요한가, 종합, 작성 기준, 출처, 수신 거부) |
| `brand` | `name` (≤80), `primaryColor` exactly `#RRGGBB`, optional `tagline` (≤160, shown under the name). The colour fills the top bar, buttons, and rules; link and label text use it darkened until it reads at 4.5:1 on the white card, the page, and the tinted boxes; buttons are filled with that darkened colour and white text, except a very light brand colour, which keeps its own fill with black text |
| `edition` | `label` (≤80, e.g. `2026년 12월호 · 제14호`) and ISO `date` (`YYYY-MM-DD`) |
| `headline` / `preheader` | ≤180 / ≤220 characters. The preheader is the inbox preview line |
| `executiveLead` | ≤2000 characters; 2–4 sentences that state the decision or news first |
| `atAGlance` | 2–6 items `{title (≤100), summary (≤300), signal? (≤160)}`; the signal sits in a right column 30% wide and wraps, so keep it to a short status (검토, 결정 필요) |
| `keyNumbers` | 2–4 items `{value (≤30), label (≤100), sourceIds (1–8 declared ids)}`; two tiles per row |
| `sections[]` | `{title (≤120), cards (1–12)}` |
| card | `title` (≤180), `facts` (1–8), `whyItMatters` (≤1000), `cta` `{label (≤80), url (https)}`, optional `imageUrl` (https; needs `imageAlt`) and `imageAlt` (≤240). `imageAlt` is only the `alt` of the image; without `imageUrl` nothing is shown |
| fact | `{text (≤600), evidenceRequired (bool), sourceIds (0–8)}`; every id must be a declared source (it becomes a link). An `evidenceRequired` fact without sources gets a warning. Citations render as numbered links `[1]` to the source |
| `synthesis` | 1–6 strings (≤500): analysis, clearly separate from facts |
| `methodology` | ≤2000: sources used, cut-off date, limits |
| `footer` | `tagline` (≤160) and `text` (≤500), optional https `unsubscribeUrl` |
| `sources` | 1–40 unique `{id, title, url (https), publisher, publishedAt (ISO date)}`; rendered as a numbered list |

Text is escaped during rendering; never put HTML in fields. The HTML is a 600px table layout with every style inline as hex (no `<style>` block, light background), so mail clients that strip CSS keep the design. `render` reports in `parity` (and as a warning) whether the headline, every card title, every CTA URL, every source URL, and both footer fields appear in both the HTML and the plain text; it still writes both files.

## 한국어 HTML·PDF·메일 기본값

렌더러가 아래 HTML 항목을 이미 적용한다. 작성자는 시각·금액 표기와 확인 단계를 지킨다.

- `<html lang="ko">`와 `<meta charset="utf-8">`를 넣는다.
- 폰트 스택: `font-family: Pretendard, "Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans KR", "Noto Sans CJK KR", sans-serif;` 파일로 공유·인쇄하는 HTML은 woff2를 동봉하거나 `@font-face`에 data: URL로 넣는다. 메일은 동봉할 수 없으니 이 스택에 맡긴다.
- 한글·숫자·영문에 같은 서체군 하나를 쓴다. 숫자만 다른 폰트로 바꾸지 않는다(표 숫자는 `font-variant-numeric: tabular-nums`).
- 한글에 monospace 폰트를 쓰지 않는다. 코드 조각에만 쓴다.
- `word-break: keep-all; overflow-wrap: anywhere;`로 단어 중간 줄바꿈을 막는다.
- 본문 `line-height: 1.6`(1.5~1.7), 제목 1.25~1.35. 자간은 기본값 또는 -0.02em까지만.
- 본문 크기: 화면·메일 15~16px, 인쇄 10~11pt, 발표 슬라이드 24px 이상.
- 시각은 KST를 적는다(2026-12-17 14:00 KST). 금액은 단위를 붙인다(1,234,000원, 12.3억원).
- 메일은 모든 스타일을 인라인 hex로, 폭 600px 표 레이아웃, 글자와 배경 대비 4.5:1 이상으로 쓴다.
- 확인(선택): Chromium으로 렌더해(`--screenshot` 또는 `--print-to-pdf`) 직접 본다. 한글이 빈 네모(tofu)나 다른 서체로 보이면 `fc-list :lang=ko`로 설치된 한국어 폰트를 확인하고, 폰트를 임베드하거나 스택에 있는 폰트로 바꿔 다시 렌더한다. PDF는 `pdffonts`로 한국어 폰트가 임베드됐는지 본다.
