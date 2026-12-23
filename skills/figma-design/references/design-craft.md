# Design judgement

The kit takes care of spacing, contrast and states. This page is about the part it can not do.

## 1. Before any layer

Answer in one line each: who opens this, where and in what mood; the one thing the first screen is for; what they do most often; what must they never get wrong. If the user has a brand, its colours, type and photos come first (read them from their files: `examples/09-working-with-existing-files/`).

**One idea per product.** Find something in the subject that no competitor's screen would have, and give it the best place:

- A bakery app opens on a timetable of what leaves the oven next, not on a list of shops. Photos sit in an arched oven window.
- A charger-operations product draws each charger's last 24 hours as a strip of 24 cells, everywhere the charger appears.
- A house by the sea shows tomorrow's tide where others put three feature cards.

Test: swap the logo and the nouns for another company's. If the screen still works, there is no idea in it yet.

## 2. Choose the personality separately

Decide it from the audience, in words first ("plain, patient, large" for a public health service; "warm, quick, a bit cheeky" for a snack shop), then pick or change a theme to fit. Do not carry over the look of the sample you read for structure. Two decisions make most of the character: the display typeface and how large it dares to be, and one colour used as a field instead of an accent. Corners, lines and shadows follow the same mood.

Look twice at the easy defaults: cream paper with a serif and terracotta, indigo with white cards, near-black with one neon green, purple gradients. They are right only when the subject asks for them.

## 3. Hierarchy and density

- One focal point per screen, seen with half-closed eyes. Second and third step down in size, weight or colour, not in all three.
- Contrast in size: a heading at 1.2 times the body is a hesitation. Take 2 to 4 times for the thing that matters.
- **Vary the rhythm.** A screen of equal white cards says nothing is important. Mix a field of colour, an open list with hairlines, one large picture, one number. Cards are for things you can pick up; text and settings do not need a box.
- Density follows use. A tool used all day: 14 px text, 40 to 48 px rows, everything in view. Something opened once a week: one decision per screen.
- Space: 4 to 8 inside a group, 12 to 16 between items, 24 to 32 between groups, 48 and more between sections. Empty space gathers on one side on purpose; a half-empty lower half is unfinished.
- Touch targets 44 px or more. Body 15 to 17 on phones, nothing to be read under 12. Text contrast 4.5 : 1, controls 3 : 1.

## 4. Pictures

A picture has to tell something: the crust, the room, the person who will come. One light, one distance, one crop per product. Crop tighter than feels comfortable. Text goes on a calm area or on a scrim. If there is no photo, draw the subject itself, large: the animal on the scale, the stamp in the booklet, the loaf in the oven. A stock house with a tree could belong to anyone, and an icon in a grey box is not a picture. Real screens beat illustrations when you present a product.

## 5. Real content and real states

- Names of two and of nine characters, a price with six digits, an address on two lines, a badge that appears once in ten rows. Numbers agree with each other: totals add up, filters match the rows, dates have the right weekday.
- Leave out empty fields; do not print "없음" five times. Zero, "아직 없음" and "불러오지 못함" are three different messages.
- Every flow has the screen where it goes wrong. An empty state says what will be here and offers one way on. An error says what happened, what is safe and what to do now. Loading keeps the shape of the page.
- States of a control: default, pressed, focus, disabled, loading. Never colour alone.

## 6. Korean words

- Speak as a person at a counter: "자리 맡기", "4개, 12,800원 주문하기". A button says what happens; not "확인" or "제출하기". One level of politeness per product (해요 for consumers, 합니다 for public and work tools).
- Short: titles up to 12 characters or so, buttons up to 8 where the amount is not in it. Cut "~을 통해", "~하실 수 있습니다", "보다 나은", and slogans that fit any company.
- Break headlines where you would breathe, by meaning, with `\n`; never leave a particle or one word alone on a line. No break inside a word.
- Spacing and forms: 1월 14일(목), 오전 11:30, 12,800원, 350m, 010-0000-0000. Latin letters only where people really say them.
- Line height 150 to 165% for text, 120 to 135% for headings, tracking 0 to -2%. No italics.

## 7. What gives a design away as a template

Rows of identical cards with an icon, a title and two lines. Emoji or icons that decorate and do not inform. Purple-to-blue gradients. A coloured strip on the edge of each card. Everything centred, everything rounded. A tiny capital label above every heading. Badges on everything. Three columns of "빠른, 쉬운, 안전한". Shadows on every box. A dark mode that is only black. If you find one, ask what this place is really for and draw that.

## 8. Marketing, social, print

- One message per piece; the picture or the word carries it from across the street. Then the date, then the rest.
- Set each format again: a banner is not a small poster. Keep the drawing, the type and the colour.
- Story: keep the top 250 px and the bottom 340 px free of text. Link preview: readable at 300 px wide.
- Print: sizes in points (A3 842 x 1191, A4 595 x 842, card 255 x 156), art runs 3 mm past the edge, text stays 5 mm inside; export with `--bleed 3mm --crop-marks --cmyk` (end of `kit/samples/brand_festival.py`). The CMYK conversion is general; the print shop's own profile comes first.

## 9. Enterprise products and design systems

Large organisations do not buy screens; they buy a system that hundreds of people can build with for years. See `examples/enterprise/README.md` for real ones and `examples/11-enterprise/` for scripts.

- **Tokens in tiers.** Palette (every raw colour, never bound by products), roles (background, layer, field, border, text, icon, support, focus) whose values are aliases into the palette, then component tokens where a component needs its own. Themes, high-contrast variants and density are **modes** of the same variables, not copies of the file.
- **Every component is a matrix.** Kind x state at least, size as a property, and the states products forget: focus, disabled, read-only, invalid, loading, skeleton. Count variants against a real system before calling a component done.
- **Properties instead of overrides.** Text, visibility and swaps are properties; a nested part with its own variants (a status tag in a table row) is an exposed instance. A product team should never detach.
- **Density is designed.** Data-heavy screens need compact rows (24 to 32 px) as well as comfortable ones (48); bind heights to size tokens so density is one property.
- **Tables are the core screen.** Toolbar with search and filters, batch actions on selection, sortable headers, a status column that is not colour alone, row overflow menu, pagination, and a side panel or detail view. Design the empty, loading, error and no-permission versions.
- **Long flows show where you are.** Progress indicator, a summary that stays visible, validation that names the field and blocks the step, draft saving, a way back.
- **Documentation is part of the file.** For each component: anatomy with numbered parts and their tokens, sizes with measurements, do and do-not pairs, keyboard and screen-reader notes, and contrast ratios computed from the token values for every theme.
- **Releases.** A changelog that says added, changed, deprecated or fixed and whether products must act; a named version; a published library; proposals on a branch that is reviewed before merge.
- **Brand fonts.** An enterprise system names its own typeface. Install it before rendering (`~/.local/share/fonts`), or the review happens in a fallback face with different widths.

## 10. The last look

Open the images at reading size and ask: what do I see first, and is it the right thing? Where is it boring? Does any line end on one word? Is a picture doing nothing? Would I know whose product this is with the logo covered? Change one thing that answers the worst of these, then deliver.
