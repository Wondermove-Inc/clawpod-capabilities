# Logos, lettering, openers, backgrounds

**Lettering.** `s.text('한복판건설', 112, 26, 'ExtraBold', mat='brass satin', letters=True)` gives solid letters, one by one, for animation. `puffy=.36` blows them up like balloons. Fonts by voice (`references/previews/fonts.jpg`): Pretendard weights `Light` … `Black`; loud `Black Han Sans`; round `Jua`, `Do Hyeon`; tech `Gugi`; classic `Gowun Batang Bold`, `Nanum Myeongjo ExtraBold`; by hand `East Sea Dokdo`, `Nanum Pen`; Latin only `Playfair Display`, `Bebas Neue`, `DM Serif Display`. They are fetched once if the computer lacks them (free, OFL); a path to the user's font file works too. Letter against ground: clearly lighter or darker, not another shade of the same colour. A dark letter needs a bright rim, a metal one something bright to reflect.

**The user's logo.** SVG: `s.svg('로고', 'logo.svg', width, depth, upright=True)` keeps its colours, or `mat=` for one material; lines and style sheets of Illustrator files come along, words are set in the nearest font (it says which). Only a PNG: `s.print(plate, 'logo.png', w=…)`, `foil gold` or `emboss` make it look built in; go on with that and mention that an SVG would allow solid letters. Never rebuild a logo by eye.

**Flat words over the picture.** `s.title('경제 한 장', (.5, .19), 13, '#FFFFFF', 'ExtraBold', time=(3.3, 7))`: place as a share of the picture from the left and from the bottom (`(.5, .9)` is at the top), size in percent of its height (letters are 0.7 of that high). Sharp, exact in colour, untouched by light and blur. Lower third: `s.title(s.art(…), …)` with a bar and two lines, `s.alpha = True`, for the editor.

| Wanted | Do |
|---|---|
| Logo reveal, 4-6 s (`logo_brass.py`) | find what the mark means and let it happen: parts slide, close, fall into place; name 0.5 s later; light runs over it; hold 1.5 s |
| Playful title, sticker, loop (`puffy_title_loop.py`) | a wave of small hops; first and last frame meet because each move repeats with the film length |
| News, YouTube, meeting opener (`news_opener.py`) | something of the subject in the first second (`bc.odometer` rolls the figure of the day), then the title; 5-7 s |
| Number count-up | `bc.odometer(s, '2,847.31', size, (0, 3), start='1,906.58')`, or flat over the picture: `s.count_up(12480, (.5, .4), form='{:,.0f}명', time=(.5, 2.5))` |
| Background for stage, slides, web (`silk_loop.py`) | `bc.silk(s, (dark, middle, light))`: slow, no edge, loops; leave the middle calm, words come on top. Two brand colours: `bc.silk(s, ('#0A1830', '#14284B', '#2B4678'), second='#FF7A1A', where='both')`. A wide LED wall: `Studio(name, '32:9')` is 3840 × 1080, `'7680x1080'` any other |

`import broadcast as bc`. Material carries the voice: brass and stone for a builder, balloon and gloss for a bakery, paper for a school, glass and light for tech.

**Loops.** `s.spin(ob, whole turns)`, `s.hover(ob, up, tilt, cycles)`, and `s.follow(ob, 'location', f)` with an `f` that repeats after the film length. Camera standing still, or `to` equal to the start. There and back (a lid that opens and closes, parts that leave and return): the move, a pause, and the same move with the opposite sign, ending 0.2 s before the film does: `s.turn(lid, (.3, 1.5), (-110, 0, 0)); s.turn(lid, (3.2, 4.4), (110, 0, 0))` in 4.6 s. Compare the first with the last picture.

**Timing.** How much of the way is done after a tenth, a quarter, half, three quarters of the time:

| ease | 10 | 25 | 50 | 75 % | for |
|---|---|---|---|---|---|
| `land` | 50 | 81 | 96 | 99 | glass, light, things that fly in |
| `heavy` | 34 | 88 | 102 | 100 | metal, stone: fast start, tiny overshoot |
| `settle` / `springy` | 47 / 95 | 113 / 117 | 99 / 106 | 100 / 97 | toys, stickers: swing past it |
| `drop` | 5 | 30 | 95 | 96 | falling, two small hops |
| `glide` | 1 | 13 | 78 | 97 | camera, slow parts: soft start, long end |
| `even` | 2 | 13 | 50 | 87 | something opening while one watches |
| `snap` | 1 | 4 | 67 | 97 | graphics |
| `windup` | -6 | -3 | 68 | 95 | something that takes a run |
| `launch` | 0 | 2 | 8 | 27 | leaving the picture |

So a lid that is to open visibly gets `even` or `glide`, not `heavy`. 0.06-0.1 s between letters. Cuts to music at 120 beats a minute: every 0.5, 1 or 2 s; 100: 0.6, 1.2.
