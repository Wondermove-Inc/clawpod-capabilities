"""평면도 → 3D: 도면의 선에서 벽이 서고 가구가 들어온다 (11초). The walls come from a list (or from a DXF: see references/spaces.md)."""
import math
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import *
from spaces import *
from motion import ease
from callouts import caption

s = Studio('평면도', '16:9', seconds=11, fps=24, unit='m')
s.samples = 48
W, D, H, T = 12.0, 8.7, 2.3, .16
# walls of a 12.0 x 8.7 m flat (104 m2): (from, to, openings (distance, sill, width, height)); y = 0 is the balcony side
WALLS = [((0, 0), (W, 0), [(.6, .3, 2.6, 1.8), (4.2, .05, 3.6, 2.05), (8.9, .3, 2.5, 1.8)]), ((W, 0), (W, D), [(6.6, 1.1, .9, .9)]), ((W, D), (0, D), [(1.0, 1.0, 1.6, 1.0), (4.55, 0, 1.0, 2.1), (9.2, .9, 2.0, 1.2)]), ((0, D), (0, 0), []),
         ((3.7, 0), (3.7, 5.1), [(3.9, 0, .9, 2.1)]), ((8.3, 0), (8.3, 3.7), [(2.6, 0, .9, 2.1)]), ((8.3, 3.7), (W, 3.7), []), ((0, 5.1), (3.7, 5.1), [(.5, 0, .85, 2.1)]), ((3.7, 5.1), (3.7, D), [(.55, 0, .85, 2.1)]),
         ((0, 6.9), (1.95, 6.9), []), ((1.95, 5.1), (1.95, 6.9), []), ((6.0, 6.7), (6.0, D), []), ((8.0, 6.0), (8.0, D), [(.4, 0, .85, 2.1)]), ((8.0, 6.0), (W, 6.0), [(.35, 0, .85, 2.1)])]
INK = '#2B2F36'

paper = s.box('도면', 17.4, 11.4, .02, (W / 2, D / 2, -.021), edge=.004, mat='paper #F7F5F0')
desk = s.mesh('책상', [(-60, -60, -.022), (70, -60, -.022), (70, 70, -.022), (-60, 70, -.022)], [(0, 1, 2, 3)], 'backdrop #CFCBC4', smooth=0)

# the drawing: two thin lines for every wall, door arcs, names
def line(a, b, w=.022, z=.002, mat=f'flat {INK}'):
    a, b = Vector(a), Vector(b)
    o = s.mesh('선', [(0, -w / 2, 0), ((b - a).length, -w / 2, 0), ((b - a).length, w / 2, 0), (0, w / 2, 0)], [(0, 1, 2, 3)], mat, (a.x, a.y, z), smooth=0)
    o.rotation_euler.z = math.atan2(b.y - a.y, b.x - a.x)
    return o
drawn, order = [], []
for a, b, ops in WALLS:
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    n = Vector((-d.y, d.x)) * T / 2
    cuts = [0] + [v for o in sorted(ops) for v in ((o[0], o[0] + o[2]))] + [(b - a).length]
    ls = []
    for x0, x1 in zip(cuts[::2], cuts[1::2]):
        ls += [line(a + d * x0 + n * k, a + d * x1 + n * k) for k in (-1, 1)] + [line(a + d * x + n, a + d * x - n) for x in (x0, x1)]
    for o in ops:
        if o[1] < .01:                                                  # door: leaf and swing
            c, r = a + d * o[0] + n, o[2]
            ls.append(line(c, c + n.normalized() * r, .03))
            q = [c + (d * math.sin(t) + n.normalized() * math.cos(t)) * r for t in np.linspace(0, math.pi / 2, 15)]
            ls += [line(p0, p1, .012) for p0, p1 in zip(q, q[1:])]
        else:
            ls += [line(a + d * o[0] + n * k, a + d * (o[0] + o[2]) + n * k, .014) for k in (-1, 0, 1)]
    drawn.append(ls)
names = [('안방', 1.85, 2.3), ('거실', 6.0, 2.4), ('침실 2', 10.1, 1.8), ('주방 · 식당', 6.6, 5.3), ('드레스룸', .95, 6.35), ('욕실 1', .95, 7.7), ('욕실 2', 10.2, 7.3), ('현관', 7.0, 7.7), ('침실 3', 10.2, 4.8)]
words = [s.text(w, .30, .002, 'SemiBold', (x, y, .001), f'plastic matt {INK}', upright=False, edge=.0002) for w, x, y in names]

# the walls stand up one after the other
grown = []
for i, (a, b, ops) in enumerate(WALLS):
    ax, bx = Vector(a), Vector(b)
    d = (bx - ax).normalized() * T / 2
    run = 1 if i in (0, 2) else -1                                      # front and back run through, all others stop at the next wall's face
    g = wall(s, ax - d * run, bx + d * run, H, T, [(o[0] + T / 2 * run, *o[1:]) for o in ops], 'plaster #F6F3EE', skirting=None, cap='plastic matt #3B3F46')
    mid, ang = [], math.degrees(math.atan2((bx - ax).y, (bx - ax).x))
    for o in ops:
        c = ax + (bx - ax).normalized() * (o[0] + o[2] / 2)
        if o[1] > .01:
            w_ = window(s, o[2], o[3], (c.x, c.y, o[1]), ang, 'plastic matt #F4F3F0', bars=(1, 0))
        else:
            w_ = s.group('문', board(s, (o[2] - .06, .04, o[3] - .05), mat='oak'), s.cyl('손잡이', .02, .05, (o[2] / 2 - .12, -.045, 1.0), mat='brass satin'), at=(-o[2] / 2 + .03, 0, 0))
            hinge = ax + (bx - ax).normalized() * (o[0] + .03)
            s.put(w_, (hinge.x, hinge.y, 0), ang + (62 if i != 2 else 0))
        mid.append(w_)
    t0 = 1.9 + i * .10
    s.grow(g, (t0, t0 + 1.25), frm=(1, 1, .001), ease='heavy')
    for k, w_ in enumerate(mid):
        s.show(w_, t0 + .75); s.drop(w_, (t0 + .75, t0 + 1.5), .9, ease='land')

