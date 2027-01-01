# The kit by subject

To look things up; SKILL.md, the family page and one sample are enough to begin.

`api('name')` in the live session prints the full signature and text of a call. Sizes in the studio's unit, x to the right, y away from the camera, z up; the front of a thing looks to -y. `at` is the middle of its foot. Colours `'#RRGGBB'`.

**Studio.** `s = Studio(name, '1:1'|'4:5'|'9:16'|'16:9'|'32:9'|'1920x600'|(w, h), seconds=0, fps=30, unit='mm'|'cm'|'m', out='out')`. For things not of our size `unit=.01`: one unit is as large as 1 cm on a table (cell, planet, city). `s.scene`, `s.u` (one unit in Blender metres).

**Forms** (each returns a normal Blender object)
`s.box(name, w, d, h, at, r=corner, edge=rim, mat=)` · `s.cyl(name, d, h, at)` · `s.ball(name, d, at)` · `s.lathe(name, [(radius, z), (radius, z, rounding), …], at, mat, wall=, smooth=)` · `s.fill(vessel, level, 'water')` · `s.plate(name, outline, h, holes=[…])` with `rrect(w, h, r)`, `circle(d)` or points `(x, y, rounding)` · `s.loft(name, [(z, w, d, n), …])`, n 2 oval … 8 square · `s.tube(name, points, d, flat=(w, t))` · `s.mesh(name, points, faces)` · `s.svg(name, file, width, depth)` · `s.soft(ob)` subdivision

**Change and arrange**
`s.cut(ob, tool, edge=)` `s.fuse` `s.common` · how it is held: `s.rest([tray, cup])` `s.hang(lamp, cord=40)` `s.mount(picture)` `s.floats(bottle)`, checked by `facts()` · `s.put(ob, at=, turn=degrees or (x, y, z), scale=)` · `s.copy(ob, at, turn)` · `s.ring(ob, n, radius)` · `s.group(name, a, b, at=pivot)` · `s.remove(ob)` · `s.size(ob)` `s.bounds(ob)`

**From files, to files**
`s.load(path, unit=, height=, at=, up=)` 3MF, GLB, STL, OBJ, PLY, FBX, USD, .blend; prints unit, size and parts; `at=None` keeps the places of the file; `{o.name: o for o in s.parts(g)}` are its parts · `s.dxf(path, scale)` gives lines `(layer, points, closed)` · `s.export(thing, 'x.glb'|'x.usdz'|'x.stl')` · `s.save()`

**Materials** by words wherever `mat=` stands, and `s.paint(ob, words, Roughness=.3)`; how they look: `previews/materials.jpg`

| | |
|---|---|
| plastic | `plastic matt`, `plastic gloss`, `plastic soft` + colour, `rubber`, `silicone` |
| metal | `aluminium`, `steel`, `chrome`, `gold`, `rosegold`, `copper`, `brass`, `silver`, `titanium`, `black metal`, each `polished`, `satin`, `brushed` (`across`), `spun`, `cast`, `hammered`; with a colour = anodised; `powder coat #…` (`gloss`, `coarse`); `carpaint #…` |
| see-through | `glass` (`amber`, `green`, `blue`, `smoke`, `frosted`), `water`, `juice #… depth 40`, `ice` |
| wood | `oak`, `walnut`, `ash`, `birch`, `cherry`, `ebony`, `lacquered`; grain along x |
| mineral | `marble` (`black`), `travertine`, `terrazzo`, `granite`, `slate`, `limestone`, `concrete`, `plaster` (`rough`), `ceramic` (`matt`, `speckled`) |
| soft | `paper`, `kraft`, `cardboard`, `linen`, `cotton`, `knit`, `twill`, `velvet`, `silk`, `felt`, `leather`, `clay`, `wax`, `snow` |
| light, graphics | `glow #… x4` shines, `flat #…` no light and shade, `backdrop #…` studio paper |

Own node trees: `from nodes import Nodes, shader`; `n = Nodes(mat.node_tree); n.put(shader(mat), 'Base Color', n.mix(.5, '#fff', '#f00'))`.

**Print, words**
`a = s.art(name, w, h, ground)`, origin left top, y down: `.text(words, x, baseline, size, colour, font, align)` `.rect(x, y, w, h, colour, r)` `.circle(x, y, d, colour, hole)` `.line` `.poly` `.image(file, x, y, w)` `.svg(file, x, y, w)` · `s.print(ob, a or file, at=, w=, side=, wrap='flat'|'round', finish='matt'|'gloss'|'sticker'|'metal'|'foil gold'|'emboss'|'screen')` · `s.text(words, size, depth, font, letters=True, puffy=)` · `s.title(words, place, size %, colour, font, time=(a, b), enter='rise'|'fade'|'wipe'|'cut')` · `s.count_up(12480, place, size %, time=, form='{:,.0f}명')`

