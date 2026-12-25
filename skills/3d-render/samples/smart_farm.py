"""스마트팜 관수: 물이 탱크에서 딸기 뿌리까지 가는 길 (10초, 세 컷). A greenhouse with real crops: whole, along the row, and as close as a drop. Water arrives instead of just being there."""
import math
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import *
from exteriors import open_air, skyline
from farm import *
from industry import cabinet, flange, flow_line, pipe, pump, tank
from spaces import expose, tree, view
from callouts import callout, caption

s = Studio('스마트팜', '16:9', seconds=10, fps=24, unit='m')
s.samples = 48
WATER, C1, C2 = '#1F8FE8', 4.4, 7.4
greenhouse(s, 8, 15, open='front left')
for x in (5, 10):
    fan(s, (x, 1.2, 3.3))

# rows of strawberries; a drip hose on every row
ROWS, X0, X1, H = (-3.0, -1.4, .2, 1.8), 4.6, 14.2, .95
for y in ROWS:
    gutter(s, X1 - X0, (X0, y, 0), h=H, kind='substrate', crop_='strawberry', gap=.21)
    drip(s, (X0 + .05, y + .07, H + .03), (X1 - .1, y + .07, H + .03), [(X0 + .20 + i * .21, y - .085, H - .02) for i in range(44)])

# tank, pump, main line, branches: grey pipes, and the water that fills them
tank(s, 1.5, 1.9, (1.6, 1.3, 0)); cabinet(s, (.9, 3.2, 0), w=.7, h=1.7)
pump(s, (2.95, -1.4, 0), 0, 1.0, '#E8742A')
GREY = 'plastic matt #C9CFD2'
def line(points, d, fill):
    pipe(s, points, d, GREY, flanges=False)
    return flow_line(s, points, d * 1.10, WATER, speed=.8, dash=.5, inside=d, fill=fill)
line([(1.6, 1.3, .62), (1.6, 1.3, .30), (1.6, -1.4, .30), (2.52, -1.4, .30)], .09, (.5, 1.7))
line([(2.69, -1.4, .60), (2.69, -1.4, .95), (4.1, -1.4, .95), (4.1, -1.4, .22)], .07, (1.8, 2.7))
line([(4.1, -1.4, .22), (4.1, ROWS[0], .22)], .07, (2.7, 3.5)); line([(4.1, -1.4, .22), (4.1, ROWS[-1], .22)], .07, (2.7, 3.7))
flange(s, .09, (1.6, .2, .30), (0, 1, 0)); flange(s, .07, (3.4, -1.4, .95), (1, 0, 0))
for i, y in enumerate(ROWS):
    t = 2.9 + abs(y + 1.4) / 3.2 * .8
    line([(4.1, y, .22), (4.35, y, .22), (4.35, y + .07, H + .03), (X0 + .05, y + .07, H + .03)], .035, (t, t + .6))
    flow_line(s, [(X0 + .05, y + .07, H + .03), (X1 - .1, y + .07, H + .03)], .020, WATER, speed=.8, dash=.5, bend=0, fill=(t + .6, t + 3.6))

# drops at the stakes nearest to the camera of the last shot
drop = s.ball('물방울', .009, (0, 0, 0), s.mat('glass #CFE8FF', IOR=1.33))
for i in range(20, 32):
    x, z, ph = X0 + .20 + i * .21, H + .012, (i * .37) % 1
    d = drop if i == 20 else s.copy(drop)
    s.follow(d, 'location', lambda t, x=x, z=z, ph=ph: Vector((x + .012, ROWS[0] - .096, z - .001 - .030 * max(0, ((t * 1.3 + ph) % 1) - .6) ** 2 / .16)))
    s.follow(d, 'scale', lambda t, ph=ph: (min(1, ((t * 1.3 + ph) % 1) / .55),) * 3)

# the field around: soil path, trees, hills in the haze
skyline(s, 60, 330, 400, (7, 0), density=0, haze=.12, ground='felt #7E8A52')
far = tree(s, 7, seed=4, dense=.3, size=1.5, name='먼 나무')
for i in range(26):
    s.put(far if i == 0 else s.copy(far), (-70 + i * 9 + i * i * .1, 78 + 14 * math.sin(i * 2.1), -.1), i * 50, 1 + .4 * math.sin(i * 1.7) ** 2)
s.box('길', 60, 5.5, .05, (7, -7.4, -.10), edge=0, mat='limestone #B9A88C')
for i, (x, y, h) in enumerate(((19, 13, 7), (24, 9, 6), (29, 15, 8), (35, 6, 6.5))):
    s.put(tree(s, 7, seed=1 + i % 3, dense=.6, leaf='#6E8A42'), (x, y, -.05), i * 77, h / 7)

sun = open_air(s, -48, 32, clouds=.55)
view(s, (-5.4, -11.2, 4.3), (6.4, 0, 1.25), 31, time=(0, C1), path=[((-3.4, -10.6, 3.7), (6.5, 0, 1.25))])
view(s, (5.2, -4.7, 1.62), (7.6, -1.6, 1.0), 30, time=(C1, C2), path=[((7.0, -4.6, 1.42), (9.4, -1.6, 1.0))], fstop=2.8, focus=(7.6, -3.1, .95))
view(s, (9.75, -3.78, 1.20), (9.98, -3.02, .905), 52, time=(C2, 10), path=[((9.95, -3.74, 1.13), (10.08, -3.02, .905))], fstop=5.6, focus=(10.02, -3.13, .93))
INK = '#17301F'
caption(s, '물 한 방울이 딸기까지', (.055, .875), .062, INK, time=(.2, C1)); caption(s, '점적 관수 흐름', (.056, .815), .030, INK, 'Medium', calm=True, time=(.4, C1))
for w, sub, to, at, t in (('탱크', '빗물과 양액을 섞는다', (1.6, .6, 2.3), (.07, .60), .6), ('펌프', '필요한 만큼만', (2.95, -1.5, .55), (.12, .12), 1.8), ('배관', '줄마다 나눈다', (4.1, -2.4, .22), (.40, .10), 2.8)):
    callout(s, to, w, sub, at, (t, C1), .034, INK, WATER)
caption(s, '줄 끝까지 같은 압력으로', (.055, .88), .046, INK, calm=True, time=(C1 + .3, C2))
caption(s, '뿌리 곁에 한 방울씩', (.24, .07), .046, INK, calm=True, time=(C2 + .3, 99))
expose(s, .57)
s.render()
