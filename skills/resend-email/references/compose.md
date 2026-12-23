# Composing a mail people read

## Content

- Subject: the result in one line, under about 40 Korean characters, with a short tag the reader filters on: `[운영] 12월 3주차 점검: 가용성 99.97%, 장애 1건 조치 완료`. Never `보고드립니다`, `주간 보고`, or the date alone.
- Preheader (the hidden first `<div>` in the template): the second most important fact; mail clients show it next to the subject.
- Body order: greeting with the reader's name, the conclusion in the first two sentences, the numbers as a key-value table (headline number in the first row with a bold value; a 합계 row last, bold with a 2 px top border), the next step or deadline, then the sender team. Every number carries its source and time (`운영 대시보드, 12/17 09:00 KST 기준`).
- One call to action at most, as a button link with a real URL.
- Footer: team name, reply address, and why the reader got this mail.

## HTML part

A newsletter from the `enterprise-newsletter` skill is sent as it is: pass its `newsletter.html` and `newsletter.txt`. For everything else:

Copy `templates/transactional-ko.html` and replace the text; keep its structure. It is a 600 px table layout with every style inline as hex, so Gmail, Outlook, Naver Mail, and phone clients show the same thing. No `<style>` blocks, external CSS, web fonts, scripts, or background images. Tables for layout, `role="presentation"` on each. Keep `width="600"` plus `style="width:100%;max-width:600px"` on the card so it shrinks on phones.

## Text part

Write it yourself in plain sentences, same content and order as the HTML: blank line between paragraphs, `항목: 값` lines for the table, the link URL written out. Never Markdown: no `**bold**`, `#` headings, `- [ ]`, or `|` tables, because mail clients show those characters literally. `templates/transactional-ko.txt` is the twin of the HTML template.

## Optional quick look

Not required before sending. Copy `mail.html` and `mail.txt` to `/workspace/out/` (`mkdir -p /workspace/out` first), then call the harness through `cli_harness` (`harness.run.prepare`, then `harness.run`); paths are absolute, because the Gateway resolves relative ones against the harness folder:

```text
preview  {"from":"운영팀 <ops@example.com>","to":"kim@example.com","subject":"[운영] 12월 3주차 점검: 가용성 99.97%, 장애 1건 조치 완료","htmlFile":"/workspace/out/mail.html","textFile":"/workspace/out/mail.txt","previewDir":"/workspace/out"}
```

If you want to see it, render the written `/workspace/out/preview.html` once:

```bash
chromium --headless --no-sandbox --hide-scrollbars --window-size=600,1400 --screenshot=/workspace/out/p600.png file:///workspace/out/preview.html
chromium --headless --no-sandbox --hide-scrollbars --window-size=390,2400 --screenshot=/workspace/out/p390.png file:///workspace/out/preview.html
```

Glance at the PNGs, fix an obvious real problem (cut-off table, Markdown in the text part, wrong number) once, then send. Do not loop on it.

## 한국어 HTML·PDF·메일 기본값
- `<html lang="ko">`와 `<meta charset="utf-8">`를 넣는다.
- 폰트 스택: `font-family: Pretendard, "Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans KR", "Noto Sans CJK KR", sans-serif;` 파일로 공유·인쇄하는 HTML은 woff2를 동봉하거나 `@font-face`에 data: URL로 넣는다. 메일은 동봉할 수 없으니 이 스택에 맡긴다.
- 한글·숫자·영문에 같은 서체군 하나를 쓴다. 숫자만 다른 폰트로 바꾸지 않는다(표 숫자는 `font-variant-numeric: tabular-nums`).
- 한글에 monospace 폰트를 쓰지 않는다. 코드 조각에만 쓴다.
- `word-break: keep-all; overflow-wrap: anywhere;`로 단어 중간 줄바꿈을 막는다.
- 본문 `line-height: 1.6`(1.5~1.7), 제목 1.25~1.35. 자간은 기본값 또는 -0.02em까지만.
- 본문 크기: 화면·메일 15~16px, 인쇄 10~11pt, 발표 슬라이드 24px 이상.
- 시각은 KST를 적는다(2026-12-17 14:00 KST). 금액은 단위를 붙인다(1,234,000원, 12.3억원).
- 메일은 모든 스타일을 인라인 hex로, 폭 600px 표 레이아웃, 글자와 배경 대비 4.5:1 이상으로 쓴다.
- 선택: 한 번 렌더해 보고 한글이 빈 네모(tofu)로 보이는 등 명백한 문제만 고친 뒤 보낸다. 확인은 발송 조건이 아니다.
