# The kit

`from figkit import Kit`. Everything is a function that returns a layer; nest them. One script, one `k.save(path)`.

## Rules of layout

`k.col(...)` stacks, `k.row(...)` sets side by side. Options for both: `gap`, `pad` (`20` | `(vertical, horizontal)` | `[top, right, bottom, left]`), `fill`, `stroke`, `line='bottom'` (hairline on some sides), `radius` (`'sm' 'md' 'lg' 'btn' 'full'` or px or `[tl, tr, br, bl]`), `align` (`min center max baseline`), `justify` (`min center max spaceBetween`), `shadow` (1 | 2), `wrap=8`, `w`, `h` (px, `'fill'`, `'hug'`), `to` (link), `name`.

- In a column everything fills the width; in a row, columns share the space and the rest is as wide as its content. Text over 36 characters in a row takes the remaining space. Set `w` when you want something else.
- `k.spacer()` takes what is left, `k.spacer(24)` is fixed. `k.grid(cols, ...)` makes equal cells. `k.free(w, h, layer.at(x, y), ...)` is a canvas without auto layout, for artwork, posters and slides. In app and web screens keep to rows and columns, and use `.at(x, y)` only for something that floats.
- `None` children are skipped, so optional parts can be written `k.badge('신규') if new else None`.
- `.set(w=…, h=…, name=…, to=…, fill=…)` changes a finished layer. Any FigCraft property can be passed by its own name (`rotation=8`, `opacity=.6`, `blend='multiply'`).
- Name layers for their role (`name='가격'`). Text names become the property names of the component.

## Text

`k.text('글', role, color, align=, size=, weight=, lines=, w=, height=, track=)`. Roles: `display h1 h2 h3 body strong label caption num note`. Sizes follow the platform (phone, web, slide); `size=` makes another text style. `weight`: `regular medium bold display`. `lines=1` ends in an ellipsis. `\n` breaks where you would breathe. Korean wraps by word, numbers and their unit stay together.

## Colour

Use the names wherever the colour belongs to the product: they are variables, switch with Dark and stay readable. A plain `'#A8361F'` works everywhere too and is fine for artwork that keeps its colour; it does not follow the theme. Both go into `fill`, `stroke` and a text's `color`. Names: `canvas surface sunken inverse` (grounds), `ink ink2 ink3 onInverse` (text), `line lineStrong`, and for each of `brand accent good warn bad`: the fill, `onBrand` (text on it), `brandText` (the hue made dark enough for text), `brandSoft`, `onBrandSoft`. `art1` to `art6`: sky, sun, main, deep, light, spark, for drawings. All have a Light and a Dark value; text colours are pushed to 4.5 : 1 when the theme or your brand colour is applied. Give colour a job: `brand` for the one action or the one series that matters, `good warn bad` for status only.

## Themes

| Name | Feels like | Display type | For |
|---|---|---|---|
| `butter` | sunny, round, a little funny | Jua | food, family, neighbourhood services |
| `pop` | loud, hard edges, flat colour | Black Han Sans | events, youth, games, campaigns |
| `gallery` | quiet, square, photographs first | Noto Serif KR | stays, culture, fashion, premium |
| `forest` | calm, green, soft | Gowun Batang | outdoors, wellness, environment |
| `steel` | dense, exact, orange for trouble | IBM Plex Sans KR | operations, B2B, industry |
| `night` | dark with one lime light | Gothic A1 Black | music, sport, late hours, launches |
| `civic` | plain, large, high contrast | Noto Sans KR | public services, finance, health |
| `plum` | warm, dressed up | Song Myung | gifts, beauty, ceremonies |
| `wire` | grey and one blue, handwriting | Gaegu for notes | wireframes |

