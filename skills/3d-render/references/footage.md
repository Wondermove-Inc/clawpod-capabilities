# Real photo or video + 3D

`from footage import photo, shot, photo_size`; the studio gets the photo's proportions: `Studio(name, photo_size('p.jpg'), unit='m')`. Build at true size with z = 0 as the ground.

**Photo** (`plaza_sculpture.py`)

1. *Camera.* Open the photo at full size and find something flat and rectangular whose size is known or usual: paving blocks (count them), a parking space 2.5 × 5 m, A4, a door-wide mat, a table top. Read its four corners as shares of the picture, left bottom = (0, 0): `P = photo(s, 'p.jpg', corners=[front left, front right, back right, back left], size=(width, depth))`. Crop and enlarge to read them to a pixel or two. No rectangle: `photo(s, 'p.jpg', horizon=.54, eye=1.6, lens=26)`. The printed line must sound right: a standing person holds the camera at 1.4-1.7 m, phones have 24-28 mm.
2. *Check with a box.* Put a box the size of a person or a door next to one in the photo, `look()`.
3. *Light.* Sun: `P.light(sun=P.sun(foot, top, tip))` takes an upright thing in the photo, its top and the end of its shadow. Overcast or indoors: `P.light(sun=(turn, up), strength=.4, soft=14)`, enough for a direction. Then compare a white thing in the picture with a white ball in the scene and set `strength` and `sky`. Chrome and clear glass need `around='place.hdr'`.
4. *What is there already:* steps, tables, walls that receive the shadow go as simple forms into `shadow=`, things standing in front into `P.front(…)`.

**Video** (`new_building_drone.py`): one uncut shot, 3-15 s. The kit follows some hundred points by itself and finds the camera's path (1-2 minutes for 5 s in Full HD, once). Two kinds:

- The camera **travels** past still things (walking, slider, passing drone): `shot(s, 'walk.mp4', known, ground=[outline of a flat textured piece of ground], at=3.5)`. A wall works as `ground` too: z then points out of it (signs, banners).
- The camera only **turns, tilts or stands** (tripod, hovering drone, most phone pans): `shot(s, 'drone.mp4', known, horizon=(0, .952, .912), at=3.5)`, the height of the horizon at the left and right edge at a moment where it is seen.

`known=(p, q, metres)` is one length on the ground at the moment `at`; from then on all picture places are read at `at`, and `P.sun`, `P.at`, `P.light` work as with a photo. The printed line tells whether it is right: error under 1 pixel, a believable height of the camera, a walker about 1.7 m tall (`P.sun(foot, top, tip)` also prints heights). New thing small in the picture: `P.push((3.3, 5.6), on=(x, y), zoom=1.6)` moves in on it, photo and thing together. Zoom, blur and crowds cannot be solved: use a still from it, or ask for another piece.

The photo stays as it is, only the new thing is rendered; softness, grain and the lifted black of the photo are taken over (`P.soft`, `P.grain`, `P.air`). It belongs to the ground when it lies in it, not on it: no slab with a clean edge, shrubs or gravel at the foot, small trees that throw their shadow over the real lawn, a way that reaches the old one; colours a step duller than on white. For the editor instead of a finished film: `s.footage = None; s.alpha = True` before `s.render()` gives the thing and its shadow alone.

Call the result a 시안 (simulation) in the message. Material from the web needs a licence that allows changes.

**Gives it away:** too clean and too sharp, light from the wrong side, a thing that slides by two pixels.
