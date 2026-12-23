# Slides

`from figkit import Deck`. A deck is 1920 x 1080 frames on the same themes. The skeletons below take care of margins, type sizes and data drawing. **What makes the deck is what you put into them, so invent that first.**

## 1. One picture from the subject

Before any slide, find a thing in the subject that can grow, fill, move or calm down. It becomes the *motif*: the cover, the page mark in the corner, the step pictures, the marks of the main chart and the last slide.

| Subject | The picture | How it runs through the deck |
|---|---|---|
| Freight that comes home empty | a truck and its load | empty on the cover, one box fuller on every slide, a load rate of 57% is a truck drawn 57% full, full on the last slide (`deck_pitch.py`) |
| A headset for noisy call centres | a line of noise | jagged on the cover, calmer with every page, three calmer lines explain the process, almost still at the end (`deck_launch.py`) |
| Should a seaside house build a room or open in winter | the water line | the page mark is a tank that fills as the decision nears, the occupancy chart is one tide (`deck_brand.py`) |
| A night school for adults | windows of one building at night | one window lights per page, chart columns are floors with lit windows, sections are named after the hour |
| A soy-sauce maker moving to subscriptions | the level in a jar | sections are years of ageing, the revenue chart is jars, the closing slide opens the lid |

Test it: cover the title. Can someone still guess the subject from the first slide? If not, the picture is decoration.

```python
def jar(d, w, h, t):                       # t runs from 0 to 1: how far the talk, or a value, has come
    return d.level('M30 8H70V20C86 28 88 40 88 60C88 84 76 94 50 94S12 84 12 60C12 40 14 28 30 20Z', w, h, t, full='art4', empty='art1', stroke='ink')
d = Deck('gallery', name='장독대', motif=jar, footer='2027 사업 설명')
```

`d.level(path, w, h, t)` fills any shape up to `t`; for anything else draw with `path`, `rect` and `oval` in a `free` canvas and let `t` decide a count, a height, an angle or how rough a line is. Draw it so that it works at 88 px and at 900 px. `master=fn(d, info)` replaces the whole footer (`info`: number, total, section, ink) when you want your own page mark, for example a road along the bottom edge; `motif=None` gives a plain page number.

## 2. The story

One slide, one claim, in a sentence with a verb. Read only the headlines aloud: they should tell the story. Work out the time first (about a minute a slide, more for a chart) and give each slide `minutes=` and `notes=`: what to say, not what is written. Start with the thing the room did not know, not with the agenda.

## 3. Slides

Every method takes `bg` (`canvas sunken brand inverse accent art1`…), `mode='dark'`, `section`, `notes`, `minutes`, and `extra=[layer.at(x, y), …]` for anything placed freely on top. `art` is a layer or a function `(d, w, h)` that fills the space it gets.

| Method | For |
|---|---|
| `cover(title, sub, art, look, meta)` | look: `split` words left and art to the edge, `full` art behind, `low` art above, `type` the title is the picture |
| `statement(text, sub, art)` | the sentence to remember |
| `number('43', '%', says, sub, side)` | one figure, as large as fits |
| `chart(headline, lambda d, w, h: d.bars(…, w, h, fs=28), so=('74%', '…'), source)` | one chart and its consequence. `d.marks(cats, values, …, aspect=.5)` draws columns with the motif |
| `process(headline, steps, mark=)`, `roadmap(headline, periods, lanes, now=)` | steps and plans |
| `compare(headline, left, right)` | two sides of unequal weight; the right one is the answer |
| `table_slide(headline, cols, rows, selected=, focus=)` | up to seven rows |
| `diagram(headline, boxes, links, groups)` | systems, who pays whom |
| `product(headline, [d.phone(…), …], points)` | real screens. A whole phone shows that the product exists; its text can not be read from a chair. For anything the room must read use `d.closeup(card, list or chart, w=880, h=860, zoom=2)`, one piece of a screen, enlarged. Build the parts inside `with d.ui():`, or show a file: `d.phone(image='out/app/02 홈.png')`, `d.browser(image=…)` |
| `quote(text, who, role, photo= or face=)`, `team(headline, people)`, `image(photo, title)` | people and pictures |
| `agenda(items)`, `section(title, lead, art)` | long decks only |
| `close(title, asks, contact, art)` | what you want, from whom, by when |
| `slide(name, *layers)` | an empty stage. **Compose freely here with `.at(x, y)`**; the most memorable slides are usually these |

Safe area: 120 px at the sides, 96 at the top, nothing under 960 but the footer. **Sizes for a room:** headline 68, reading text 34, chart labels 28 or more, sources and footers 25; never under 28 for something to be read or 22 for a source. If it does not fit, cut words, not size. On a photo, words need a calm area or `scrim`.

When you place things yourself, start the content at least 70 px below the headline: y 290 under one line, 350 under two. `d.head(title, sub).at(120, 96)` sets the headline; `rect`, `oval`, `path`, `text` and their arguments are in [kit.md](kit.md), "Placing things freely".

Lists that are too long for one slide (agenda, table, process, team) continue on a second one, marked (1/2). Long headlines get smaller. Both are signs to cut.

## 4. What a director sends back

- Three equal cards in three colours. If the items are equal, use a list; if one matters, make it bigger. A colour that means nothing goes.
- Coloured strips on the edges of boxes, rows of icons, the same layout three times in a row.
- A big dark slide with a small drawing in it. Enlarge the art until it touches an edge, or take it out.
- A product talk without the product in the first third.
- A chart without a highlighted bar, or a headline that names the topic ("매출 현황") instead of the finding.
- Text pressed against the bottom of its box, a figure that touches the edge.
- All slides light, or all dark, with no change of pace. Turn the ground at the moment that matters.

## 5. Deliver

`d.save('out/deck.figcraft')` writes everything: `deck.pdf` (one page per slide in order, fonts embedded, Korean text can be selected and searched), `deck/01 ….png`, `deck-전체.jpg` (all slides on one sheet: look at this first), `deck.html` (one offline file; click, arrow keys, space), `deck-notes.pdf` and `deck-notes.txt` (slide, clock and notes), `deck.fig`, `deck.figcraft`.

- In the HTML the slides are pictures, so its text can not be selected. Send the PDF for reading.
- In FigCraft press Present; in Figma the same links play in presentation view. Notes are not part of the `.fig`: send the notes PDF with it.
- A moving opening (mp4) is possible with FigCraft's Motion commands (`figcraft-cli commands --filter motion.`); offer it, do not add it unasked.
