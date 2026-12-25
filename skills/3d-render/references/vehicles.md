# Vehicles and mobility: drone, car, lorry, ship

`kit/vehicles.py`, unit `m`. Samples: `drone_reveal` (dark studio, take-off, data card), `container_ship` (sea, wake, two shots). Cars and lorries drive in `hq_dusk` and stand in `warehouse`.

**The user's own vehicle needs the maker's file.** `s.load('model.glb', height=1.6)`; split wheels from the body so that they can turn. `car()` and `truck()` belong to nobody: right for streets, sites, maps and flows; they are not good enough as the hero of a car film, and saying so early saves the user a round. For a hero car without a file, a picture or video model (`clawpod-image-studio`, `higgsfield`) does better.

## Calls
| | |
|---|---|
| `car(s, paint='car #7A1F2B')`, `truck(s, logo='한빛물류', door=True)`, `wheel()` | front to -x |
| `drive(s, thing, [(sec, (x, y, 0)), ...])` | turns into the road, wheels roll with the way |
| `drone(s, color=, accent=, size=)` | `d['props']` names of the propellers, `d['gimbal']` the camera; the sample shows take-off and hover |
| `ship(s, L=190, logo=)`, `container()`, `sea(s, size, wind=, swell=)`, `wake(s, L, B, (0, 0, .55))` | waterline at z = 0, bow to -x |

## How it moves
- Weight is in the timing. A drone leans before it goes and overshoots a little (`ease='settle'`); a ship of 190 m takes a breath for every metre: 8 m/s, a roll under one degree.
- Road and water run past, the vehicle stays in the same place of the picture: camera `path` along with it, a touch slower.
- Propellers and wheels must not seem to stand still or run backwards: turns a frame × number of blades must stay away from a whole number (0.41 for two blades works).
- Path on a map or globe: [data.md](data.md).

## Light
Studio: `s.stage('dark', ...)`, then long strips: `s.softbox(..., size=(.25, 2.2), fade='strip')`; a strip that travels (`s.light_move`) draws the form better than any camera move. Outside: sun at 10-20 degrees from the side or half from behind.

## Gives cheap work away
- Black holes for windows: something bright must mirror in them.
- Vehicles that slide without turning wheels, or float: contact shadow, tyres 5 mm into the road.
- Sea without scale: waves as high as the ship. Keep `swell` under 1 for big ships, foam only where something breaks.
- Toy colours on every container; real yards are half brown, blue and grey.
