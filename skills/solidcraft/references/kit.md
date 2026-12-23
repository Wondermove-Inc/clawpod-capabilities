# The kit: every call

`from sckit import Design, rect, circle, slot, num`. Millimetres and degrees. x is the width, y goes back, z goes up; `'front'` looks from -y. Parts are modelled where they sit in the assembly.

## Design

| Call | Does |
|---|---|
| `Design(name, org, by, checked, no, rev, date, out)` | the job; these fill the 표제란 of every sheet. Files go to `out` |
| `d.param('길이', 120, '받은 기판')` | named size, spaces become `_`; stays a live formula through `+ - * /`; `num(x)` or `float(x)` gives the plain number |
| `d.part(name, material, no, finish, process, color, note=[…], qty)` | a new part; `process` is the 비고 column, `note` goes on its drawing; `bought=True` for a part someone else supplies (구매품), `reference=True` for a thing that is only there to show the fit: never on assembly sheets, in the parts list, the mass or the exports, but in photos |
| `d.material('SPP', 7.85, '#8b8f93', metallic, roughness, 'SPP (배관용 탄소강관)')` | a material the list lacks: density g/cm³, look, wording on the drawing |
| `d.cmd(id, **params)`, `d.help('word')` | any SolidCraft command; search them |

Materials: SS275 SPCC SECC SGCC STS304 SM45C SPSR400 AL6061 AL5052 GC200 C3604 C1100 · ABS PC PLA PETG TPU POM PA66 PP PMMA NBR EPDM FR4 · 자작합판 MDF 집성목. Mass always comes from the material's density.

## Shapes on a part

The first shape makes the body; later ones join it, `cut=True` removes. Coordinates may be parameters.

| Call | Notes |
|---|---|
| `box(l, w, h, at=(x, y, z), r=0, cut)` | centred on x, y, standing on z; vertical corners r |
| `cyl(d, h, at, axis='z')` | from `at` along `'x'`, `'-z'`, `[1, 0, 1]` |
| `extrude(profile, h, at, on='xy'|'xz'|'yz', holes=[…], cut, taper)` | profile: points `(x, y)` or `(x, y, corner radius)`, `rect(w, h, r, at)`, `circle(d, at)`, `slot(length, width, at, vertical)`, or a list of those. Drawn at height `at` of the third axis, thickened towards +, or towards − with a negative h |
| `revolve([(radius, height), …], at, axis)` | points with a corner radius allowed |
| `hole(points, size, depth, face='+z', kind, all, z)` | `size` 6.6 or `'M6'` with `kind` `'clear'` (default), `'tap'`, `'cbore'`, `'csk'`. Points are the two coordinates on that face: (x, y) for ±z, (x, z) for ±y, (y, z) for ±x. No depth: through the first wall; `all=True`: every wall behind it |
| `fillet(edges, r)`, `chamfer(edges, c)` | `'|z'` upright edges, `'>z'` all at the top, `'<z'`, `'>z|x'`; or points; or `lambda e: e['mid'][0] > 20` |
| `shell(t, open='+z')` | round the outer corners first |
| `text('이름', (x, y), h, depth=-.6, z=top, cut=True)` | raised or cut lettering; named in the drawing's notes |
| `add(other)`, `subtract(other, gap=.2)` | join two parts; cut one's shape out of the other |
| `repeat((dx, dy, dz), {'turn': 180, 'axis': 'x', 'about': (0, 0, 50)})` | the same part again; one row with the right 수량 |
| `do('plastic.boss', …)` | a raw command on this part |

**Sheet metal**: `p.sheet(profile, t, r, k, holes=[…])` lays the base on z = 0; `p.bend((x, y, z), height, angle=90, start, end)` bends a wall off the edge nearest that point. Pick the edge on the upper face (z = t) to bend up; `down=True` bends to the other side. For a flange that turns inwards at the top of a wall, pick the wall's inner edge; for outwards, its outer edge. Height is outside to outside. Then holes with `hole()`.

**Bought parts**: `d.screw(kind, 'M4', [(x, y, z), …], length=10, way='-z')`, point = where the head or nut seats, way = where the shank points. Kinds: socket_head_cap_screw, button_head_cap_screw, countersunk_socket_screw, pan_head_screw, hex_bolt, hex_nut, washer, set_screw, dowel_pin, bearing ('608'), wood_screw ('5'), shoulder_screw, tee_nut. Finish modelling the parts before the first screw, joint or drawing.

**Frames**: `d.member(name, '□40×40×2', length, at, 'x')` makes one length of tube or bar: `'□60×30×2'`, `'Ø31.8×2'`, `'L40×40×3'`, `'FB50×6'`. `at` is the middle of its section at the start end; `mitre=('-y', '-y')` cuts both ends at 45° and keeps the -y side long; `turn=90` swaps width and height. Drill members before `repeat()`. `d.cut_list()` draws the 절단 목록 (section, length, ends, quantity, metres and kg per section) on its own sheet.

**Casters and feet**: `d.caster(name, (x, y, underside of the plate), wheel=125, height=158, plate=(95, 65), holes=(75, 55, 9), brake=True, mass=…)`, `d.foot(name, at, height=40, base=50, thread='M10', mass=…)`. `height` is the mounting height from the maker's sheet; the floor is that much lower, and the overall height on the sheets counts from there.

