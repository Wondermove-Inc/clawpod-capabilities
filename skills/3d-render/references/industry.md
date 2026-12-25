# Industry: line, logistics, robot, plant, farm, construction

`kit/industry.py`; farms `kit/farm.py`; buildings and sites `kit/exteriors.py`; lorries `kit/vehicles.py`; words `kit/callouts.py`. Unit `m`. Samples: `robot_cell` (real hall), `warehouse` (soft isometric loop for a website), `smart_farm` (greenhouse, water arrives), `construction` (a building goes up on a model base).

## Which picture
| The user wants | Take |
|---|---|
| 설비·공장 소개, 믿음 | `hall()`, eye height, 28-35 mm lens, one machine that works |
| 흐름·시스템 설명 | the real place in three shots: whole, along the line, close (`smart_farm`); or isometric: `turn=38, up=33, flat=True`, white and one colour |
| 원리 | cut open: [technical.md](technical.md) |
| 시공 순서·공정표 | step after step, name and month as `caption()` |
| 안전 교육 | the right way, then the wrong one from the same camera; `floor_line()`, `arrow()`, one sentence a scene, no accident shown |

## Calls
| | |
|---|---|
| `Robot(s, at, color=, brand=)` | `.pick_place([(thing, top where it waits, top where it goes, yaw)], start, every)`, `.go([(sec, (x, y, z), yaw)])`, `.pose((x, y, z))`; reach 2.2 m |
| `conveyor(s, length, width, height, kind='roller'/'belt', speed=)` | rollers turn at that speed |
| `stream(s, make, path, gap, speed)` | goods without end. No jump in a loop: seconds × speed = whole number of gaps |
| `ride(s, thing, [(sec, (x, y, z)), ...])` | one thing by the clock; same place twice = it waits |
| `carton pallet rack amr cabinet fence floor_line` | thousands are fine |
| `pump tank flange pipe(s, points, d)` | proper bends |
| `flow_line(s, points, d * 1.1, color, inside=d, fill=(1, 3))` | what runs in the pipe: arrives between these seconds, flows on; branches start when the main line has passed them |
| `greenhouse(s, w, length, open='front left')`, `gutter(s, length, at, crop_='strawberry')`, `soil_bed drip fan` | `crop(s, kind)`: lettuce, red lettuce, strawberry, tomato |
| `building(...)['floors']` | every storey as `frame` and `skin`; `crane`, `scaffold` |

**Numbers:** what the user gives. Otherwise .3-.8 m/s on belts, 1.2 m/s for an AMR, 2-4 s a pick; go on and call the picture 개념도 at the end.

## Rich, not a toy
- **Real ground**: concrete, soil, wet floor; never one flat colour to the horizon.
- **One material to touch**: steel, film, cardboard with tape, leaves. Everything in smooth plastic is a toy.
- **Things of human size** the eye knows: door, cabinet, trolley, cups, a valve. Pipes as thin as they are (30-90 mm).
- **Air**: sun from the side, haze or a milky film behind, so that the subject stands out.
- **A close shot** in every film: the grip, the drop, the label.
- A robot must touch: pick and place points lie on the *top* of the goods; look at that second.
- Boxes begin and end behind a wall, in a lorry, in a machine; sizes and angles differ.
- One brand colour. No people, no dummies; photographed ones through `clawpod-image-studio`.
