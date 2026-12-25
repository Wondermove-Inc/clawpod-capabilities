"""새해 인사(종이 오리기): 종이를 여러 겹 띄워 만든 산 너머로 해가 떠오른다. 겹 사이의 진짜 그림자와 종이 결이 종이처럼 보이게 한다."""
import math
import os
import random
import sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio, circle
from callouts import caption

s = Studio('새해인사', '4:5', seconds=8, fps=24)
W, H = 400, 500
rnd = random.Random(7)


def sheet(name, outline, y, color, holes=()):
    """One sheet of thick paper standing at depth y."""
    p = s.plate(name, outline, 1.5, mat=f'paper {color}', edge=.25, holes=holes)
    p.rotation_euler.x = math.pi / 2
    p.location.y = y * s.u
    return p


def ridge(base, high, seed):
    """A mountain line: a few big shapes with smaller ones on them, never regular."""
    r = random.Random(seed)
    w = [(high * .5 / (k + 1) ** 1.35, .0115 * (k + 1) * r.uniform(.8, 1.25), r.uniform(0, 6.3)) for k in range(6)]
    f = lambda x: base + high * (.3 + 1.1 * (x / 200) ** 2 / (1 + (x / 200) ** 2)) + .75 * sum(a * (1 - 2 * math.sqrt(math.sin(q * x + p) ** 2 + .02)) for a, q, p in w)
    return [(-300, -40), (300, -40)] + [(x, f(x)) for x in range(300, -301, -4)]


back = sheet('하늘', [(-300, -40), (300, -40), (300, 640), (-300, 640)], 150, '#F6D9BE')
rings = [sheet('햇무리', circle(d), 141 - i * 7, c) for i, (d, c) in enumerate(((330, '#F9C9A0'), (250, '#F8B07E')))]
sun = sheet('해', circle(168), 126, '#E8472F')
for o, up in ((rings[0], 300), (rings[1], 300), (sun, 300)):
    o.location.z = up * s.u
for i, o in enumerate((sun, rings[1], rings[0])):
    s.move(o, (.3 + .14 * i, 4.2 + .2 * i), frm=(0, 0, -235), ease='land')
for y, base, high, color, seed in ((78, 175, 120, '#EDB496', 3), (52, 128, 105, '#CF8478', 12), (26, 88, 85, '#93586A', 8), (0, 48, 70, '#4E3A55', 21)):
    m = sheet('산', ridge(base, high, seed), y, color)
    s.move(m, (0, 3.2), frm=(0, 0, -(40 + base * .25)), ease='land')

# house with a Korean tiled roof, cut from one sheet each
G = 66
wall = sheet('벽', [(-62, G - 40), (62, G - 40), (62, G + 34), (-62, G + 34)], -26, '#F3E6D2', [[(x - 9, G + 2), (x + 9, G + 2), (x + 9, G + 27), (x - 9, G + 27)] for x in (-41, -14, 14, 41)])
warm = sheet('불빛', [(-58, G), (58, G), (58, G + 30), (-58, G + 30)], -22.5, '#FFCF6B')
eave = [(-98 + 196 * i / 30, G + 32 + 15 * abs(i / 15 - 1) ** 2.4) for i in range(31)]
top = [(66 - 132 * i / 20, G + 66 + 7 * abs(i / 10 - 1) ** 2.2) for i in range(21)]
roof = sheet('지붕', eave + [(97, G + 53)] + top + [(-97, G + 53)], -31, '#2F2B40')
sheet('용마루', [(-68 + 136 * i / 20, G + 65 + 7 * abs(i / 10 - 1) ** 2.2) for i in range(21)] + [(69 - 138 * i / 20, G + 72 + 8 * abs(i / 10 - 1) ** 2.2) for i in range(21)], -34, '#464059')
hill = sheet('언덕', [(-300, -40), (300, -40)] + [(300 - 600 * i / 40, 40 + 26 * math.cos((i / 40 - .5) * 3.4)) for i in range(41)], -44, '#F7F1E6')
# pines in front
for x, z, k in ((-152, 3, 1.25), (-110, 12, .85), (142, 6, 1.1), (178, 0, .8)):
    pts = [(-3, 0), (3, 0), (3, 14)]
    side = [(26 - 7 * j, 14 + 20 * j) for j in range(4)]
    right = [q for a, b in side for q in ((a, b), (a * .45, b + 17))] + [(0, 98)]
    tree = pts + right + [(-a, b) for a, b in right[-2::-1]] + [(-3, 14)]
    sheet('소나무', [(x + a * k, z + b * k) for a, b in tree], -56 - rnd.random() * 4, '#2E5A50')
front = sheet('눈밭', [(-300, -40), (300, -40)] + [(300 - 600 * i / 40, 22 + 12 * math.sin(i * .32 + 1)) for i in range(41)], -74, '#FFFFFF')


def cloud(x, z, y, k, color, go):
    puffs = ((36, 9, 11), (16, 14, 18), (-12, 12, 15), (-35, 7, 10))
    top = lambda q: max([cz + math.sqrt(r * r - (q - cx) ** 2) for cx, cz, r in puffs if abs(q - cx) < r] + [0])
    pts = [(-46, 0), (47, 0)] + [(q, max(top(q), 1.5)) for q in [47 - 93 * i / 90 for i in range(91)]]
    c = sheet('구름', [(x + a * k, z + b * k) for a, b in pts], y, color)
    s.move(c, (0, 8), by=(go, 0, 0), ease='line')


cloud(-126, 338, 112, 1.3, '#FFF8EE', 30)
cloud(112, 286, 92, 1.05, '#FFF4E6', -26)
cloud(140, 372, 128, .8, '#FFF8EE', -20)
# a pair of cranes
for i, (x, z, k) in enumerate(((-96, 392, .9), (-60, 410, .65))):
    b = [(-30, 1), (-8, -4), (6, -3), (24, 2), (33, 6), (25, 6), (8, 3), (-6, 3)]
    body = sheet('학', [(x + a * k, z + c * k) for a, c in b], 96 - i * 4, '#FFFFFF')
    wings = [sheet('날개', [(-7 * k, 0), (8 * k, 0), (2 * k, 14 * k), (-10 * k, 27 * k), (-14 * k, 24 * k)], 94.6 - i * 4 - q * 3.4, '#FFFFFF' if q else '#F1E9E0') for q in (0, 1)]
    for q, w in enumerate(wings):
        w.location.x, w.location.z = x * s.u, z * s.u
        s.follow(w, 'scale', lambda t, i=i, q=q: (1, .55 + .45 * math.cos(2 * math.pi * (t * 1.0 + .13 * i)) * (1 if q else .9), 1))
    for w in (body, *wings):
        s.move(w, (0, 8), by=(70, 0, -34), ease='line')
s.subject(s.group('그림', back))
s.world('#FFE9D6', .34)
s.sun(-30, 42, .85, 'sun', 5)
s.softbox('앞', 40, 25, 2.2, (1.6, 1.6), .2)
s.tone('true')
f = s.box('화면', W, 1, H, (0, -74, 0))
s.camera(f, lens=85, up=3, turn=-5, fill=1.03, to={'turn': 5, 'fill': 1.06}, ease='even', straight=True)
s.remove(f)
caption(s, '2027', (.5, .885), .034, '#A8402C', 'Bold', align='center', track=22)
caption(s, '새해 복 많이 받으세요', (.5, .81), .066, '#7A2A22', 'Nanum Myeongjo ExtraBold', align='center', time=(2.4, 99))
s.samples = 40
s.render()
