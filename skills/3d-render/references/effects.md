# Simulation and effects

An effect serves one sentence: the cloth unveils, the beads become the number, the block breaks and frees the name. If the sentence works without it, leave it out. One effect per film, and the picture afterwards has to hold for two seconds on its own.

`from effects import …`. Everything is calculated while the script is read and kept in `3d-kit/work/cache`, so the draft, the look and the final show the same thing. Change light and camera freely, but every change of the scene in the simulation starts it again.

| Wanted | Do | Time (Mac Studio) |
|---|---|---|
| Unveiling (`ten_years.py`), falling cloth, flag | `c = sheet(s, '천', w, d, at, 'silk #6E0A1E', parts=100)`; `cloth(s, c, [things], 'silk', like=1.8, settle=2, pin=…, pull=…, floor=0)`. `settle` lets it lie before the film starts. Two hands at the back hem that draw it up and away look right | 17 s for 5 s of cloth with the 70 parts of the default, about a minute with 105 |
| Falling, rolling, toppling, stacking | `rigid(s, things, still=[bowl], floor=0, like=.6)`; `sleep={thing: 1.2}` lets them come one after the other, `push={thing: (vx, vy, vz)}` | a few seconds |
| Breaking | `ps = shatter(s, block, 70, at=hit)`, then `rigid(s, ps, floor=0, like=2.5, push={p: outward speed}, sleep={p: .5 for p in ps})`: until then the block looks whole. A thing hidden inside stays out of `still`, or the pieces shoot away; push them outward from it | seconds |
| Many becoming one (`million_beads.py`) | `swarm(s, '구슬', [ball], lambda t: places)`: up to some hundred thousand copies on your own rule | seconds for some thousand |
| Waves, bending, morphing | `record(s, ob, lambda p, t: …)` moves every point of a mesh | seconds |
| A line that draws itself, a stem, a current | `draw(s, name, points, d, mat, time=(1, 3))`, comet with `back=(1.6, 3.4)`; `along(points)` moves things evenly on a way | none |
| Splash, pouring, steam | `food.py` | |

**`like`** is the size the thing should feel, in metres. A 20 cm box with `like=1.5` lets the cloth fall slowly and heavily, as on a stage; with `like=.2` everything twitches.

**Smoke and fire** are not in the kit: a good cloud needs long baking and careful light. For smoke behind a product or a burning campfire let a video model add it (`clawpod-video-studio`), or lay stock footage over a clip with transparency.

A `.blend` for somebody else needs the folder `3d-kit/work/cache` next to it: cloth and swarms play from there.

**Loops:** the rule of a `swarm` or `record` uses only `sin(2πt/length)` and whole turns. A simulation never loops: cut away from it.

**Look closely at:** cloth that shows its net (more `parts`), corners that shoot away (the held points move too fast at the start), pieces that already tremble before the hit (`sleep`), things that sink into the floor by a hair.