**Set and light**, measured on the subject; the stages side by side: `previews/stages.jpg`
`s.stage(kind, thing, color=, side='left'|'right', floor=mat, wall=mat, on=table)`: `shop` exact white · `soft` calm, one large light · `dark` bright edges, with `color=` a deep colour that comes out as given · `colour` strong ground, clear sun · `daylight` sun with leaf shadows · `evening` lamp against blue · `outdoors`. Seen from above (maps, isometric rooms) `soft` and `shop` need `power=.6` to `.8`.
Lights by name, `s.lights['key'].data.energy *= .8`: `shop` key, top, strip · `soft` key, top, rim · `dark` edge, edge 2, top, key, front, glow · `colour` sun, key, strip · `daylight` sun, window · `evening` lamp, window, wall lamp · `outdoors` sun. `s.meter(at)` measures the light at a place (1 = a white card comes out white), `s.level(1)` sets all lights so that the front of the thing gets just that.
Own set: `s.subject(thing)`, then `s.softbox(name, turn, up, dist, (w, h), power, colour, fade='down'|'strip'|'round')`, `s.sun(turn, up)`, `s.spot(name, at, aim)`, `s.light_wall(color, power, side=)` a glowing wall far behind for liquid and polish to mirror, `s.softbox(…, only=thing)` a light for that alone, `s.gobo('leaves'|'palm'|'window'|'blinds')`, `s.flag(turn)`, `s.world(colour, power)`, `s.hdri('studio'|'interior'|'city'|'forest'|'sunset'|…|file)`, `s.sky(turn, up)`, `s.sweep(colour)`, `s.floor(mat)`, `s.wall(mat, behind)`, `s.shadow_only('#FFFFFF')`. turn 0 = from the camera, 90 = right, 180 = behind; power 1 = white comes out white.
`s.tone('true'|'film'|'soft'|'plain', exposure=, balance=kelvin)` · `s.finish(bloom=, vignette=, grain=)`

**Real things and real wear** (Poly Haven, CC0, fetched when first used)
`from real import find`: `find('moss rock', 'models'|'textures'|'hdris')` prints names · `s.scan('fern_02', at, turn, high=, wide=, part=0)` a scanned thing at its true size · `s.recolour(thing, hue=-5, saturation=1.1, value=1.5, soft=.2)` another shade of it · `s.strew('namaqualand_stones_01', 40, spread=(300, 200), clear=60, high=(10, 40))` many of it · `mat='ph:mossy_rock 300 wet #6E6A62'` a photographed surface, one picture 300 wide · `s.hdri('ph:mossy_forest', power, turn)`
`s.wear(thing, .25 new … .5 used … 1 old, dust=, prints=, scratches=, edges=)` after the materials are right · `s.motes()` dust in the light · `s.rain(400, slant=8)` · `s.haze(.2)` air; it eats the blacks quickly, compare

**Camera moves by name**: laid one after the other, each framed by what fills the picture
`s.shot('dolly in', thing, seconds, turn=, up=, lens=, fill=, much=, way=1|-1, detail=, hand=)`: `static` `dolly in` `dolly out` `arc` `orbit` `truck` `boom` `crane` `crane down` `top` `reveal` (from `detail` to the whole) `into` `dolly zoom` `rack focus` (`to=`) `pan` `pass`, in Korean too (`'크레인 다운'`). The numbers describe the picture the move arrives at.
`T = s.takes('dolly in', thing, 2.5, turn=10)` draws the shot from six places on one sheet (first, middle, last picture of each; under a minute); look at it, then `s.shot(**T[3])`. In the finished script `s.shot(**s.takes(…, draw=False)[3])`.
`s.run('음료', thing, [detail, detail])` a whole film in the shots of its kind, stretched to its length: 제품 음료 음식 뷰티 가전 로고 기계 설비 실내 외관 자동차 과학 데이터 캐릭터; `runs('음료')` (`from moves import runs`) gives the list to change.
`s.oner([(0, dict(thing=logo, fill=1.2, turn=-30)), (2.5, dict(thing=dial, up=30)), (5, dict(thing=speaker, fill=.7))])` one take through several pictures.
A print is read within 30 degrees of the front: keep `turn` and half of an arc's `much` inside that where the name matters.

**Together with Unreal** ([workflow.md](workflow.md#together-with-unreal-unreal)): `s.camera_in('camera.json', at, turn)` · `s.place_in('place.hdr', turn)` · `s.camera_out('camera.json')`

**Camera, by hand**
`s.camera(thing or [things], lens=85, turn=, up=, fill=.7, place=(.5, .5), fstop=11, focus=, flat=False)`; film: once per shot with `time=(from, to)`, the move as `to={'turn': 30, 'fill': .8}`, `ease=`. A list of points or an invisible `s.mesh(name, points, [])` frames an area.

**Movement**, times in seconds; moves on one thing add up; the scene as built is where it rests
`s.move(ob, (a, b), by= or frm=, ease=)` · `s.turn(ob, (a, b), degrees or frm=)` · `s.grow` · `s.drop(ob, (a, b), height, squash=)` · `s.spin(ob, turns)` · `s.hover(ob, up, tilt, cycles)` · `s.show(ob, on, off)` · `s.jump(ob, t, by=, deg=)` on a cut · `s.one_by_one(things, start, step, length, s.move, frm=…)` · `s.light_move(name, (a, b), turn=(from, to), power=(1, .3))` · `s.key(owner, 'property', [(t, value), (t, value, ease)])` · `s.follow(ob, 'location', f)` with your `f(t)` in metres
ease: `glide` `even` `land` `launch` `snap` `windup` `heavy` `settle` `springy` `drop` `line` `cut`

**Render**
In a script the last line is `s.render()`; `blender -b --factory-startup -P scene.py -- draft|play|final [at=1.5,3] [samples=128] [size=50] [engine=eevee] [as=mp4,webm] [sound=music.mp3] [keep] [new]`; `size=` below 100 draws smaller and delivers in full size. `s.strip('film.mp4', at=[1, 2])` a finished film as a sheet. `s.alpha = True` transparent.
