"""원심 펌프 단면: 케이싱을 잘라 임펠러가 물을 밀어내는 길을 보여 준다 (10초). The cut is a real one, its faces painted; the water follows the spiral."""
import math
import os
import sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from mathutils import Matrix
from render3d import *
from industry import flow_line
from technical import bearing, section, shaft
from callouts import callout, caption

s = Studio('펌프 단면', '16:9', seconds=10, fps=24, unit='mm')
s.samples = 48
BLUE, WATER, CUT = 'plastic gloss #1F4E8C', '#2FA8E0', 'plastic matt #E8612C'

# The axis of the pump lies along y; the inlet looks to the viewer (-y), the outlet goes up.
R2, B2 = 105, 26                                                        # impeller
def volute(name, grow, mat):
    """The channel round the impeller: its section grows with the way round. grow = extra on the radius (wall)."""
    v, f, n, m = [], [], 144, 40
    for i in range(n + 1):
        a = .14 + (2 * math.pi - .14) * i / n                          # begins just past the tongue, never runs into itself
        r = 15 + 31 * a / 2 / math.pi + grow
        c = R2 + 10 + (r - grow) * .92
        th = a                                                          # from the tongue (right side) anticlockwise
        for j in range(m):
            t = 2 * math.pi * j / m
            q = c + r * math.cos(t)
            v.append((q * math.cos(th), r * math.sin(t), q * math.sin(th)))
    f = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n) for j in range(m)] + [tuple(range(m))[::-1], tuple(range(n * m, n * m + m))]
    o = s.mesh(name, v, f, mat, smooth=50)
    s._weld(o); s._finish(o, 50)
    return o
lay = lambda o: (s.put(o, turn=(90, 0, 0)), o)[1]                       # built along z -> along -y
XO = R2 + 10 + 46 * .92                                                 # outlet pipe stands here
W = 11
case = volute('케이싱', W, BLUE)
for o in (lay(s.cyl('원판', 2 * R2 + 44, 2 * 26, (0, 26, 0), edge=8)), s.cyl('토출', 2 * (46 + W), 250, (XO, 0, 0), edge=1), lay(s.cyl('흡입', 2 * (50 + W), 150, (0, 0, 0), edge=2)), lay(s.cyl('뒤', 170, 60, (0, 80, 0), edge=6))):
    s.fuse(case, o)
hole = volute('속', 0, BLUE)
for o in (lay(s.cyl('원판', 2 * R2 + 24, 2 * 15, (0, 15, 0), edge=0)), s.cyl('토출', 92, 300, (XO, 0, 0), edge=0), lay(s.cyl('흡입', 100, 170, (0, 0, 0), edge=0)), lay(s.cyl('축 구멍', 36, 200, (0, 120, 0), edge=0))):
    s.fuse(hole, o)
s.cut(case, hole)
# flanges as plain rings with holes, because they are cut too
def ring_(d, at, turn):
    p = s.plate('플랜지', circle(d * 1.95), 20, mat=BLUE, edge=1.5, holes=[circle(d)] + [circle(15, (d * .80 * math.cos(a), d * .80 * math.sin(a)), 32) for a in np.arange(8) * math.pi / 4 + .39])
    return s.put(p, at, turn)
f1, f2 = ring_(92, (XO, 0, 240), 0), ring_(100, (0, -140, 0), (90, 0, 0))

# impeller: back plate, six curved blades, nut; shaft with bearing frame behind
imp = [lay(s.lathe('뒤판', [(0, -13), (R2, -13, 1), (R2, -8, 1), (40, -6, 20), (18, 6, 6), (0, 6)], mat='brass satin #D9A860'))]
imp.append(lay(s.lathe('너트', [(0, 5), (17, 5, 2), (15, 16, 4), (6, 27, 4), (0, 28)], mat='brass satin #D9A860')))
for k in range(6):
    v, n = [], 40
    for i in range(n + 1):
        t = i / n
        r, a = 30 + (R2 - 30) * t, math.radians(60 * k) - math.radians(92) * t ** .85
        d = math.radians(92) * .85 * max(t, .02) ** -.15 / (R2 - 30)
        nx, ny = math.cos(a) * d * r + math.sin(a), math.sin(a) * d * r - math.cos(a)
        q = math.hypot(nx, ny); w = 2.6 * (1 - .35 * t)
        h = 13 - 1.5 * t if t > .12 else 7 + 50 * t
        for sg in (-1, 1):
            for z in (-9, h):
                v.append((r * math.cos(a) + sg * nx / q * w, r * math.sin(a) + sg * ny / q * w, z))
    f = []
    for i in range(n):
        o = 4 * i
        f += [(o, o + 4, o + 5, o + 1), (o + 3, o + 7, o + 6, o + 2), (o + 1, o + 5, o + 7, o + 3), (o + 2, o + 6, o + 4, o)]
    f += [(0, 1, 3, 2), (4 * n + 2, 4 * n + 3, 4 * n + 1, 4 * n)]
    b = s.mesh('날개', v, f, 'brass satin #D9A860', smooth=40)
    s._weld(b); s._finish(b, 40)
    imp.append(lay(b))
