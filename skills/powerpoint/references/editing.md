# Editing decks and filling in templates

A `.pptx` is a ZIP of XML. For a few text or colour changes `deckcraft-cli run --in deck.pptx --cmd 'id={json}' --save out.pptx` is enough (`deckcraft-cli commands`, `deckcraft-cli describe ID`). For structural work, unpack it.

Look first: `deckcraft-cli render template.pptx --all template-slides/` and `markitdown template.pptx` (`pip install -q "markitdown[pptx]"`). Map each content section to a template slide and vary the layouts.

```bash
python3 -c "import sys,zipfile; zipfile.ZipFile(sys.argv[1]).extractall('unpacked')" deck.pptx
python3 scripts/add_slide.py unpacked/ slide2.xml --after slide2.xml   # duplicate a slide (or slideLayoutN.xml); prints the new path
# reorder / delete slides = edit <p:sldIdLst> in ppt/presentation.xml
python3 scripts/clean.py unpacked/                                     # after deletions: removes orphaned slides, media, rels
# edit slide content in ppt/slides/slideN.xml
(cd unpacked && rm -f ../out.pptx && zip -Xr ../out.pptx .)            # zip from INSIDE the folder
python3 scripts/office/validate.py out.pptx --original deck.pptx       # optional; ignores faults the template already had
```

- **Add, delete and reorder before editing content.** `add_slide.py` copies a slide as it is, and `clean.py` deletes any slide missing from `<p:sldIdLst>`.
- **Duplicate with `add_slide.py`, not by copying files**: it does every registration. It also takes a file directly: `add_slide.py deck.pptx slide2.xml -o out.pptx` (without `-o` it rewrites the input). A duplicate still shares its source's chart and SmartArt parts, so editing one changes the other.
- **python-pptx** cannot duplicate a slide, collapses formatting on `text_frame.text = "..."` (assign `run.text`), and cannot read SVG/EMF art.
- Never reorder the children of `<p:presentation>`: a moved `<p:notesMasterIdLst>` makes the deck unopenable.
- Legacy `.ppt`: nothing here converts it, so ask for a `.pptx`. `.potx` works the same way; keep the extension.

Filling in a template:

- Keep its fonts, colours and layouts. Follow the content rules in [craft.md](craft.md), not the kit's look.
- Parse XML with `defusedxml.minidom`; `xml.etree.ElementTree` rewrites namespace prefixes and corrupts the deck.
- Template slots are not your items. With 3 team members and 4 slots, delete the whole fourth group (picture and text boxes).
- One `<a:p>` per list item, copying the sibling's `<a:pPr>`. Let bullets inherit from the layout; never type "•".
- Korean runs need `lang="ko-KR"` on `<a:rPr>`; with `en-US`, PowerPoint breaks lines in the middle of a word.
- Text with leading or trailing spaces needs `xml:space="preserve"` on its `<a:t>`.
- To reuse a template icon or picture, duplicate a slide that already contains it.
