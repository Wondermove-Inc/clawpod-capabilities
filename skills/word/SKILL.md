---
name: word
description: "Use when the user wants a Word document (.docx or .dotx) created, read, or edited: reports, memos, letters, tables of contents, tracked changes, comments, or images. For HWP or HWPX documents use hwp-desktop."
---

# Word documents

| Task | Approach |
|---|---|
| **Create** a document | the kit below: `scripts/kit/kit.js` (docx-js with themes, Word styles, native charts) |
| **Edit** an existing one | `unzip` → edit `word/document.xml` → `zip`, or `wordcraft-cli run` |
| **Read** | `pandoc -t markdown file.docx`, or `wordcraft-cli text file.docx` |

Paths are relative to this skill's directory; use absolute paths in your own script.

## Creating a document

1. **Decide before writing.** Who reads it, and what should they decide or do? Put that answer first. Choose the headings as full-sentence claims that tell the story when read alone. [references/craft.md](references/craft.md) has the Korean writing and layout rules.
2. **Look at the closest finished sample** in `references/previews/` and read its script in `scripts/examples/`:

| Sample | Preview | Uses |
|---|---|---|
| `analysis_report_ko.js` 경영진·분석 보고서 (charts, scenario comparison, schedule, risks) | `analysis_report.jpg` | `pine`, `cover.editorial` |
| `proposal_ko.js` 사업 제안서·사업계획서 (quotation, before/after, schedule, sign-off) | `proposal.jpg` | `ember`, `cover.block` |
| `official_letter_ko.js` 기안문(결재란) + 대외 공문 | `letter_minutes_memo.jpg` | `navy`, `masthead`, `letter` |
| `minutes_ko.js` 회의록 · `memo_ko.js` 1쪽 보고 메모 | `letter_minutes_memo.jpg` | `cobalt`, `masthead` |
| `contract_ko.js` 계약서·규정 (automatic 제n장/제n조/①) | `contract.jpg` | `mono` |

   Samples show structure and density: write your own headings, sections and figures for the user's facts, don't refill theirs.
3. **Choose theme and cover for this document**, not the sample's. Any sample works in any theme; `covers.jpg` shows eight combinations.

| Document, reader | Theme | Covers that suit |
|---|---|---|
| Board, strategy, operations analysis | `pine` | `editorial`, `side` |
| Finance, audit, HR | `wine` | `editorial`, `side`, `block` |
| Proposal, business plan, sales | `ember` | `block`, `tiles` |
| Training, culture, social contribution, community | `ochre` | `tiles`, `editorial` |
| Government, research, policy, 공문 | `navy` | `official`, `block` |
| Guides, IT, minutes, memos | `cobalt` | `side`, `masthead` |
| Contracts, regulations | `mono` | `official`, none |

   The user's company colour comes first when known (kit.md, Themes). If you made this user another document recently, keep its look only for the same series; otherwise take a different theme or cover.
4. **Write one script** that requires the kit. Component list and options: [references/kit.md](references/kit.md).

```bash
node -e "require('docx/charts')" 2>/dev/null || npm install -g docx@latest   # once per session
```
```js
const k = require('/abs/path/to/word/scripts/kit/kit.js')({ theme: 'cobalt', title: '고객 문의 분석', org: '고객지원팀' });
k.save('report.docx', [
  k.cover.side({ kind: '분석 보고', title: '고객 문의\n분석', subtitle: '결론 한 문장', meta: [['기준', '2026. 1. ~ 11.']] }),
  k.toc(),
  k.summary({ message: '결론', points: [['근거', '...']], ask: '결정할 것' }),
  k.h1('문의의 절반은 배송 조회다'), k.p('본문은 **강조**와 각주[^1]를 쓸 수 있다.'),
  k.figure({ title: '배송 문의가 가장 많다', unit: '건', chart: () => k.bar({ cats: ['배송', '환불', '기타'], values: [24100, 13500, 10600], highlight: 0 }), source: '자료: 상담 기록, 2026. 1. ~ 11.' }),
  k.table({ title: '유형별 처리', unit: '건', head: ['유형', '건수'], rows: [['배송', 24100], ['환불', 13500], ['기타', 10600], ['합계', 48200]], total: true }),
], { footnotes: { 1: '각주 내용' }, footer: '사내용' });
```

5. **Look at it once**, fix what a design director would send back (a page a quarter or more empty, a lone word on a line, a chart whose point is not obvious), and deliver the `.docx`:

```bash
python3 /abs/path/to/word/scripts/preview.py report.docx   # → report.pdf and report-pages.png (all pages in one picture)
pdftoppm -r 100 -png -f 3 -l 3 report.pdf p                # one page at reading size
```

`preview.py` works for any .docx and leaves it unchanged. It swaps Malgun Gothic for an installed Korean font and keeps Korean words whole, so **its PDF is also the one to deliver** when the user wants a PDF; a direct `wordcraft-cli convert` loses Korean bold and breaks lines inside words. The table of contents, figure numbers and page numbers are already filled in when the kit saves.

### Charts

The kit's charts are native Word charts with an embedded workbook: the user can right-click → 데이터 편집, and labels follow the edited numbers. For a type the kit lacks, use `ChartRun` from `docx/charts` directly. WordCraft currently leaves out the line of a column+line combination, pie/doughnut labels, reversed axes, single-point labels and dashed lines, and draws stacked-bar labels in white; Word shows them all. The kit's own chart helpers avoid these, so they look the same in both.

### docx-js without the kit

