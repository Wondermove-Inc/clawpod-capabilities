---
name: word
description: "Use when the user wants a Word document (.docx or .dotx) created, read, or edited: reports, memos, letters, tables of contents, tracked changes, comments, or images. For HWP or HWPX documents use hwp-desktop."
---

# DOCX creation, editing, and analysis

A `.docx` is a ZIP archive of XML files. Choose your approach by task:

| Task | Approach |
|---|---|
| **Create** a new document | Write a `docx` (npm) script — see gotchas below |
| **Edit** an existing document | `unzip` → edit `word/document.xml` → `zip` (docx-js cannot open existing files) |
| **Read** content | `pandoc -t markdown file.docx` |

**Korean document?** Read [references/korean.md](references/korean.md) first and start from `scripts/examples/report_ko.js` (Malgun Gothic house style, 개조식, tables, TOC; renders clean).

## On ClawPod: use WordCraft

ClawPod agents have the **WordCraft** desktop app (Applications → Office) and `wordcraft-cli`; `soffice` only lists ArtCraft apps, so every render and conversion below uses WordCraft. It opens .docx/.doc/.odt/.rtf directly.

- **Render (optional preview):** `wordcraft-cli convert out.docx out.pdf`, or `wordcraft-cli render out.docx page-1.png --page 1`.
- **Read:** `wordcraft-cli text file.docx`; `info` (pages, words, properties) and `inspect` (structure) print JSON.
- **Convert:** `wordcraft-cli convert in out` between docx, doc (read only), pdf, odt, rtf, html, md and txt; `--update-fields` refreshes the table of contents and other fields.
- **Edit without a window:** `wordcraft-cli run --file in.docx --cmd 'id={json}' … --save out.docx` (`--author NAME` for tracked changes and comments); `wordcraft-cli commands` lists every command.
- **Visual work** the user should see, or a fix that is easier by hand: open the file in WordCraft on the desktop.

> Script paths below are relative to this skill's directory.

## Creating with docx-js — gotchas

Install once per session: `node -e "require('docx')" 2>/dev/null || npm install -g docx` (the global root is on `NODE_PATH`). The model knows the API; these are the footguns:

- **Page size defaults to A4.** For US Letter set `page: { size: { width: 12240, height: 15840 } }` (DXA; 1440 = 1″).
- **Landscape:** pass portrait dimensions and `orientation: PageOrientation.LANDSCAPE` — docx-js swaps width/height internally.
- **Tables need dual widths:** set `columnWidths` on the table AND `width` on every cell, both in `WidthType.DXA` (PERCENTAGE breaks in Google Docs). Column widths must sum to the table width.
- **Table shading:** use `ShadingType.CLEAR`, never `SOLID` (renders black).
- **Lists:** never insert `•` literally; use a `numbering` config with `LevelFormat.BULLET`.
- **`ImageRun` requires `type:`** (`"png"`, `"jpg"`, …).
- **`PageBreak` must be inside a `Paragraph`.**
- **Never use `\n`** — use separate `Paragraph` elements.
- **TOC:** headings must use built-in `HeadingLevel.*`; custom heading styles need `outlineLevel` set or they won't appear.
- **Don't use a table as a horizontal rule** — use a paragraph bottom border instead.
- **Dot-leader / right-aligned-on-same-line:** use `PositionalTab` (`alignment: PositionalTabAlignment.RIGHT`, `leader: PositionalTabLeader.DOT`) inside a `TextRun`, not literal `.` or space padding.
- **Charts:** draw an SVG, rasterize it with Chromium (`chromium --headless --screenshot=chart.png --window-size=1600,900 chart.html`), insert with `ImageRun`.

## Refresh fields, then optionally look

After writing a `.docx`, refresh its TOC; a quick render and look is optional — fix anything obvious and deliver:

```bash
wordcraft-cli convert output.docx output.docx --update-fields   # fills the TOC and page numbers in place
wordcraft-cli convert output.docx output.pdf                     # optional preview
pdffonts output.pdf    # fonts actually used; the renderer silently substitutes ones it lacks (e.g. Malgun Gothic)
pdftoppm -png -r 80 output.pdf page && ls page-*.png   # then Read the images
```

If `pdffonts` shows a substitute, preview a font-swapped copy so widths and bold are judged on a real font; ship the original (commands in references/korean.md). `pdftoppm` zero-pads page numbers (`page-01.png`…).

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

In the image: `pandoc` · `wordcraft-cli` · `pdftoppm`/`pdffonts` (Poppler) · `defusedxml`. Install per session: `docx` (npm, above) and `python3 -c "import lxml" 2>/dev/null || pip install -q lxml` (needed by `validate.py`).

_Modified by Wondermove for ClawPod: removed `scripts/accept_changes.py` and `scripts/office/soffice.py` and replaced their LibreOffice steps with `wordcraft-cli` (LibreOffice is not installed on ClawPod); added the "On ClawPod: use WordCraft" section, the Korean reference and example, and truthful install lines; renamed from `docx` to `word` so the catalog shows a familiar name; the frontmatter description was shortened to the registry's 500-character limit and the `license` frontmatter key was removed (the registry allows only name and description; terms remain in LICENSE.txt). Original: anthropics/skills@2c5958e._