All fonts are in Figma's own list. The display fonts are fetched once from Google Fonts; without a network Noto stands in and `save` says so. Make a theme your own: `Kit('civic', brand='#C8102E', accent='#0F766E', theme_changes=dict(radius=(0, 0, 0, 0), display=('Hahmlet', 'Bold', 'Noto Serif CJK KR', 'Bold')))`. `light` and `dark` are six colours in this order: canvas, surface, sunken, ink, brand, accent, written as `'FBF7F1 FFFFFF F3ECE1 2C2521 2F5D4E C4633C'` or `['#FBF7F1', '#fff', (243, 236, 225), …]`. Change `light` and leave `dark` only if nobody will see Dark; `art` is the six drawing colours; `display` is a font and a style, optionally with a stand-in pair after it; `radius` is sm, md, lg, button; `shape` is how cards separate: `line shadow flat hard`. `kit/samples/deck_pitch.py` sets a whole palette this way.

## Screens and pages

- `k.screen(name, *content, header=, footer=, tab=, bleed=, sheet=, fill=, gap=, pad=, status=, mode='dark')`: a phone screen with a real status bar and home indicator. `bleed` is a photo or colour field that runs under the status bar (then `status='#FFFFFF'` over a dark photo). `header=k.appbar(title, right=['bell', ('search', '화면 이름')], big=True)`, `footer=k.dock(button, ...)`. Short content fills the device; long content makes the frame longer.
- `k.frame(name, w, h, *content, layout='vertical' | 'horizontal' | None, fill=, pad=, gap=)`: any other artboard. `h='hug'` for web pages.
- `k.page(name)` starts a page, `k.section(title, note)` a new row with a heading.
- Links: `to='화면 이름'` on anything, `'back'`, `'https://…'`, or `{'to': '시트', 'overlay': True}`.

## Your own components

`@k.component('병원 행')` above a function that returns a layer. Call it with different data: texts, colours, icons and photos become overrides of one component; a call with another structure becomes a second variant. Use it for everything that repeats. `variants=('state',)` names keyword arguments that should appear as variant properties. `wide=False` for things as wide as their content. Name the thing and its shape ("병원 행", "처방 카드", not "병원"): in the file it becomes `제품/병원 행`, next to the kit's own `조작/버튼`, `기기와 이동/탭 바`, `내용/배지`. The component page is laid out in those groups by itself.

## Parts

| Group | Functions |
|---|---|
| Actions | `button(label, kind, size, icon, trailing, state, to, w='fill')`: kind `primary secondary outline ghost danger inverse light`, size `L M S`, state `Default Pressed Focus Disabled Loading`; `iconbutton(icon)`, `chip(label, on)`, `chips(labels, active)`, `segmented(labels, active)`, `stepper(n)`, `toggle(on)`, `check(label, on, round=True, sub=)` |
| Forms | `input(label, value, placeholder, help, state='Error', icon, suffix)`, `select(label, value, options, open=True)`, `search(placeholder, value)`, `slots([('11:30', '2개 남음'), ('12:00', '마감')], '11:30')`, `dates([('목', 14), …], active, off=[3])`, `calendar(2027, 2, (12, 15), off=[], marks={20: '마감'}, today=7)`, `steps(labels, current)` |
| Content | `heading(title, action, to)`, `listrow(title, sub, meta, icon= or photo=, badge=('인기', 'accent'), trailing='chevron' 'on' 'off' None)`, `card(...)`, `badge(text, tone)`, `avatar(name, face=3 or photo=)`, `person(name, sub)`, `rating(4.8, 312)`, `keyvals(rows, total)`, `timeline([(time, title, sub, 'done' 'now' 'next')])`, `bubble(text, me, time)`, `progress(.6, w)`, `divider()` |
| States | `empty(art, title, body, action, to)`, `skeleton(rows)`, `notice(text, tone, title)`, `toast(text)`, `dialog(title, body, buttons)`, `sheet(title, …, action=)` |
| Web | `sidebar(brand, items, active, user)`, `kpi(label, value, unit, delta, good, note, spark)`, `table(cols, rows, selected=(0, 1), focus=2, density=44, checks=True)`, `bulkbar(2, [('담당 정하기', 'user'), '삭제'])` over a table with ticked rows, `pager(1, 9)` |
| Device | `statusbar(tone)`, `homebar(tone)`, `tabs(items)`, `icon(name, size, color, solid)`: names are the files in `examples/icons/` |

