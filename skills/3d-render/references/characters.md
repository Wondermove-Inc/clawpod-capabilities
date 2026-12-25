# Illustration and characters

Soft 3D illustration lives from rounded forms, few colours and one clear light. Choose five colours first (ground, large form, second form, accent, white) and paint everything from them; three neighbouring tones of one colour for floors and walls. Round every edge generously (`edge` 3-8 % of the size). Leave out what does not tell the story: thirty well-made things are richer than a hundred.

| Look | How |
|---|---|
| Toy, clay | material `toy #hex` or `clay #hex` on everything, `s.stage('soft', …)` plus one sun: `s.sun(-24, 44, .75, 'sun', 3)` |
| Isometric room or street (`iso_bakery.py`) | `s.camera(all, flat=True, turn=38, up=30)`. Floor plate, two walls at the back, tall things behind, small ones in front; each thing 20-40 lines of simple forms; a figure so that somebody lives there. Shapes from `spaces.py` too |
| Icon set | one picture 1:1 per icon, same `flat` camera, same light, `s.alpha = True`; one object, two or three colours, filling 80 % |
| Cut paper (`new_year.py`) | every form a `s.plate(outline, 1.5, mat='paper #hex')` standing upright, 7-25 units of air between the sheets: the real shadows between them make it. A camera that swings 8-10° shows the depth |
| Drawn, comic | `toon(s, m.root)` after painting: flat colours, hard shadow, ink line; `s.tone('plain')`, ground `flat #hex` |
| Low poly | few-sided forms (`s.lathe(…, seg=7)`), `smooth=0` in `s.mesh`, matt paper colours |

**A mascot that acts** (`mascot_hello.py`): `from characters import Mascot`

```python
m = Mascot(s, '모아', 100, body='#F4A052', belly='#FFF1DC', accent='#F0635A', ears='bear', at=(-190, 0, 0))
m.idle(); m.walk((.2, 2.3), (-62, 0)); m.wave((2.5, 4.4)); m.jump(4.6); m.point((6.2, 8.7), 'right')
```

ears bear, cat, rabbit, none; nose dot, beak, none; shape round, bean, tall; look toy, clay, felt. It blinks by itself. More moves: `nod`, `shake`, `look`. `m.wear(hat, 'head', (0, 0, 48))` for hat, scarf, bag, tray. All parts (`m.head`, `m.arm_r`, …) can be posed and moved with the usual calls. A company's own mascot: build its head and marks from the picture with `s.loft` and `s.ball`, hang them on `m.head`, hide what does not fit; if it is complicated, ask for the 3D file or let `clawpod-image-studio` and a video model do it.

**Acting.** One pose at a time, held for half a second; look first, then move; the head follows the arm 0.1 s later. The user should read the pose from the silhouette alone. Words appear where the figure points, when it points.

**Gives cheap work away:** default grey eyes without a light in them, a figure standing like a T, everything the same size, saturated colours everywhere, sharp edges, hard black shadows.
