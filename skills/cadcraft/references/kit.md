# The kit

`from cadkit import Drawing`. Millimetres, x right, y up, compass words for directions (N is up on the sheet). Sizes called *paper* are mm on the print and stay the same at every scale.

## Drawing, sheets, views

```python
d = Drawing('out/name', project='', client='', company='', contact='', designer='', author='', checker='', approver='',
            date=None, revisions=[('0', '2026-12-24', '최초 작성')], paper='A3', field='arch', plot='mono', general=None)
```
`field='arch'`: buildings, layouts, wiring, site; 1/100, dots. `field='mech'`: parts and cutting; 1:2, arrows, two decimals, title block at the bottom with 투상법 and the `general` notes. `plot='color'` prints the layers in colour, `'mono'` in black and grey.

`s = d.sheet('A-101', '1층 평면도', paper='A3', portrait=False, block=None, extra={'재질': 'SS275'})`: number, title. `block`: `'strip'` (right edge, usual for A3 and larger), `'band'` (bottom; A4, portrait, parts), `'poster'` (public notice: big title, `subtitle=`, `accent='#067647'`, `extra` as the foot line). `extra` adds title cells. A1/A2 enlarge texts and title block.

`v = s.view('평면도', scale=None, north=None, scalebar=False, below=False, box=None)`. `scale=None` takes the largest scale that fits of 1/10, 20, 25, 30, 40, 50, 60, 100, 150, 200, 250, 300 …; `scale=50` fixes 1/50, any number is allowed; `scale='NTS'` is for diagrams, drawn in paper mm (about 330 × 250 is free on A3 landscape with a strip) and then grown or shrunk (0.6–1.5) to fill its place; when its text would print below 2 mm, a table moves to the next sheet first. Views flow left to right; `below=True` starts a row; `box=(x0, y0, x1, y1)` in 0..1 places one by hand. `north=` degrees the arrow turns counter-clockwise.

`d.save()` writes everything and prints advice. `d.cut_file(v)`: bare 1:1 DXF of the layers CUT, ENGRAVE, BEND.

On the sheet: `s.table(rows, header, title, widths=None, align='LCR', total=False)`, `s.notes([...], title='주기')`, `s.legend(count=False, extra=[('tree', '교목')], columns=1)` built from the symbols and the named lines used. The kit tries them in the title strip, beside and under the drawing and keeps what gives the largest drawing; `where='strip'|'side'|'bottom'` fixes one. What doesn't fit goes to a next sheet by itself. `s.on_paper.text(x, y, …)` writes anywhere in paper mm.

## Drawing by hand

| Call | |
|---|---|
| `v.line((0,0), (100,0), (100,50), layer=, closed=, color=, lw=, ltype=, fill=, legend='급수관')` | a point `(x, y, bulge)` starts an arc, bulge = tan(angle/4); `legend` names the line in the legend |
| `v.poly(points)`, `v.rect(x, y, w, h, r=0)`, `v.circle(x, y, r)`, `v.arc(x, y, r, a0, a1)`, `v.ellipse`, `v.curve(points)` | same options |
| `v.fill(outline, hole, …, color=, pattern='SOLID', size=1)` | ANSI31 (section lining), AR-CONC, AR-SAND, EARTH, GRASS, BRICK, SQUARE, DOTS |
| `v.text(x, y, s, h=2.5, a='MC', rot=0, bold=False, mask=False, width=None)` | h on paper; anchor T/M/B + L/C/R; `mask` blanks what is behind; `v.label` = masked text |
| `with v.shift(dx, dy):` | moved origin: repeated units, a second projection in line with the first |
| `with v.ghost():` | pale base plan under wiring, fire or piping |
| `v.underlay('받은도면.dwg', window=None, scale=1, pale=True)` | a received drawing as the base: `pale=True` grey under new work, `pale=False` its own objects, editable, dimensions and texts in the kit's style |
| `v.image('사진.png', x, y, w)` | picture, linked: deliver the file too |
| `v.raw(lambda E, U, at: E('table', at=at(0, 0), rows=3, cols=3))` | any command of the app; U = model mm per paper mm |

Layers (short name → in the file): wall partition door glass grid floor furn equip sanitary above zone · power light wire panel comm cable cctv · fire exit route · pipe pipe2 valve vessel inst signal · part detail hatch hidden center · property building road parking plant · thin mid thick text dim fill · CUT ENGRAVE BEND. `d.new_layer('덕트', color=4, lw=.35, plot_color='#0b5cad')` adds yours.

## Dimensions and notes

