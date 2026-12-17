# Working with OpenDesign

## The division of labor

| Who | Does |
|---|---|
| The agent | Authors the HTML (design craft, content, QA), names things, decides when to publish |
| OpenDesign daemon | Stores project files, mints sandboxed preview URLs, exports HTML/ZIP, imports Claude Design zips |
| The user | Opens the preview link or the PDF the agent uploaded |

OpenDesign's own chat/agent loop (`/api/chat`) is deliberately not used: authoring stays with this agent so the same craft and QA gates apply everywhere.

## Authoring rules

- Craft and gates come from the owning skill: decks from `frontend-slides` (fixed 1920×1080 stage, `check-deck.py`, `export-pdf.sh`), UI from `figma-design`. This skill only stores, links and exports.
- No CDNs: the recorded preview CSP is `sandbox allow-scripts allow-forms; default-src 'self' data: blob:`. Fonts go in as data: URLs (frontend-slides `embed-fonts.py`); images and other assets are uploaded alongside and referenced by relative name.
- Inline CSS/JS (unverified on the live server): that CSP has no `'unsafe-inline'`. Served as a response header, Chromium refuses every inline `<style>`, `<script>` and `style=` attribute and the deck renders as plain text; the same deck with its CSS/JS in same-origin files and data: fonts renders correctly (local probe, 2026-12-17: `/tmp/claude-1000/review/design/after/open-design/csp-probe.png`, `csp-split.png`; the server at 192.168.254.110 was unreachable, so whether it sends the header was not checked). So look at every preview link after upload; if unstyled, `python3 scripts/split-inline.py deck.html`, move the reported `style=` attributes into classes, upload `deck.html`, `deck.css`, `deck.js` and look again.
- PDF: the agent makes it (frontend-slides `bash scripts/export-pdf.sh deck.html`, or `chromium --headless --no-pdf-header-footer --print-to-pdf=deck.pdf deck.html`), looks at the pages, and uploads it next to the HTML.
- Name files as the user would (`q3-review.html`, not `output.html`); the file name appears in the preview URL.

## Worked calls

```
# create + upload + link
open-design projects.create --state-root R --name "Q3 실적 리뷰 덱" --kind deck
open-design files.put --state-root R --project-id P --path /workspace/q3-review.html --path /workspace/q3-review.pdf
open-design preview.link --state-root R --project-id P --file q3-review.html
chromium --headless --hide-scrollbars --window-size=1920,1080 --virtual-time-budget=5000 --screenshot=/workspace/preview.png "<webUrl>"   # look at it
# → data.webUrl: https://<web host>/api/projects/P/preview/<scope>/q3-review.html  (사람용; agent-api 접두사 없음, API 토큰 없이 열림)
# → data.apiUrl: https://<web host>/agent-api/api/projects/...                    (에이전트 검증용)

# revision: edit locally, re-gate, re-upload the same name, re-mint the link
open-design files.put --state-root R --project-id P --path /workspace/q3-review.html
open-design preview.link --state-root R --project-id P --file q3-review.html

# file deliverables on request
open-design export.html    --state-root R --project-id P --file-name q3-review.html --out-path /workspace/out/q3-review.html
open-design export.archive --state-root R --project-id P --out-path /workspace/out/q3-review.zip
open-design import.claude-design --state-root R --path "/workspace/Claude Design export.zip"
```

## Export reality (check `export.manifest`)

- Seen on the 0.20.3 deployment: standalone HTML, ZIP archive and manifest server-side; PDF export answered 501 and PPTX was off. The agent-made PDF covers PDF; `powerpoint` covers an editable deck.

## Delivery

Lead with the preview link, the PDF, and one or two sentences (what it is, what changed). The link opens without the API token for anyone who can reach the server network — inside the org that is the point; outside, send the files instead. When the room benefits from a durable card, publish the link plus a slide/QA summary through `artifact-design`.