sh = lay(shaft(s, '축', [(26, 90), (35, 60), (42, 40), (35, 50), (28, 70)], mat='steel satin'))
sh.data.transform(Matrix.Rotation(math.pi, 4, 'X'))
rotor = s.group('회전체', *imp, sh, at=(0, 0, 0))
frame_ = lay(s.lathe('베어링 하우징', [(30, -80), (84, -80, 3), (84, -92, 3), (62, -104, 10), (56, -200, 6), (64, -210, 3), (64, -222, 3), (30, -222), (30, -208), (45, -208), (45, -104), (30, -104), (30, -80)], mat=BLUE))
foot = s.box('받침', 190, 230, 24, (0, 90, -205), r=8, edge=3, mat=BLUE); web = s.box('다리', 60, 60, 130, (0, 150, -185), r=10, edge=3, mat=BLUE)
brs = [lay(bearing(s, 35, 72, 17, (0, 0, 0), '베어링')) for _ in range(1)]
brs[0].location.y = 150 * s.u
pump = [case, f1, f2, frame_, foot, web, *brs, rotor]

# open it: the quarter towards the viewer on the left
tool = s.box('절개', 400, 400, 900, (-200, -200 + .0, -450), edge=0)
section(s, [case, f2, frame_], tool, CUT)

# water: from the inlet, over the blades, round the spiral, out at the top
def path(k):
    p = [(12 * math.cos(k), -235, 12 * math.sin(k)), (24 * math.cos(k), -150, 24 * math.sin(k)), (26 * math.cos(k), -40, 26 * math.sin(k)), (34 * math.cos(k), -14, 34 * math.sin(k))]
    a = k
    for i in range(1, 9):
        r = 34 + (R2 + 6 - 34) * i / 8
        a = k + 1.1 * (i / 8) ** 1.3
        p.append((r * math.cos(a), -8, r * math.sin(a)))
    a0 = a % (2 * math.pi)
    n = max(3, int((2 * math.pi - a0) / .16))
    for i in range(1, n + 1):
        b = a0 + (2 * math.pi - a0) * i / n
        c = R2 + 10 + (15 + 31 * b / 2 / math.pi) * .92 * (.8 + .25 * math.sin(k * 3))
        p.append((c * math.cos(b), 7 * math.sin(k * 5 + i * .15), c * math.sin(b)))
    x = p[-1][0]
    return p + [(x + (XO - x) * .4 + 8 * math.sin(k * 7), 8 * math.cos(k * 5), 70), (XO + 20 * math.sin(k * 7), 16 * math.cos(k * 5), 190), (XO + 22 * math.sin(k * 7), 16 * math.cos(k * 5), 318)]
lines = []
for i in range(18):
    k = 2 * math.pi * i / 18
    o = flow_line(s, spline(path(k), 8), 3.6 if i % 2 else 2.6, WATER, speed=260, dash=170, bend=0)
    lines.append(o)
s.spin(rotor, 6, 'y')                                                   # anticlockwise seen from the inlet
s.stage('soft', pump, color='#E4E8EC')
s.camera(pump, lens=70, turn=-24, up=13, fill=.76, place=(.59, .50), time=(0, 10), to={'turn': -40, 'up': 15, 'fill': .86}, ease='even')
INK = '#15181C'
caption(s, '들어온 물이 나가는 길', (.055, .86), .052, INK, time=(.3, 99))
caption(s, '흡입구 → 임펠러 → 볼류트 → 토출구', (.056, .80), .027, INK, 'Medium', time=(.5, 99))
callout(s, imp[0], '임펠러', '1,750 rpm · 청동', (.07, .56), (2.0, 99), accent='#E8612C')
callout(s, (-(R2 + 26), -2, -40), '볼류트', '물길이 점점 넓어진다', (.07, .34), (2.6, 99), accent='#E8612C')
callout(s, (XO, 0, 262), '토출구', '80A', (.86, .84), (3.2, 99), accent='#E8612C')
callout(s, (0, -150, -60), '흡입구', '100A', (.86, .30), (1.4, 99), accent='#E8612C')
s.render()