- `v.dims('N', [0, 3000, 7200], overall=True, at=None, text=None)`: chain outside the drawing; N/S take x values, W/E y values. The next call on the same side goes further out. `at=` starts from another x or y.
- `v.dim(p1, p2, off=8, text=None, rot=None)`: one dimension; `off` in paper mm, positive to the left of p1→p2, 0 on the line itself; `rot=0` horizontal, `90` vertical. `text='<> ±0.05'`, `'%%c<> H7'`: `<>` is the measured value, so keep it.
- `v.dia(x, y, r, ang, '4×<>')`, `v.rad(…)`, `v.angle(x, y, a0, a1, r=12)`.
- `v.leader(x, y, '방수 석고보드 2겹', to=(8, 8), dot=False)`, `v.callout(x, y, 3)` (part balloon, finds its own place), `v.level(x, y, 'FL+2,400')`, `v.section_mark(p1, p2, 'A', look='N')`, `v.elev_mark(x, y, face='N', name='A')`.

## Buildings

- `v.wall((x, y), …, t=100, kind='dry', closed=False, just='center')`; kinds: `rc` 콘크리트, `block` 조적, `dry` 경량 칸막이, `glass`, `new` 신설, `demolish` 철거. Corners and T-joints clean themselves. `just='in'|'out'` for closed lines. `v.box(x, y, w, h, t=200, kind='rc')`: four walls around a clear space. `v.column(x, y, 500, 500, round=False)`.
- `v.door(x, y, w=900, kind='swing', open='S', hinge='W', tag='D1')`: x, y = middle of the opening, on the wall. kinds: swing double slide double_slide auto folding shutter pass. `v.window(x, y, w=1800, kind='slide'|'fix', tag='W1')`, `v.opening(x, y, w)`.
- `r = v.room('회의실', x, y, no=None, note='', poly=None, at=None, show_area=True)`: the space around the point; `r.area` ㎡ inside the walls, `r.w`, `r.d`, `r.box`. The name looks for a place free of furniture, door swings and numbers, smaller if it must; `at=` only says where to look first. No wall between two uses: `v.divide(p1, p2)` first, else the space counts once. `v.tint(r, '#e3f3ea')`.
- `v.grid({'X1': 0, …}, {'Y1': 0, …}, sides='NW')`: column lines, bubbles, chains. Give your own finer `dims` before it: they sit nearer.
- `v.stair(x, y, w=1200, n=10, tread=280, to='N', up=True)`, `v.parking(x, y, n, kind='확장형', face='S', start=1, car=(2,))` (일반형 확장형 장애인 경형 평행 이륜 in the sizes of 주차장법 시행규칙 제3조; other: `size=(w, d)`). x, y = a back corner of the first bay; the row runs east for face S, west for N, north for E, south for W: `v.parking(0, 5000, 8, face='S')` fills x 0–20800, y 0–5000 (확장형 5200 deep).
- Tables: `s.table(**v.rooms_table(pyeong=False))`, `s.table(**v.parking_table())`, `v.openings_table()`.

`v.put(name, x, y, face='S', tag=None, tag_at='N', mirror=False, size=1, rot=None, **sizes)` places a symbol; names in [symbols.md](symbols.md). Wall things (desk, sofa, sink, toilet, rack, car …) sit with the **middle of their back** at x, y and look towards `face`; tables, chairs, plants and signs are centred. The red crosses in `previews/symbols-*.jpg` mark the point. Sizes by keyword: `w`, `d`, `n` (seats), e.g. `v.put('meeting_table', x, y, w=3600, d=1200, n=12)`. Signs (electrical, network, fire, valves) keep their printed size.

`v.equip('레이저 가공기', x, y, w=2400, d=1500, face='W', no=3, size=True, round=False)`: any equipment without a symbol: a body with its front marked, name and size inside (beside it when small), balloon number.

Your own symbol:
```python
from symbols import symbol
@symbol('rower', '로잉머신', layer='equip')          # paper=True for a sign in paper mm, origin='center' to centre it
def _(c, w=600, d=2400):
    c.rect(-w/2, -d, w, d, 60); c.line((0, -200), (0, -d + 200))
v.put('rower', 3000, 5000, face='S')
```

## Wiring, network, fire

