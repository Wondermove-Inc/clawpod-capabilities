# The order every picture is made in

"Make it look good" is not a step. What works is one layer after the other, each looked at from the same camera, beside the picture before it. A layer that does not make the picture better is taken back. Layers 1 to 6 and 8 are judged on a still, for a film too: a studio with `seconds=0` and one camera until the picture is right (`samples/valley_can.py` with `LAYER=1` to `5`), then the seconds. It holds for a bottle, a gearbox, a room, a logo and a mascot alike; a layer a job does not need is skipped on purpose, not forgotten.

```python
look(compare=True)          # after every layer: before and after, side by side
```

| | Layer | What is done | It is done when |
|---|---|---|---|
| 0 | **Aim** | three or four pictures of sold work of the same kind; one line: what has to win in this picture | you can say what the first second shows |
| 1 | **Blocks and camera** | plain forms at true size, `s.shot` or `s.run`, `plastic matt #9A9A9A` on everything | the thing is read first, in grey, in every shot; first and last picture of a shot differ |
| 2 | **The hero** | what fills most of the picture gets seams, gaps, screws, print, the inside one sees; or the user's own model | it holds when it fills the height |
| 3 | **Surfaces** | two or three finishes on one thing, then `s.wear(thing, .25)` new, `.5` in use, `1` old; drops, prints, dust | one could name the material without colour |
| 4 | **Place** | somewhere real instead of an empty room: `ph:` floor, scanned things behind, beside and in front (`s.scan`, `s.strew`), a sky (`s.hdri('ph:…')`). Say of every thing whether it stands, hangs, is on a wall or floats on purpose ([guide.md](guide.md)) | `facts()` names nothing afloat; three depths; nothing in it is brighter or sharper than the hero |
| 5 | **Light** | one light with a reason and a direction, the rest down. Cold place with one warm light, or the reverse. From behind or the side for glass, drops, steam, cloth | in grey tones the hero still stands out |
| 6 | **Air** | `s.haze(.1)`, `s.motes()`, `s.rain()`, steam, spray (`food.burst`) | light gets a shape, the back steps back |
| 7 | **Movement** | write per shot: what does one know at its end that one did not at its start? Then `s.takes(…)` and choose. The event (opens, pours, lands, clicks) on a beat, something small that never stops (drops, dust, leaves, a glint) | each last picture says more than its first; no half stands still |
| 8 | **Finish** | `s.tone('film')`, `s.finish(bloom=.12, vignette=.1)`, words, sound | |
| 9 | **Judges** | see below | it wins, or the reason sends you back to that layer |

Judges of real adverts mixed with this kit's own films named the same four faults again and again: **an empty black or white room** (4), **surfaces too clean, like plastic** (3), **a small hero** (1), **a second half in which nothing happens** (7). Look for these first.

What it is worth, measured by judges who did not know whose shot was whose: two new agents got the same sentence (an eight-second film for a candle maker), one with this page and one without: 6.1 for movement and 6.8 for the picture against 4.8 and 4.3. A can and a speaker, filmed again with every shot chosen from six takes: 6.8 for movement, the same as the real adverts beside them (6.7; before that 5.9 against 7.2); the picture 6.4 against 8.3, still behind.

Clean pictures (shop, catalogue, manual) stop at layer 3 and take layer 5 large and soft: there the empty ground is the wish.

## Where the time goes

Layers 1 and 5 decide most and cost least: stay there until the grey picture is good. Drafts are small (`look()`); `final('scene.py', 'final', 'at=1.5,4', 'size=50')` shows single pictures in the finish of the film. Haze, wet scans and many leaves cost the most time per picture; try the film with them in five pictures before all of it.

## Judges

Nobody judges their own picture. Take eight evenly spaced pictures of every shot (`at=…`), lay them on one sheet among shots of sold work, all at the same size, letters only. Ask a new agent that knows nothing of this work: a creative director who buys such films, 1-10 for movement and for the picture, faults of the weakest. Two judges or more. What two of them name is the next layer to do again. Tell the user the scores as they are.

## Together with Unreal (`unreal`)

| Wanted | Way |
|---|---|
| exact product, logo, machine **in a city, forest, palace, on a road** | build it here, `s.export(thing, 'x.glb')`, film it there (`model_file`) |
| a product here, lit by **a place that exists there** | there `sky_picture(w, at)` writes the place as a 360° picture, here `s.place_in('place.hdr', turn)` |
| glass, liquid, words, cut-aways **over** a film from there | there `camera_out(film)`, here `s.camera_in('camera.json')`, `s.alpha = True`, then lay the clip over it |

All of these were checked with one thing drawn by both: it lies exactly on itself, picture for picture. The place comes at its own exposure: match `power` to the film behind it.

Which one leads: wide places, people, weather, driving and walks belong to Unreal; exact forms, print and type, exploded views, glass and liquid, clean grounds belong here. One picture needs one of them only.
