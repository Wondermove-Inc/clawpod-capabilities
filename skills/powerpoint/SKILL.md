---
name: powerpoint
description: "Use when the user wants a presentation or slides without naming a format, a PowerPoint or editable Office deck, or anything with a .pptx or .potx file. For a deck where the design matters most use figma-design; for web slides use frontend-slides."
---

# PowerPoint decks

Paths are relative to this skill's directory.

| Task | How |
|---|---|
| **Create** a deck | The deck kit, below |
| **Edit** a deck or fill in a template | [references/editing.md](references/editing.md) |
| **Read** content | `pip install -q "markitdown[pptx]"` once, then `markitdown deck.pptx` (one block per slide); slide images: see Look |

## Create a deck

`scripts/kit/deck.js` is an importable module with themes, a 13.33 x 7.5 in grid and slide components: spacing, hierarchy, native charts and tables, title placeholders, slide numbers and Korean line breaking are taken care of. Your work is the story.

1. **Install once per session:** `node -e "require('pptxgenjs')" 2>/dev/null || npm install -g pptxgenjs`
2. **Plan** with [references/craft.md](references/craft.md): the reader and the decision, then the slide titles read top to bottom as the argument.
3. **Choose the look for this deck**, before writing: brand colours if the user has them, else a theme for the audience and subject, then a cover. All of them side by side: [themes and covers](references/previews/covers.jpg). Any theme works for any document; a company that gets three board decks should not get the same cover three times.

   | Theme | Feels like | Often right for |
   |---|---|---|
   | `board` pine green | calm, solid | 투자 심의, 제조·물류·식품·환경 |
   | `mono` black and white, red highlights | sharp, modern | 이사회, 투자자, 기술·디자인 회사 |
   | `wine` burgundy and brass | formal, premium | 금융, 법무, 문화, 유통 |
   | `public` navy and sky | conventional | 공공기관, 협회, 학교, 의료 |
   | `report` graphite and cobalt | precise, dense | 월간·분기 실적, 데이터 보고 |
   | `proposal` vermilion | warm, confident | 고객 제안, 영업, 마케팅 |
   | `campus` black on yellow | lively, large type | 교육, 제품 소개, 행사 |

   Brand colours: `createDeck({ theme: 'mono', colors: { accent: 'E4002B', deep: '3A0A12' } })`.
4. **See what good looks like** in the sample nearest to your document, then read its script for how parts are called. Borrow the craft, not the order, the theme or the cover.

   | Sample (`scripts/samples/`) | Document | Preview |
   |---|---|---|
   | `board_decision.js` | 이사회·경영진 의사결정 | [image](references/previews/board_decision.jpg) |
   | `sales_proposal.js` | 고객 제안서 | [image](references/previews/sales_proposal.jpg) |
   | `quarterly_report.js` | 분기 실적 보고 | [image](references/previews/quarterly_report.jpg) |
   | `training_visual.js` | 사내 교육, 글이 적은 발표 | [image](references/previews/training_visual.jpg) |

5. **Write your own script** next to the output, requiring the kit by its absolute path. For each slide pick the component its message needs from [references/kit.md](references/kit.md).

   ```js
   const { createDeck } = require('/abs/path/to/powerpoint/scripts/kit/deck.js');
   const d = createDeck({ theme: 'mono', title: '신규 매장 출점안', org: '점포개발팀', date: '2026. 12. 17.' });
   d.cover({ style: 'band', tag: '경영회의 안건', title: '성수에 첫 직영점을\n열겠습니다', subtitle: '2027년 4월 개점', figures: [{ label: '투자', value: '6억 원' }, { label: '회수', value: '2.4년' }], notes: '발표자가 말할 내용' });
   const p = d.slide({ title: '성수 유동인구는 2년 새 41% 늘었습니다', section: '왜 성수인가', source: '출처: 상권정보시스템, 2024~2026년 10월', notes: '…' });
   const [left, right] = p.body.cols([8, 4]);
   p.chart(left, { type: 'column', title: '하루 평균 유동인구', unit: '천 명', cats: ['2024', '2025', '2026'], series: [{ name: '유동인구', values: [58, 69, 82] }], highlight: -1 });
   p.insight(right, { head: '의미', points: [{ t: '주말이 평일의 1.8배입니다', d: '주말 인력을 두 배로 배치합니다.' }, { t: '20~30대가 63%입니다', d: '체험형 진열이 맞습니다.' }] });
   d.save('store.pptx', { preview: 'preview.pptx' });
   ```
6. **Look** at the preview, fix what a design director would send back, and deliver `store.pptx`.

Every `cover`, `section` and `slide` takes `notes`: write what the presenter says on that slide (the point, the number to stress, the likely question), not a copy of the slide. Content titles are 26pt, set by the kit; write one assertion of up to about 40 Korean characters.

Need something the kit does not have? `p.text`, `p.rect`, `p.hline` place parts on the same grid, and `p.s` is the pptxgenjs slide itself. Its traps: [references/pptxgenjs.md](references/pptxgenjs.md).

## Look

`d.save(file, { preview })` writes a second copy for this machine. The deliverable uses 맑은 고딕, which is not installed here; the copy uses a font that is, and shows chart numbers in their PowerPoint size and place. Render the copy, deliver the first file:

```bash
rm -rf slides sheet*.png && deckcraft-cli render preview.pptx --all slides
montage slides/slide-*.png -tile 2x3 -geometry 960x540+6+6 sheet.png    # up to 6 slides: sheet.png; more: sheet-0.png, sheet-1.png …
```

- **Showing the deck on this machine:** open the preview copy in DeckCraft. The deliverable opens there too, with all its numbers, but in thin titles and small chart labels, because DeckCraft has no bold for the missing font. In PowerPoint it looks like the preview. Tell the user which file is which.
- **PDF of the deck:** `deckcraft-cli convert preview.pptx deck.pdf`, from the preview copy.
- **A deck the kit did not make:** `deckcraft-cli run --in deck.pptx --cmd 'font.replace={"from":"Malgun Gothic","to":"Noto Sans CJK KR"}' --save preview.pptx`, or Korean bold is lost.
- `python3 scripts/office/validate.py deck.pptx` (needs `pip install lxml`) is an optional advisory check, useful after hand-editing XML.
- DeckCraft, the desktop app (Applications → Office), opens the deck when the user wants to watch or edit. `deckcraft-cli info deck.pptx` lists slides and layouts; `deckcraft-cli commands` and `describe ID` cover windowless edits. LibreOffice is not installed.

_Modified by Wondermove for ClawPod: LibreOffice steps replaced with `deckcraft-cli`; `scripts/thumbnail.py` and `scripts/office/soffice.py` removed; renamed from `pptx` to `powerpoint`, with a shorter description and no `license` key (terms are in LICENSE.txt). The deck kit (`scripts/kit`), samples (`scripts/samples`), previews and the kit and craft references are Wondermove's; the editing and pptxgenjs notes are condensed from the original. Original: anthropics/skills@2c5958e._
