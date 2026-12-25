---
name: cad-3d
description: "Use when the user wants a 3D part, enclosure, bracket, sheet metal, frame or assembly designed, 3D-printed, changed from a STEP/STL file, or its manufacturing drawings. For floor plans, wiring and other pure 2D drawings use cad-2d."
---

# SolidCraft

Parametric 3D design with **SolidCraft** (`solidcraft-cli`). You write one short Python script in millimetres and workshop words; the kit in this folder builds the model, draws the Korean workshop drawings (views, sections, sizes, balloons, 부품표, 표제란), takes the product pictures and writes STEP, 3MF, STL, DXF and an editable `.sc` with named parameters.

**First use:** `bash <this skill>/scripts/install.sh` (about 170 MB once, survives restarts; `--update` for a newer release).

## Steps

1. **Settle the sizes.** Take every size the user gave. For what is missing, choose a sensible value, build with it, and say so at the end; ask first only when the part cannot be made without the answer (what it fits onto, a board's hole positions). Measured sizes go in as named parameters with a comment saying where they came from.
2. **Look at the nearest sample**: open its preview, then read its script.

| Sample (`kit/samples/`) | Preview (`references/previews/`) | What it shows |
|---|---|---|
| `case_tracker.py` 전자기기 케이스 | `case_tracker.jpg` | shell, standoffs, lid with lip, screws, board, exploded picture, 3MF |
| `bearing_block.py` 절삭 가공품 | `bearing_block.jpg` | fits (H7, h6), counterbores, taps, chamfers, chosen section |
| `sheet_box.py` 판금 함 | `sheet_box.jpg` | bends, reliefs, slots, flat pattern, 굽힘표, laser DXF |
| `frame_bench.py` 용접 작업대 | `frame_bench.jpg` | members by section name, cut list, screw holes, levelling feet, frame drawn without its top |
| `crank_tester.py` 움직이는 장치 | `crank_tester.jpg` | joints, collision check over the whole turn, stroke check, GIF |
| `display_stand.py` 합판 진열대 | `display_stand.jpg` | slotted boards, clearance as a parameter, CNC DXF |
| `snap_cover.py` 사출 덮개 | `snap_cover.jpg` | bosses, ribs, snap hooks, detail view, strain estimate |
| `print_knob.py` 교체 부품 | `print_knob.jpg` | sizes measured on the old part, D-shaft, print direction |
| `flange_spool.py` 배관 플랜지 단관 | `flange_spool.jpg` | bolt circle, section, welded assembly |
| `supplier_edit.py` 받은 STEP 고치기 | `supplier_edit.jpg` | reading a received file, exact edits, 변경 전/후 도면 |

3. **Write one script and run it** (seconds for models and drawings, 10-40 s for each picture).

```python
import sys; sys.path.insert(0, '/abs/path/to/cad-3d/kit')
from sckit import Design, rect, slot
d = Design('배터리 거치대', org='한빛정공', by='김도윤', no='HB-12', out='out')
L, T = d.param('길이', 120), d.param('두께', 12)         # stay live in the .sc: L/2 - 10 is kept as a formula
b = d.part('거치대', 'AL6061', no='HB-12-01', finish='백색 아노다이징')
b.box(L, 60, T, r=6)                                   # first shape makes the part, the next are joined, cut=True takes away
b.box(10, 60, 40, at=(-L/2 + 5, 0, T))
b.hole([(L/2 - 12, y) for y in (-20, 20)], 'M6', kind='cbore')
b.extrude(slot(24, 6.5, (0, 0)), T, cut=True)
d.check()                                              # interference, screws without a hole, thin walls, overhang: prints, never stops
s = d.drawing(b, notes=['지시 없는 모서리는 C0.3으로 제거한다.'])
d.save(); d.export(); d.photo('제품사진')
```

   All calls, materials and screw sizes: [references/kit.md](references/kit.md). What to choose for walls, clearances, fits, bends and prints: [references/design-rules.md](references/design-rules.md).
4. **Look at every sheet** (`…_도면1_….png`) at full size, and zoom in where it is crowded. The kit finds the views, sizes, hole counts and a place for each word by itself; your work is what only a person knows: the functional tolerance, the section that explains the part, a wrong or needless size.
   - add: `s.views['front'].dim(p, q, tol='H7')`, `.callout(p, 'text')`, `s.section(x=0)`, `s.detail('top', p, 8, (4, 1))`, `s.note('…')`
   - take out: `s.drop('45', 'R2')`; choose: `d.drawing(b, views=['top', 'front'], section={'y': 12}, paper='A2')`
5. **Read what was printed.** Lines starting with `·` are advice about the drawing or the model; fix what is true and go on.

## A file the user received

`d = Design.open('받은파일.step', material='SS275')` reads STEP, IGES, STL, 3MF, OBJ, FreeCAD, Rhino, Creo and `.sc`; `d.describe()` prints in Korean what it is: size, holes, thinnest wall, mass. Tell the user that first. Then change `d.parts[0]` with the same calls (a larger `hole()` at the same place bores the old one out) and show it with `d.change_drawing(part, why=[…])`: before and after side by side, numbered and listed with size and place, new material in green; add `d.drawing(part)` and both go into one PDF. With several bodies in the file, pick the one to change from `d.parts`; the others stay as they are. The user's file is never overwritten.

SolidWorks, Inventor, Fusion and CATIA files need a STEP export from the sender. A mesh (STL, 3MF) has no unit (mm is assumed: check the overall size) and no true circles: measure from it and rebuild the part, or say that sizes are approximate.

## Deliver

- Leave out what is not yours to make: `d.part(…, reference=True)` for the user's own device, `hide=[…]` / `only=[…]` on a sheet or photo.
- The PDF of all sheets, STEP for the maker, DXF for sheet and board parts, 3MF for printing (already lying on its print face), the `.sc`, one or two pictures.
- In the message: what it is in one line, the sizes you assumed, what to check on site or against the mating part, and what was not looked at. No load ratings, pressure classes or standards the user did not give or you did not verify. Structural frames, lifting gear and pressure parts: say in one line that a qualified engineer has to confirm the strength.
- To let the user watch or edit: `bash scripts/install.sh --app` once, then `/workspace/application/solidcraft/solidcraft out/이름.sc` on the desktop. They can change the named parameters there; callouts such as 4×Ø3.4 are words, so after a change in size run the script again for a fresh drawing.

- An advertising picture, a turntable or an exploded film of the part: `3d-render`, from the STEP file.

## Beyond the kit

Every SolidCraft command works inside the same script: `d.cmd('solid.loft', …)`, `b.do('plastic.boss', …)`; `d.help('loft')` prints matching commands with their parameters. The installed build is the reference, not the web pages. Before freeform shapes, sheet-metal specials or mechanisms with closed loops, read SolidCraft's own guides: `solidcraft-cli skill` lists them, `solidcraft-cli skill solidcraft-modeling reference.md` prints one.

_Made by Wondermove. SolidCraft is MIT or Apache-2.0 software by its contributors and is downloaded, not bundled: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)._
