# What makes it look made, not generated

## Idea first

Take the strongest word of the request and ask how it looks at its best second. A can that is cold: the ring lifts and it sprays. A building company called "centre": four beams close to a square and a ball settles in the middle. One idea, visible in the first second, carried by the object itself.

| | Campaign | Clean |
|---|---|---|
| For | ad, launch, opener, poster | shop, catalogue, manual, slide, app store |
| Colour | two or three, strong contrast between thing and ground | white or a quiet tone; the thing has the only colour |
| Light | a decision: hard sun, glow from behind, one edge in the dark | large and soft, exact |
| Movement | fast in, long settle, cuts on the beat | one slow move |

Warm beige with soft shadows is the default look of generated 3D. Take it only when the brand is like that.

## Light

Forms are seen by what they reflect. Glass and metal need something bright beside them and something dark next to it; that is why the stages have fading panels and black cards. Too flat: take light away on one side (`power` of the soft lights down, `s.flag`) before adding any. Dark set: what is black must have a bright edge. Drinks and glass: the main light stands behind.
`s.light_move('key', (0, 3), turn=(-80, 20))` over a still product is the cheapest good film there is.

## What gives it away, and the fix

| Seen | Fix |
|---|---|
| every edge razor-sharp, or all equally round | `edge=` in true size: phone .4 mm, box .3, furniture 2-3, stone 1 |
| things float or sink | say how each is held, then `facts()`: see below |
| one plain material over the whole thing | two or three finishes: matt body, satin ring, glossy button |
| grain or weave too large | the studio unit is wrong, or the thing is not at its true size |
| words on a round body run out of sight | not wider than 0.8 × the diameter |
| centre of the picture, eye height, everything visible | choose what is cut off; go lower (`up` 3-8) or clearly above |
| product small in a big room | `fill` .7-.85; portrait formats: count the height |
| words in the picture unreadable at phone size | title `size` 6 or more, second line 3 or more |
| empty first frame, or a shadow without its thing | start moves at a negative time, so they are already under way |
| everything arrives together, stops dead | `one_by_one`, `ease='heavy'` or `'settle'`, a second thing 0.1-0.2 s later |
| camera and thing both turn | one of them |
| last picture empties or the light has gone | hold the end 1.5 s, light on the name |
| noise crawls in dark, glassy or blurred parts of a film | `samples=128` (normal is 64) |
| white is grey, brand colour is off | `stage('shop')` or `'soft'`, or `s.level(1)` for your own set; "Brand colours" in SKILL.md |
| whites burn out, seen from above | `power=.7` |

## Engines, times

Cycles is the default and draws light as it is. `engine=eevee` is about three times faster and for opaque things (devices, metal, cloth, boxes, lettering) nearly as good: compare one frame, `'final', 'at=3', 'engine=eevee'`, before a long film. Not for glass, drinks, wax, water drops. It needs a graphics card, on Linux also a screen.
Halve the time with `size=67`: drawn smaller, delivered in full size, words stay sharp; or take 24 frames a second.

## 3D or AI pictures

3D when the thing must be exact (the user's label, a device, a mechanism, numbers), when the same thing is needed in many views, languages or colours, when a camera or loop has to be precise. AI (`clawpod-image-studio`, `clawpod-video-studio`, `clawpod-higgsfield`) for people, hands, real food, places full of life. Together: render the product with `s.alpha = True` in the light and lens of the scene, let the image model make the surroundings from the camera line ("85 mm, eye 8 degrees above, light from the left"), and lay the product over it; or give the 3D film as the reference for camera and timing.

## What stands, hangs, is on a wall, and what floats

Decide it for every thing; a height typed by eye leaves a gap or sinks in, and that is the first thing people see.

| | What | Say |
|---|---|---|
| **stands** | dishes, books, bottles, furniture, machines | `s.rest([tray, book, cup])`, the lowest first |
| **hangs** | pendant lamps, signs, mobiles, tools on hooks | `s.hang(lamp, cord=40)` draws the cord too |
| **on the wall** | pictures, shelves, switches, wall lamps | `s.mount(picture)`, `turn=90` for the wall to the right |
| **floats on purpose** | a product that levitates, exploded views, splashes, flying fruit, drones, planets, balloons, words in space | `s.floats(bottle)` |

`facts()` then names what stands on air, what hangs from nothing, and what should float but touches. Things in motion are left alone.

What floats must look meant: clear of the ground by 15% of its height or more (a few millimetres read as a mistake), its shadow apart from it and soft, a slow `s.hover` or turn, and the things round it standing firmly. A mere sheet of glass or a clear foot under a thing needs a bright edge, or the thing seems to hover though it stands.
