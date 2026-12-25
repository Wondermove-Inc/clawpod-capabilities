"""유자에이드 한 잔 (정지 이미지): 얼음, 기포, 조각, 뒤에서 오는 빛. Drink still, lit from behind."""
import math
import os
import random
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio
import food as fd
s = Studio('유자에이드', '4:5')

# tall glass, thick foot, ade with ice and slices, light from behind so that the drink glows
R, H = 37, 148
glass = s.lathe('잔', [(0, 0), (30, 0, 3), (34, 60, 60), (R, H)], mat='glass', wall=1.9)
drink = s.fill(glass, 126, 'juice #FFBE2A depth 95')
rnd = random.Random(5)
ices = []
for i, (x, y, z, t) in enumerate([(-10, 4, 104, 20), (13, -6, 108, 65), (0, 12, 82, 40), (-12, -8, 70, 10), (14, 6, 52, 75), (-4, -4, 40, 30)]):
    o = fd.ice(s, f'얼음 {i}', 25, seed=i)
    s.put(o, at=(x, y, z), turn=(rnd.uniform(-25, 25), rnd.uniform(-25, 25), t)); ices.append(o)
inside = [fd.citrus(s, f'조각 {i}', 'yuzu', 45, 'slice', t=4.5, seed=i) for i in range(2)]
s.put(inside[0], at=(-8, -21, 78), turn=(82, 0, -18)); s.put(inside[1], at=(9, -21, 42), turn=(80, 14, 30))
bubbles = []
b0 = s.ball('기포', 1, mat='glass')
for i in range(260):
    a, r, z = rnd.uniform(0, 6.3), 31 * math.sqrt(rnd.random()) * (.88 + .12 * rnd.random()), rnd.uniform(9, 124)
    bubbles.append(s.put(s.copy(b0), at=(r * math.cos(a), r * math.sin(a), z), scale=rnd.uniform(.5, 1.7)))
s.remove(b0)
rim = fd.citrus(s, '테두리 조각', 'yuzu', 60, 'slice', t=6, seed=9)
s.put(rim, at=(29, -4, 150), turn=(78, 0, -24))
fd.droplets(s, glass, 700, (.35, 3.0), z=(.05, .82), seed=3)
front = [fd.citrus(s, '반쪽', 'yuzu', 66, 'half', seed=2), fd.citrus(s, '유자', 'yuzu', 74, 'whole', seed=3)]
s.put(front[0], at=(78, -26, 30.7), turn=(68, 0, 26)); s.put(front[1], at=(-78, 40, 34), turn=(12, 8, 40))
l = fd.leaf(s, '잎', 46, 22, curl=.2, mat='plastic matt #3F7F2E'); s.put(l, at=(-74, 34, 68), turn=(10, -16, -38))

s.subject([glass, rim])
s.sweep('#FFC7A8', 2.2, curve=.6)
s.world('#FFFFFF', .30)
s.softbox('back', 168, 26, 1.9, (1.6, 1.6), 1.5, fade='round')
s.softbox('left', -78, 24, 1.7, (.6, 1.9), .8, fade='strip')
s.softbox('front', 40, 40, 2.4, (1.6, 1.6), .75, fade='down')
s.sun(-140, 40, .9, 'sun', 1.2)
s.tone('true')
s.camera([glass, rim], lens=90, up=7, fill=.74, place=(.5, .52), fstop=6.3, focus=glass)
s.render()
