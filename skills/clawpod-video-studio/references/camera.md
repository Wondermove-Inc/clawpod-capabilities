# The camera

Placement first, then at most one or two moves. Every word can be replaced by a number.

## Placement

```json
"camera": {"on": "지안", "size": "medium close", "from": "front-left", "angle": "low", "lens": 50, "frame": "left"}
"camera": {"on": "지안", "from": 35, "height": 1.1, "distance": 1.8, "angle": 6, "lens": 65, "frame": [-0.3, 0.1], "roll": 4}
```

| Key | Words | Number |
|---|---|---|
| `on` | who or what; `["민재", "서연"]` puts the first one on the left | a point `[x, y, z]` |
| `size` | extreme wide, wide, full, cowboy (cut at the knees), medium (waist), medium close (chest), close (shoulders), extreme close (face); or EWS WS FS MLS MS MCU CU ECU. The cut is the same in 16:9 and 9:16. For a thing, full shows all of it and medium about half | `distance` in metres |
| `from` | front, front-left (their left), left, back-left, back, …; or south, west, … | degrees round them: 0 front, 90 their left, −90 their right, 180 behind |
| `angle` | eye, low (14° up), worm (34° up, from the ground when the size is full), high (28° down), top (straight down) | degrees, plus looks up |
| `height` | | lens above the ground in metres; left out, it goes with the size: chest height for full, eyes for a close-up |
| `lens` | | mm on a 36 mm sensor (`sensor` for another): 24 wide, 35 natural, 50 calm, 85 portrait, 135 far |
| `frame` | center, left, right, upper, lower, `"look room"` (more air where they face) | `[x, y]` from −1 to 1 |
| `headroom` | | share of the picture above the head, usually 0.1 |
| `roll` | | dutch angle in degrees |
| `over`, `pov` | past somebody's shoulder or past a thing in the foreground (`"shoulder": "left"` sets the edge); through somebody's eyes | |
| `pos` + `look` | | an exact place and an exact target |
| `f` | | aperture for a soft background |
| `framed at` | | the second for which the framing is meant: somebody walks into a picture that already waits for them |
| `mount` | handheld, nervous, gimbal, car | `{"on": "handheld", "degrees": 0.4, "cm": 1.4, "hz": 0.8}` |

Left out, the kit chooses the lens for the size, eye height, and for a single a view a little off the nose on the side that keeps the eyeline.

## Moves

`moves` is a list on the shot's own clock. A move lasts until the shot ends unless you say `"for"` (seconds) or `"t": [start, end]`; the next one begins where it stops. `"with": true` runs it together with the one before. `"when": ["민재", "차", 1.2]` starts it when he comes within 1.2 m of the car.

```json
"moves": [{"do": "hold", "for": 0.6}, {"do": "dolly in", "by": 0.8, "for": 1.9, "ease": "in-out"}, "hold"]
```

| `do` | Amount | What it is |
|---|---|---|
| dolly in / dolly out | `by` metres, `to` metres or a size (`"to": "close"`) | the camera travels, the background shifts |
| truck left / right | `by` metres | slides sideways, looking straight on |
| pedestal up / down | `by` metres, `to` height | rises without tilting, as when somebody stands up |
| crane up / down | `by` metres, `to` height | rises or sinks and keeps the subject in place |
| arc left / right | `by` degrees | travels to its own left or right round the subject and keeps looking at it |
| pan / tilt left, right, up, down | `by` degrees | turns on the spot |
| pan to, whip pan | `to` a name | turns until they stand in the picture; the whip in 0.3–0.4 s, with motion blur |
| roll left / right | `by` degrees | tips the horizon |
| zoom in / out | `to` mm, `by` mm | the lens changes, the camera stays |
| dolly zoom in / out | `by` metres | the subject keeps its size while the room stretches or closes in |
| follow | `who`, `lag` seconds, `keep` | travels along: ahead, beside or behind, depending on `from`. "front-left" stays front-left round every bend; with a compass word (`"from": "south"`) or `"keep": "compass"` the camera keeps its direction and they turn in front of it |
| watch | `who` | stays and turns with them |
| go | any placement keys | one continuous move to a new framing, also to somebody else |
| fly | `path` of points, `look` a name or `"ahead"` | through a door, past a foreground, along a street at constant speed |
| focus | `to` a name | pulls focus |
| hold | `for` | stands still; a move needs one before or after it to be felt |