## Charts

Drawn to scale from your numbers, `w` and `h` in px, `fs` the label size. `None` is a gap marked –, never zero. `bars(cats, values, highlight=4, target=(450, '목표'), series=[(name, values, colour)])`, `hbars([(label, value)], highlight=0)`, `lines(cats, [(name, values, colour, strong?)], band=(low, high, '정상'), dots=[(series, point, 'note')], ticks=[…], zero=True)`, `stacked(rows, names, colours)`, `waterfall([(name, change), …, ('남는 돈', None)])`, `donut(.72)` (72 also works), `spark(values)`. Format numbers with `fmt=lambda v: f'{v}건'`. Put what the chart proves in the heading above it and highlight that bar.

## Placing things freely

For artwork, posters and slides. `.at(x, y)` is the top left corner inside the parent, y down. Order is stacking: later is on top.

| Call | Draws |
|---|---|
| `k.free(w, h, *layers, fill=, radius=)` | a canvas for `.at()` |
| `k.rect(w, h, fill, radius)` | a rectangle |
| `k.oval(w, h, fill, stroke='ink', strokeWeight=2)` | a circle or oval; `arcStart`, `arcSweep` (degrees) and `arcInner` (0 to 1) make rings and slices |
| `k.path('M0 0L80 40Z', fill=, stroke=, weight=)` | an absolute SVG path in the parent's px; curves with C, Q, A |
| `k.text(s, role, color, size=, w=, align=, height=)` | words; give `w` when they may wrap |
| `k.photo(path, w=, h=, radius=)`, `k.object(name, size)`, `k.level(path, w, h, .7)` | pictures |

All take `opacity=`, `rotation=`, `effects=[…]` and `name=`.

## Handing over to developers

`k.handoff({'01 홈': ['시간은 1분마다 줄어든다.', '빈 목록은 09를 쓴다.'], '02 지도': '지도 SDK로 바꾼다.'})` before `save`. The notes become Dev Mode annotations and the screens are marked ready for dev in the `.figcraft`; a page 개발 전달 repeats them, because a `.fig` can not hold annotations; the colour, radius and spacing tokens are written to `name-tokens.css`. Write what the picture can not show: rules, limits, what happens at zero, where back goes, what is a stand-in.

## Pictures

- `k.photo(path, *children, h=240, w=, radius=, scrim='bottom' | 'top' | 'full', focus=(.5, .2), adjust='muted')`. Children lie on the photo; `scrim` darkens it under white text. `focus` keeps a face or product in the crop when `w` and `h` are numbers. Phone photos are turned upright and large ones scaled down.
- `python3 figkit.py photos "english subject" folder`: free photos (CC0 or public domain) with a contact sheet and a credits file. Two plain words work best ("bread bakery"). It asks StockSnap first (good, but about ten searches a day per address), then Wikimedia Commons (wide, uneven): look before you use, and plan the searches. Use one kind of light and crop throughout; `adjust` helps mixed sources sit together.
- Drawn: `object(name)`, `scene(w, h, 'cup', 'plant', back='arch')`, `landscape(w, h, kind, time)`, `pattern(w, h, kind)`, `face(n)`, `map(w, h, pins, route)`. All shown in `previews/art.jpg`.
- The ready objects are for small jobs. The picture that stands for the product should show **its** subject: for an animal hospital a dog on the scale or a vaccination stamp, not a house with a tree.
- Your own drawing is the one people remember. On a 100 x 100 grid: `k.object('이름', 200, shapes=[('r', x, y, w, h, radius, 'art3'), ('o', cx, cy, rx, ry, 'art2'), ('p', 'M…Z', 'art4'), ('l', 'M…', 'ink', 4)])` for rectangle, oval, filled path, stroked path (absolute SVG commands). `k.level(path, w, h, .7)` fills a shape to 70% (a drop, a jar, a battery). Or `k.path(d, fill=, stroke=, weight=)` and `k.oval(…)` inside `k.free(w, h, …)`.
