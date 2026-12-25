# Spaces: shop, office, home, booth, building, floor plan, walk-through, day to night

`kit/spaces.py` (rooms, furniture, plants, light), `kit/exteriors.py` (buildings, street, garden). Unit `m`. Samples: `cafe` (interior, morning to evening), `floorplan` (drawing → furnished flat), `booth` (still for a proposal), `hq_dusk` (building at dusk), `construction`.

## Order of work
1. Plan and height first: `R = room(s, w, d, h, windows=[('left', from, sill, w, h)], open='front')`, or `wall(s, a, b, h, t, openings)` from a drawing: `s.dxf('plan.dxf', .001)` gives every line with its layer; closed outlines go to `s.plate()`. Only a photo of the plan: take a door as .9 m wide, scale the rest by it, and say so at the end.
2. `view(s, eye, to, lens=25)`: camera at 1.2-1.5 m, upright lines stay upright. Then furnish what this camera sees, the foreground most.
3. Light: `sun = daylight(s, turn=-62, up=38)`, lamps with `pendant, downlight, strip, floor_lamp, panel`. `expose(s, .5)` as the last call sets the brightness like a photographer.
4. Materials: one floor, one wall, one wood, one metal, one accent in textiles. `planks(..., pattern='herringbone')` lays single pieces, also tiles and bricks.

## Calls
| | |
|---|---|
| `sofa armchair chair(kind='wood/shell/stool/office') table(kind='rect/round/slab/frame/drum') bed shelf kitchen wardrobe basin bathtub toilet screen` | front looks to -y, `at`, `turn=` |
| `cushion rug curtain frame books vase plant(kind='rubber/olive/snake/fern/dry')` | life in the room |
| `board(s, (x, y, z), at, 'oak')` | any piece of wood, the grain follows its length: counters, slats, benches |
| `day_to_night(s, sun, [lamps], (t0, t1))` | sun sinks, sky goes blue, lamps come on, the camera opens up |
| `view(..., path=[(eye, to), ...], time=(a, b))` | walk-through on a soft line, under 0.5 m/s |
| `building(s, w, d, floors, style='fins/grid/bands/brick')`, `skyline street paving lawn hedge tree lamp_post` | rooms with ceilings and blinds behind the glass |
| `open_air(s, turn, up)`, `evening_city(s, sun, (t0, t1), lamps)` | light outside |

The user's own furniture: `s.load('chair.glb')`; a maker's file beats every imitation.

## Usual requests
- **부스 시안**: name on the header and on the wall, one big screen with the user's real message (`s.art` + `s.print(..., finish='screen')`), products on lit tables, hall dark and quiet around it.
- **평면도를 3D로**: camera from above at `up=50`, walls cut at 2.3 m with a dark top (`cap=`), furniture per room.
- **매장 전/후**: same `view()`, two renders.
- **조감도**: `open_air(clouds=.5)`, sun 10-30 degrees from the side, a park and trees behind (`skyline(density=0)`). Real neighbours: a photo or drone clip of the site with the building set into it ([footage.md](footage.md)). A made-up city of blocks looks like a game; a model on a wooden base (`construction`) never does.

## Gives cheap work away
- Even light from everywhere. One side bright, one side in shade; the sun as a patch on floor or wall.
- Lens under 20 mm, camera at 1.7 m, tilted uprights.
- Empty floors, bare tables, furniture along the walls. Chairs a little turned, cups, books, cushions, something cut off by the frame.
- An empty view through the window. `daylight()` puts soft greenery there; better is `outside(s, 'left', picture='view.jpg')` with the real view, or a street and trees (`garden=False`).
- Lamps burning at full power by day.
- At night: lamps burnt out to white; screens milky grey. Screens keep their black when the room's lamps are strong and the exposure low (`L.data.energy *= 4` for all in `s.lights`, then `expose`).
