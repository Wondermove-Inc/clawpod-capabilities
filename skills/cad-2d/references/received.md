# Received drawings

`kit/cadread.py` opens DWG, DXF or PDF. The original is only read; results go to new files.

```bash
R="python3 <this skill>/kit/cadread.py"
$R report 받은도면.dwg --png out/받은도면.png                       # what is in it, what is wrong with it
$R report 받은도면.dwg --at 회의실 --at 5200,3100 --off 가구,FURN    # area and clear width × depth around a room name or a point
$R report 받은도면.dwg --gaps                                       # aisles: clear distances between shapes and to the walls
$R sheet 받은도면.dwg out/창고평면도 --title "창고 평면도" --project "김포센터" --no A-101 --note "치수는 mm이다."
$R sheet floor.dxf out/사무실 --title "사무실 평면도" --room "OPEN OFFICE=업무공간" --room "MEETING=회의실"      # Korean names, areas, 면적표
$R tidy 받은도면.dwg out/정리본.dwg --units mm --font               # cleaned copy without a sheet
$R convert 받은도면.dwg out/받은도면.pdf --paper A3 --scale 100      # also dxf, png; --color; --version 2010 for older AutoCAD
$R convert 받은도면.pdf out/받은도면.dwg --scale 100 --page 2        # PDF drawn at 1/100
```

**"Tidy this drawing" usually means `sheet`**: it removes double lines, sorts what lies on layer 0 (walls, repeated shapes, texts, dimensions), brings the unit to mm, gives texts and dimensions one Korean style, and sets the drawing at a real scale on a sheet with title block. You get DWG (the objects stay editable, the sheet is a tab in it), DXF, PDF and PNG. `--scale`, `--paper`, `--portrait`, `--company`, `--author`, `--color` as needed. It always converts to mm by itself, from the unit in the file or a guess it prints; `--from inch` (cm, m) when that is wrong. Dimensions typed in feet and inches then show mm. `--room "MEETING=회의실"` puts the Korean name and the area measured between the walls where that text stood, keeps the old name small under it, and adds a 실별 면적표; `--room 회의실` only adds the area. A dimension whose text disagrees with its length stays as typed and is listed; decide with the user, or `--true-dims`.

**report** prints size and unit (and how the unit was decided), objects by kind, layers, texts, blocks, and under 확인할 점: dimensions whose typed text disagrees with the real length, corners where lines miss or run past each other, no doors or windows at all, many equal shapes without a name, double lines, how much sits on layer 0, missing pictures, fonts the reader may not have. Look at the PNG as well; put the findings into plain sentences, wrong dimensions first, with where they are. If the guessed unit is wrong: `--units cm`.

**--at** measures to the nearest closed lines and gives a swinging door's quarter circle back to the room. Turn off furniture layers with `--off`. "닫힌 벽을 찾지 못해" means a gap in the walls: measure from the texts and dimensions instead, or trace the room with `v.room(poly=…)` over an underlay. The clear width is taken at that very point; for the narrowest place of a corridor try several points.

**tidy --units** converts the sizes too when the file says its unit or you give `--from inch`; a file without a unit is only labelled. **--true-dims** shows real lengths where a typed value differs. Ask yourself first which one is right: the typed number is often the intended size and the lines are wrong, so report the difference rather than settle it silently.

## Limits to tell the user

- PDF → DWG brings the lines back, not the drawing: no layers, blocks or live dimensions, circles may come as short pieces, and texts often as shapes. The scale must be known: use the one in the title block, then check one printed dimension in the new file with `report --at`, and correct `--scale`. A scanned PDF or a photo has no lines at all; redraw it from its dimensions.
- DWG/DXF from other programs: 3D solids, special objects of add-ons and pictures by link may be missing; `읽을 때 빠진 것` lists what was left out. Old Korean fonts (whgtxt.shx and the like) show in a stand-in font here.

## Changing a received drawing

New things on top (cameras, furniture, dimensions): use it as the base of a kit view, in its own coordinates.

```python
v = s.view('CCTV 배치도')
v.underlay('out/정리본.dwg')                     # grey, as one block; window=(x0, y0, x1, y1) for a part, scale=1000 when drawn in metres
v.put('cam_dome', 3000, 6000, tag='C1')
# v.underlay('out/정리본.dwg', pale=False)       # as normal, editable objects: for a corrected or extended plan
```

Edits inside it: open, change, save under a new name with the engine. Points are `[x, y]`, objects are named by handle.

```python
import sys; sys.path.insert(0, '<this skill>/kit')
from engine import Engine
with Engine() as E:
    E('open', path='/abs/받은도면.dwg')
    for t in E('texts', contains='회의실')['texts']: print(t)                       # handle, text, at, layer
    for e in E('entities', type='Line', limit=50)['entities']: print(e['handle'], e['layer'], e['geometry'])
    E('layer.new', name='A-WALL', color='7', lineweight=.5)                        # an existing name is an error: then layer.set
    E('layer.current', name='A-WALL')
    E('line', points=[[0, 0], [5000, 0]])
    E('pline', vertices=[[0, 0], [900, 0], [900, 600], [0, 600]], closed=True)
    E('circle', center=[2000, 2000], radius=300)
    E('mtext', at=[2500, 3000], text='대회의실\\P25.0㎡', height=250, attach=5)      # attach 1–9: top left … bottom right
    E('dimlinear', p1=[0, 0], p2=[5000, 0], at=[2500, -800], rotation=0)           # rotation=90 for a vertical one; at = where the line runs
    E('properties.set', handles=['2F'], text='대회의실')                            # layer=, color=, dimStyle= … the same way
    E('move', handles=['31'], delta=[500, 0]); E('copy', handles=['31'], delta=[0, 1200]); E('rotate', handles=['31'], base=[0, 0], angle=90)
    E('erase', handles=['32'])
    E('saveas', path='/abs/out/수정본.dwg')
```

`python3 <this skill>/kit/cadkit.py cmd <word>` shows a command's parameters (trim, offset, hatch, insert, layer.set …). Render before and after (`$R report … --png …`) and compare.