`"speed": 0.4` instead of `by` gives metres or degrees per second. **Easing** (`ease`): `in-out`, `in`, `out`, `none` (constant), `soft`, `snap` (stops with a tiny bounce), `overshoot`. Without `ease`, a move that fills the whole shot starts and ends softly; one that ends before the shot does is already under way at the first cut and slows to a stop; one that starts later begins softly. For a camera that is moving at both cuts write `"none"`. The joints between moves are rounded so the speed never jumps, except with `"hard": true`.

Speeds that feel right: dolly in on a face 0.1–0.3 m/s; walking pace 1.3; running 3–5; arc 5–12° a second, for a product up to 20; pan slower than 25° a second unless it is a whip.

## What says what

| Choice | Says |
|---|---|
| 24–28 mm, close | energy, comedy, unease; bends faces |
| 35 mm at chest height | we are in the room |
| 50–85 mm, a bit off the nose | intimacy, beauty, a real face |
| 100 mm and more, far away | watched, alone in a crowd, heat and traffic |
| 10–15° up | strength, a product with pride |
| 25–30° down | small, tired, seen from outside |
| straight down | order, food, desks, a map of the story |
| level at table height | food, hands, children |
| profile | distance between two people |
| tight framing, no look room | trapped |

## Recipes with numbers

| Moment | Camera |
|---|---|
| Hook, the annoyance | `medium`, 40 mm, hold 1.0 s, dolly in 0.3 m in 0.5 s, `snap` |
| It dawns on her | `medium close`, 65 mm, dolly in 0.3 m over 3–4 s |
| Vertigo, bad news | `medium`, dolly zoom in 0.9 m over 2.5 s |
| Two people talk | two-shot 50 mm with arc 20° over 4 s, then `over` each shoulder 65–70 mm, locked |
| Somebody is called | hold 2 s, whip pan to the other in 0.4 s, hold |
| Chase | `full`, from the side, height 1.0 m, 35 mm, follow, handheld |
| Walking and talking | `cowboy`, `front-left`, height 1.1 m, follow, gimbal |
| She stands up | `medium`, pedestal up 0.4 m in 0.9 s, together with her |
| Arrival, where are we | height 4 m, 40 mm, crane down to 1.5 m over 4 s |
| Ending, let them go | from the front, follow, crane up 1.8 m in the last 3 s |
| Product hero | 85 mm, `full`, 9° up, arc 45° over 3 s while the product turns the other way |
| Product in life | past the product in the foreground (`"over": "텀블러"`), truck 0.12 m |
| Desk or food insert | `top` or 48° down, locked, the hand does the moving |
| End card | dolly out 0.35 m in 1.5 s, then hold, product in the lower half |
| Through the shop | fly through the door along 3–4 points, 1.2 m/s, ending on the counter |

## Mistakes

- A slow dolly in on every shot. Lock half of them.
- Neighbouring shots with the same size and nearly the same angle.
- A move without a reason to start: tie it to a look, a step, a word.
- No hold at the end, so there is no place to cut.
- A wide lens close to a face that should be beautiful.
- Eye height for everything: 1.0 m or 0.5 m costs nothing and looks like a film.
- Zoom where a dolly is meant: a zoom flattens, a dolly takes us along.
- Tilted horizon without unrest in the story.
- The camera ends in somebody's face or passes a wall: shorter `by`, longer lens. The kit says so.
- Two people far apart in 9:16: they shrink to dolls. Stand them 0.6 to 0.8 m apart, or one behind the other.
