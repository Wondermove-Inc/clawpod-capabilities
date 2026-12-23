---
name: cadcraft
description: "Use when the user wants a floor plan, layout, site plan, wiring or piping diagram, evacuation map, cutting layout or part drawing as DWG, DXF or PDF, or has a DWG/DXF to read, fix or convert. 3D parts and assemblies belong to solidcraft."
---

# CADCraft: 2D drawings

[CADCraft](https://github.com/storytold/cadcraft) is an AutoCAD-like app with `cadcraft-cli`, the same engine without a window. New drawings go through the kit in this folder: a short Python script in millimetres and in the words of the field. The kit takes care of scale, sheet, Korean title block, layers, line weights, text and dimension sizes, room areas, tables and legends, and writes DWG, DXF, a PDF of all sheets and one PNG per sheet.

```bash
bash <this skill>/scripts/install.sh            # once; the kit also runs it when the CLI is missing. --update for the newest release
```
It prints where the programs are (`/workspace/.local/bin` in a pod); the kit finds them by itself.

## Pick the route

| The user wants | Do |
|---|---|
| A new drawing | The steps below, [references/kit.md](references/kit.md) |
| To know what a received DWG/DXF/PDF holds: areas, aisles, wrong dimensions; a cleaned copy on a proper sheet; DWG ↔ DXF ↔ PDF, PDF → DWG | `kit/cadread.py`: [references/received.md](references/received.md) |
| Something added to a received drawing | [references/received.md](references/received.md#changing-a-received-drawing) |
| A 3D part, assembly, STEP/STL | `solidcraft` |

## Making a drawing

1. **Collect the numbers.** Outside size, wall thickness, doors, equipment sizes, what must fit, who reads it (contractor, landlord, authority, visitors), paper. Take what the user gave exactly; for the rest use ordinary sizes, go on, and list them as assumptions in the answer and in 주기.
2. **Look at the nearest preview, then read its script.** They are the level to reach.

| Sample (`kit/samples/`) | Preview (`references/previews/`) | Shows |
|---|---|---|
| `office_plan.py` | `office_plan.jpg` | grid, walls, doors and windows, furniture, 면적표, 창호표 |
| `cafe.py` | `cafe.jpg` | shop interior, plan with an interior elevation, equipment and seat tables |
| `event.py` | `event.jpg` | booths, stage, rows of seats, aisles |
| `single_line.py` | `single_line.jpg` | 단선결선도 with 부하표, currents and phase balance worked out |
| `electrical_plan.py` | `electrical_plan.jpg` | two sheets: lights with switches, sockets; circuit numbers, home runs, counts, 회로표 |
| `network_cctv.py` | `network_cctv.jpg` | two sheets, colour: plan over a pale base, camera views, 계통도, rack |
| `evacuation.py` | `evacuation.jpg` | 피난안내도 for the wall, poster layout |
| `pid.py` | `pid.jpg` | P&ID: tanks, pumps, valves, instruments, 기기표 |
| `machined_part.py` | `machined_part.jpg` | part drawing: view and section, fits, GD&T, surface finish |
| `site_plan.py` | `site_plan.jpg` | site boundary, building, parking, planting, 건폐율 |
| `laser_cut.py` | `laser_cut.jpg` | nested parts at 1:1 plus a bare DXF for the machine (bent sheet metal: `sheetmetal.py`, see kit.md) |

   Symbols (over 230: offices, shops, kitchens, clinics, factories, schools, homes, electrical, fire, piping): names and sizes in [references/symbols.md](references/symbols.md), pictures in `references/previews/symbols-1.jpg` … `symbols-5.jpg`.
3. **Read [references/kit.md](references/kit.md)** for the calls, and the part of [references/drafting.md](references/drafting.md) for the field: what a professional expects to find on the sheet.
4. **Write one script and run it.** A plan is little more than its facts:

```python
import sys; sys.path.insert(0, '/abs/path/to/cadcraft/kit')
from cadkit import Drawing

d = Drawing('out/반찬가게', project='행복반찬 망원점', company='', author='')
s = d.sheet('A-101', '1층 평면도')                                  # A3 landscape
v = s.view('평면도', scalebar=True)                                 # the scale is chosen to fit
v.box(0, 0, 8000, 5000, t=200, kind='rc')                          # clear inside size; walls go outwards
v.wall((5500, 0), (5500, 5000), t=100)                             # partition, joins by itself
v.door(1500, -100, 900, open='N', hinge='W', tag='D1')             # a point on the wall; opens to the north
v.door(5500, 1000, 800, open='E', hinge='S', tag='D2')
v.put('showcase', 3000, 3200, face='S', w=1800)                    # back's middle at x, y; front looks south
v.put('sink', 8000, 3500, face='W', w=1200)
v.equip('반찬 포장기', 6600, 4950, w=900, d=600, no=1)              # anything without a symbol of its own
v.room('매장', 2500, 1500); v.room('조리실', 6500, 2000)             # name and area; the label finds a free spot
v.dims('N', [0, 5500, 8000], overall=True); v.dims('W', [0, 5000])
s.table(**v.rooms_table()); s.table(v.openings_table(), ['번호', '종류', '폭', '수량'], '창호표')
s.notes(['치수는 mm, 벽 안쪽 기준이다.', '현장 실측 후 시공한다.'])
d.save()
```

5. **Open every PNG at full size**, zoom into the crowded spots (`pdftoppm -r 300 -x … -y … -W … -H …`), and fix what a colleague would mark. `참고:` lines after saving point at texts on lines, names without a free place, furniture in walls, blocked doors, unnamed rooms; they are advice, the files are already written.
6. **Deliver** the DWG (or DXF) and the PDF, and say in plain words: scale and paper, which sizes were assumed, what has to be measured on site or confirmed by the licensed professional (one line, only where it applies). Leave 검토 and 승인 empty unless the user names someone; don't claim conformity with a code, a load rating or a test nobody did.

## Good to know

- **Let the kit lay out the sheet.** It puts tables, notes and legend where the drawing gets the largest scale, and moves a table that doesn't fit to a next sheet. Leave out `scale=`, `where=` and label positions unless the user asks for one. A half-empty sheet means too large a paper or a fixed scale.
- **Never type an area, a sum or a count**: take them from `room.area`, `rooms_table()`, `parking_table()`, `legend(count=True)`, or compute them in the script. Dimensions measure the geometry; when a value is wrong, the geometry is wrong.
- The file names 맑은 고딕 (every Korean Windows PC has it); the pod plots it with Noto Sans CJK KR. PDF text is drawn as outlines: exact look, not searchable.
- Anything the kit lacks: draw it (`line`, `poly`, `arc`, `fill`), make it a symbol (`@symbol`), or use any app command through `v.raw(…)`. `python3 <this skill>/kit/cadkit.py cmd hatch` prints a command with its parameters as the installed build has them; web pages describe newer builds.
- To let the user watch or take over on the desktop: `python3 <this skill>/kit/cadkit.py open out/파일.dwg` (sheets are the tabs at the bottom). Close it before writing the same file again.

_Made by Wondermove. CADCraft is a separate program (MIT or Apache-2.0), downloaded from its own GitHub releases; nothing of it is copied here._