**Facts**: `p.size()`, `p.bbox()`, `p.mass()` in grams, `p.holes()`, `d.weight()` of everything.

## Moving parts

`d.joint('revolute'|'slider'|'cylindrical'|'rigid'|'ball', a, b, at, axis, limits, name)` joins b to a where they stand; the first part stands still (`d.ground(part)` changes that). A closed loop (crank, linkage) needs all its joints, then only the driving one is moved: `d.motion('한 바퀴', 'joint name', [(0, 0), (60, 360)])`, `d.check_motion(study, touching=[(a, b)])` (pairs that run on each other are checked at 16 poses: only what goes deeper than at rest is reported), `d.path_of(study, part, point)` for strokes, `d.motion_gif(study)`. Compute the expected stroke or angle yourself and compare.

## Drawings

| Call | Sheet |
|---|---|
| `d.drawing(part, section='auto', views=None, paper='A3', notes=[…], title, no, tol='m', scale=(1, 2))` | one part, fully dimensioned |
| `d.explode({lid: (0, 0, 40), screws: (0, 0, 60)})` then `d.assembly(title, views=('front', 'right'), section, notes, columns, hide, only)` | exploded view, balloons, 부품표 (a long one moves to its own sheet), outside sizes |
| `d.general(title, views=('top', 'front', 'right'), section, notes, hide=[…], only=[…])` | large dimensioned views of the assembled whole or part of it: a welded frame without its casters, furniture |
| `d.cut_list(title, notes)` | 절단 목록 of all members |
| `d.flat(part)` | 전개도 with 굽힘표, and the laser DXF; also for sheet-metal parts from a received file (K 0.44 unless the file says otherwise) |
| `d.cut_dxf(part, face='z')` | 1:1 outline of a flat board or plate |
| `d.change_drawing(part, why=[…], names={2: '…'}, views=…)` | 변경 전 / 변경 후, first page of the PDF; follow it with `d.drawing(part)` for the finished part. `d.changes(part)` lists the changes first, in the order `why` follows |
| `d.save(dxf=False)` | draws all sheets: `이름_도면.pdf`, one PNG each, the `.sc`; `dxf=True` adds each sheet as a DXF picture at paper scale, for looking only; 1:1 outlines come from `d.flat` and `d.cut_dxf` |

`d.drawing` and the others return the sheet; everything you add is placed when `d.save()` runs.

- On `d.assembly` and `d.general` only the outside sizes come by themselves: add where the members, holes and levels sit with `dim()`.
- `s.views` holds `'top'`, `'front'`, `'right'`, `'bottom'`, `'section A'`, `'detail B'`, `'iso'`, or `'exploded'`.
- `v.dim(p, q, 'h'|'v', side='top', text='2×Ø{value}', tol='H7'|'±0.1'|'+0.1'|'+0.2/-0.1'|(.2, 0), ref=True)`: p and q are model points; a corner, a hole's centre, or any point level with a corner or with a round side (the floor under a wheel). `'+0.1'` alone is one-sided (+0.1/0). It replaces the automatic size between the same places.
- `v.callout(point on an edge, '두 줄\n설명')`, `v.radius(point, count)`, `v.overall('h')`, `s.note('…')`, `s.drop('R2', '45')`.
- `s.section(y=0 | x=0 | z=10, of='top')`, `s.detail('section A', point, radius, (4, 1))`. A section made after `d.drawing` gets no automatic sizes; pass it as `section={'x': 0}` instead when it should.
- `s.table(x, y, head, rows, widths, title)` and `s.text(x, y, '…')` in paper millimetres from the sheet's lower left corner (A3 is 420 × 297, the table hangs down from x, y, its title stands above; the 표제란 fills 230-410 × 10-56); call them through `s.todo.append(lambda: s.table(…))`.
- `tol`: `'f'`, `'m'`, `'c'` print the ISO 2768-1 values that apply to the part's size; any other text is printed as it is (`'±0.3 (3D 프린트)'`).

## Pictures

`d.photo('제품사진', turn=35, tilt=24, look='paper'|'warm'|'dark', explode=True, cut={'y': 0}, flip=True, hide=[part], only=[part, …], colors={'몸체': '#2f6f8f'}, size=(1600, 1067), zoom=1, frames=24)`. `turn` 0 looks from the front, + walks round to the right. `cut` opens the model at that plane; `flip` shows the underside; `frames` makes a turntable (MP4 or GIF, a few minutes for 24). Samples 24 is clean; 10 is enough for a first look.

## Files

`d.export(part=None, step=True, stl=False, mf=False)`; 3MF and STL lie on the face set with `p.print_face('-z')` (or a point on the face). `d.check(gap=.2, wall=1.2, bed=(220, 220, 250))` prints interference, screws that run through solid material or hold nothing, narrow gaps, walls that are too thin, overhang against the print face, and printed parts larger than the printer. Mark the print face after the last shape.

## When something is refused

The message is SolidCraft's own and names the parameter. Usual causes: a hole's point is not over material (give `z=` for a face further in), an edge pattern matches nothing (print `b.topology()['edges']`), a fillet larger than the neighbouring face, a shape that does not touch the part (the kit says "left a separate piece").