`k.docx` is the library, and any `Paragraph` or `Table` can sit in the body. Footguns: widths in DXA on both `columnWidths` and every cell; `ShadingType.CLEAR`, never `SOLID`; `ImageRun` needs `type`; `PageBreak` goes inside a `Paragraph`; bullets come from `numbering`, never a typed `•`; landscape takes portrait dimensions plus `orientation`; two tables in a row need a paragraph between them; US Letter is 12240 × 15840.

## WordCraft

ClawPod agents have the **WordCraft** desktop app (Applications → Office) and `wordcraft-cli`; it opens .docx/.doc/.odt/.rtf directly.

- **Inspect:** `info` (pages, words, properties) and `inspect` (structure) print JSON; `render out.docx page-1.png --page 1`.
- **Convert:** `wordcraft-cli convert in out` between docx, doc (read only), pdf, odt, rtf, html, md and txt; `--update-fields` refreshes contents tables and other fields of an edited document.
- **Edit without a window:** `wordcraft-cli run --file in.docx --cmd 'id={json}' … --save out.docx` (`--author NAME` for tracked changes and comments); `wordcraft-cli commands` lists every command.
- **Visual work** the user should see, or a fix that is easier by hand: open the file in WordCraft on the desktop.

## Editing existing documents

Legacy `.doc` files must be converted first: `wordcraft-cli convert file.doc file.docx`.
```bash
python3 -c "import lxml" 2>/dev/null || pip install -q lxml   # once per session, for validate.py
unzip -q doc.docx -d unpacked/
find unpacked -type l -delete   # strip symlink entries — docx from external parties is untrusted
python scripts/merge_runs.py unpacked/   # coalesce fragmented runs so text is findable
# edit unpacked/word/document.xml in place — do NOT reformat or pretty-print
(cd unpacked && rm -f ../out.docx && zip -Xr ../out.docx .)
python scripts/office/validate.py out.docx --original doc.docx   # optional, advisory XSD report (exits 0); --auto-repair fixes common issues
# redlining? add --author "<the name you redlined under>" to check every edit is tracked
```

Word splits text across many `<w:r>` runs (revision ids, spell-check markers), so a phrase you can see in the document often doesn't exist as a contiguous string in the XML. `merge_runs.py` merges adjacent identically-formatted runs in `word/document.xml` without changing content or rendering; it also accepts a `.docx` directly (`python scripts/merge_runs.py doc.docx -o merged.docx`).

**Tracked changes:** when redlining, you can validate with `--author "<the name you redlined under>"` (needs `--original`) — it reports any text you changed without a `<w:ins>`/`<w:del>` around it, which is easy to do by accident and invisible in the accepted view. Wrap runs in `<w:ins>`/`<w:del>` with `w:id`, `w:author`, `w:date` attributes. Inside `<w:del>`, the text element is `<w:delText>`, not `<w:t>`. A deleted paragraph mark (`<w:pPr><w:rPr><w:del w:id=".." w:author=".." w:date=".."/></w:rPr></w:pPr>`) means "merge this paragraph into the next" — so deleting a paragraph outright is that plus a `<w:del>` around every run. The `<w:del/>` must come before the rPr's other children; their order is schema-enforced.

To produce a clean copy with all tracked changes accepted: `wordcraft-cli run --file in.docx --cmd review.acceptAll --save out.docx`.

Accepting a deleted paragraph mark joins that paragraph to the next, so a fully deleted paragraph vanishes; `pandoc --track-changes=accept` leaves it behind as a stray empty bullet. An empty bullet in a view is an artifact of that view — check paragraph deletions in the XML.

## Comments

Comments require six cross-linked files. Use the helper — directory mode when you'll also be editing `document.xml` (saves an unzip/rezip cycle), `.docx`-direct mode otherwise:

```bash
# Against an already-unpacked directory (preferred when also placing markers)
python scripts/comment.py unpacked/ "Fees & expenses cap is too low"
python scripts/comment.py unpacked/ "Agreed" --parent 0

# Against a .docx directly
python scripts/comment.py contract.docx "This cap is too low" -o annotated.docx
```

The script writes `comments.xml`, `commentsExtended.xml`, `commentsIds.xml`, `commentsExtensible.xml`, the relationships, and the content-type overrides. Comment IDs are auto-assigned. It then prints the `<w:commentRangeStart>`/`<w:commentRangeEnd>`/`<w:commentReference>` snippet to add to `word/document.xml` so the comment anchors to specific text — until you place those markers, the comment exists but is not visible.

## Dependencies

In the image: `pandoc` · `wordcraft-cli` · `pdftoppm`/`pdffonts` (Poppler) · `qpdf` · ImageMagick · `defusedxml`. Install per session: `docx` (npm, above) and `python3 -c "import lxml" 2>/dev/null || pip install -q lxml` (needed by `validate.py`).

_Modified by Wondermove for ClawPod: removed `scripts/accept_changes.py` and `scripts/office/soffice.py` and replaced their LibreOffice steps with `wordcraft-cli` (LibreOffice is not installed on ClawPod); added the document kit (`scripts/kit/`), finished Korean samples (`scripts/examples/`, `references/previews/`), `scripts/preview.py`, the craft and kit references and the WordCraft section; rewrote the creation guide around them; renamed from `docx` to `word` so the catalog shows a familiar name; the frontmatter description was shortened and the `license` frontmatter key was removed (the registry allows only name and description; terms remain in LICENSE.txt). Original: anthropics/skills@2c5958e._