# floors unroll from the window side
floors = [planks(s, '마루', W, D, (1.2, .12), 'oak', (0, 0, .004), vary=.12)]
floors += [planks(s, '타일', w, d, (.6, .6), m, (x, y, .008), 'tiles', gap=.003, vary=.04) for x, y, w, d, m in ((0, 6.9, 3.7, 1.8, 'terrazzo #E2DFD8'), (8, 6, 4, 2.7, 'concrete #B9BDBB'), (6, 6.7, 2, 2, 'marble'))]
for f in floors:
    s.show(f, 3.3); s.grow(f, (3.3, 4.5), frm=(1, .001, 1), ease='glide')

F = []                                                                   # (thing, second it lands)
def put(t, *things):
    F.extend((o, t + .07 * i) for i, o in enumerate(things))
put(4.3, rug(s, 2.6, 1.9, (6.0, 1.75, .001), mat='felt #D9D0C2'), sofa(s, (6.0, 2.85, 0), 0, 2.3, .92, mat='linen #A9A79C', pillows=('linen #C27A4E', 'linen #E5DFD2')), table(s, .85, h=.34, at=(6.0, 1.65, 0), kind='drum', mat='travertine'),
    armchair(s, (4.55, 1.55, 0), 80, 'felt #C98E62'), plant(s, 'rubber', 1.5, (7.8, .55, 0)))
tv = s.group('TV장', s.box('장', 2.3, .38, .36, (0, 0, .1), edge=.004, mat='walnut'), screen(s, 1.4, (0, .05, .62)), at=(0, 0, 0))
put(4.6, s.put(tv, (6.0, .32, 0), 180), curtain(s, .7, 2.15, (4.15, .24, .02), folds=9), curtain(s, .7, 2.15, (7.85, .24, .02), folds=9))
put(4.9, kitchen(s, 2.2, (4.86, 8.27, 0), top='marble', wall=False, tall=False), table(s, 1.7, .85, at=(6.0, 5.35, 0), mat='oak'),
    *[chair(s, (x, y, 0), a, 'wood', 'walnut') for x, y, a in ((5.55, 4.75, 180), (6.45, 4.75, 180), (5.55, 5.98, 0), (6.45, 5.98, 0))], vase(s, (6.0, 5.35, .74), .2, .12, 'ceramic matt #7E8C7A', 1))
put(5.2, bed(s, (1.18, 2.35, 0), 90, 1.7), table(s, .45, .4, .45, (.36, 1.2, 0), kind='slab', mat='walnut'), table(s, .45, .4, .45, (.36, 3.5, 0), kind='slab', mat='walnut'), rug(s, 2.0, 2.6, (2.1, 2.35, .001), mat='felt #BFC5C0'))
put(5.45, bed(s, (10.84, 2.85, 0), -90, 1.2, 2.0, blanket='linen #8FA3AF'), table(s, 1.1, .5, .73, (8.95, 2.0, 0), 90), chair(s, (9.55, 2.0, 0), 90, 'shell'), shelf(s, .8, 1.7, .28, 5, (11.75, 1.2, 0), -90))
put(5.65, table(s, 1.4, .6, .73, (11.6, 4.85, 0), 90), chair(s, (11.0, 4.85, 0), -90, 'office'), shelf(s, 1.8, 1.9, .30, 5, (9.6, 5.76, 0)), armchair(s, (9.0, 4.3, 0), 140, 'felt #7F8F86'))
put(5.85, toilet(s, (.55, 8.25, 0)), basin(s, .8, (1.6, 8.37, 0)), bathtub(s, 1.5, .72, (2.9, 7.4, 0)), toilet(s, (9.6, 8.25, 0)), basin(s, .7, (8.7, 8.37, 0)), bathtub(s, 1.6, .75, (11.1, 6.5, 0)))
put(6.0, wardrobe(s, 1.7, 2.1, .45, (.98, 6.62, 0), 0), wardrobe(s, 1.2, 2.1, .4, (7.72, 7.9, 0), -90), plant(s, 'snake', .9, (6.35, 7.0, 0)))
for o, t in F:
    s.show(o, t); s.drop(o, (t, t + .62), 1.5, ease='land')

s.subject([paper])
s.world('#EEF2F8', .55)
s.sun(-42, 46, .95, 'sun', 1.2)
s.softbox('하늘', 40, 60, 2, (1.6, 1.6), .22)
s.tone('true')
house = s.box('범위', W, D, H * .8, (W / 2, D / 2, 0))                    # only tells the camera how big the flat is
house.hide_render = True
soft, slow = ease('glide'), ease('even')
s.camera([paper], lens=50, turn=0, up=89, fill=.92, place=(.5, .49), straight=False, to={'thing': house, 'turn': 26, 'up': 50, 'fill': .84},
         ease=lambda u: .86 * soft(min(1, max(0, (u * s.seconds - 1.4) / 5.2))) + .14 * slow(u))
caption(s, '104㎡ · 방 3 · 욕실 2', (.055, .885), .042, INK, time=(7.2, 99))
caption(s, '선 하나하나가 그대로 벽이 됩니다', (.055, .835), .024, INK, 'Medium', time=(7.4, 99))
s.render()