- `v.wire(p1, p2, …, layer='wire', curve=False, ltype=None, legend='HFIX 2.5sq', label='UTP')`: a point may be a placed symbol, `lamp = v.put('light', …); v.wire(switch, lamp, curve=True, ltype='DASHED')`, the line then stops at its edge.
- `v.home_run(lamp, to='W', name='L-1', ticks=3)` or `v.home_run(x, y, 'W', 'L-1')`: arrow to the panel with the circuit number. The number stands there once; a `tag='L-1'` on that same symbol is left out. Sockets, switches, wall lights, LAN sockets and panels stand on the wall point you give, `face` looking into the room; `v.put('switch', x, y, face='E', n=2, mark='a,b')`.
- `v.panel_diagram(feeders, main='MCCB 4P 100AF/100AT', source='…', name='LP-1', system='3Φ4W 380/220V', incoming=('sld_wh',))` in an NTS view: 단선결선도 of a board. feeders: `dict(no=1, load='전등', breaker='ELB 2P 30AF/20AT', cable='HFIX 2.5sq', kva=1.8, kind='sld_elb'|'sld_mccb', then=['sld_mc', 'sld_thr'], end='sld_out'|'sld_motor'|None)`. Long boards go on several buses, as many as print largest; above about 28 feeders use two sheets. Other one-line diagrams: put `sld_*` symbols under each other; each is 10 high (sld_tr 11), top at y.
- Loads: `from electric import load_table, current, ampacity, drop`. `t = load_table([dict(no=1, load='가공기', kw=18.5, pf=.85, phase='RST', at=75, breaker='ELB 3P 100AF/75AT', sq=25, cable='F-CV 4C×25sq', m=40), …], circuits=1, ambient=30)` works out current, kVA per phase, permissible current and voltage drop (from the length `m`; `t['amp']` is the current of the fullest phase, which sizes the feeder), gives `t['rows']`, `t['header']` for `s.table` and `t['feeders']` for `panel_diagram`, and names every circuit where load current ≤ breaker ≤ cable (KEC 212.4.1) or the voltage drop limit doesn't hold. Sizes and limits: [drafting.md](drafting.md#electrical-sizes).
- `v.camera(x, y, look, angle=90, reach=10000, tag='C1')`: look N E S W or degrees; draws and returns (㎡) what it sees up to the walls.
- `v.rack(0, 0, [(24, 1, '패치패널'), (22, 2, 'NVR')], u=24, name='RACK-1')`: (top unit, height, text).
- `v.route(p1, p2, …)`: evacuation route with arrows.

## Piping

In an NTS view: `v.pipe(p1, p2, …, items=[(12, 'valve_gate', 'HV-101'), (.5, 'valve_check', None)], label='50A-STS-CW-101', legend='급수', layer='pipe'|'pipe2', arrow=True)`: position in mm from the start (or 0..1); the line stops at each symbol; keep items off the corners. Vessels: `v.put('tank', x, y, w=30, d=40)`, `pump` (suction at x-5, y; discharge at x+6.5, y+3.4). `v.tapping(x, y, to=(x2, y2), 'PT', 101, panel=False)`: instrument bubble. Signals: `v.wire(…, layer='signal')`.

## Machined parts and cutting

- `v.hole(x, y, d, cbore=None, thread=None)`, `v.bolt_circle(x, y, pcd, n, d, start=90)`, `v.thread(p1, p2, 12)` (side view), `v.axis(p1, p2)`, `v.cross(x, y, r)`, `v.section(outline, hole)` lining, outlines on `layer='part'`, hidden edges on `layer='hidden'`.
- `v.finish(x, y, 'Ra 1.6', rot=0)`, `v.gdt(x, y, '위치도', .1, 'AB', to=(12, 8), dia=True)` (위치도 동심도 대칭도 평행도 직각도 경사도 원통도 평면도 진원도 진직도 흔들림), `v.datum(x, y, 'A', to='S')`.
- `info = v.nest([(name, outline, count, holes, texts)], (900, 600), gap=5, margin=10)`: sets parts in rows on sheets, returns `sheets`, `cut_m`, `pierces`, `use`, `placed`.

**Bent sheet metal**: `from sheetmetal import Bent`; `b = Bent([40, 600, 100], width=1200, t=1.5, r=1.5, k=.44, turn=(-90, 90))`: outside sizes along the section and the bends between them, + up, − down, any angle. `b.flat` is the flat length, `b.lines` the bend line positions, `b.y(1, 550)` the place on the flat of a point 550 mm from the corner where flange 1 begins (for cut-outs drawn with `v.rect(…, layer='CUT')`). `b.pattern(v, holes=[(flange, x, y, dia)], corner=10)` draws the flat with CUT and BEND layers, `b.profile(v2)` the side view with outside sizes, `s.table(**b.table())` the sums; `d.cut_file(v)` writes the machine file with both layers. Inside radius and K are the shop's: say they are assumed.
