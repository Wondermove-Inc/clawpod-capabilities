"""핸드워시: 호박색 유리병, 종이 라벨, 트래버틴 위 아침 햇빛 (정지 이미지). Campaign still: glass, liquid, sticker, stone, leaf shadow."""
import math
import os
import random
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio
s = Studio('핸드워시', '4:5')

bottle = s.lathe('병', [(0, 3), (22, 0, 2), (38.5, 0, 6), (38.5, 122, 22), (15, 141, 9), (14, 158, 0)], mat='glass amber', wall=2.6)
s.fill(bottle, 109, 'oil #E8963A depth 90')
rib = [(16.4 + (.35 if i % 2 else 0), 143 + i * .5) for i in range(34)]
collar = s.lathe('캡', [(0, 142), (16.2, 142, .6), (16.4, 143)] + rib[1:] + [(16.2, 160.5, 1.2), (10, 161.5, .8), (10, 165, 1), (0, 165)], mat='plastic matt #17181A')
stem = s.cyl('대', 7, 22, (0, 0, 160), mat='plastic gloss #17181A')
head = s.lathe('헤드', [(0, 180), (9, 180, 1.2), (9.2, 191, 2.5), (0, 192.5)], mat='plastic matt #17181A')
nozzle = s.tube('노즐', [(0, 0, 187), (0, -14, 187.5), (0, -30, 186), (0, -39, 180.5)], 7.5, mat='plastic matt #17181A')
pump = s.group('펌프', collar, stem, head, nozzle, at=(0, 0, 142))
s.put(pump, turn=-58)

lab = s.art('라벨', 74, 78, '#F3EEE2')
lab.text('온결', 6, 17, 13, '#1D1C1A', 'Gowun Batang Bold', track=2)
lab.text('ONGYEOL HAND CARE', 6.3, 23.5, 2.8, '#1D1C1A', 'SemiBold', track=9)
lab.line(6, 28.5, 68, 28.5, '#1D1C1A', .25)
lab.text('솔잎 핸드워시', 6, 37.5, 6.2, '#1D1C1A', 'SemiBold')
lab.text('지리산 솔잎수와 편백 오일로\n씻고 난 뒤에도 당기지 않습니다.', 6, 45.5, 3, '#1D1C1A', 'Medium', leading=1.55)
lab.line(6, 62, 68, 62, '#1D1C1A', .25)
lab.text('No. 03', 6, 70, 4, '#1D1C1A', 'SemiBold')
lab.text('500 ml', 68, 70, 4, '#1D1C1A', 'SemiBold', align='right')
s.print(bottle, lab, at=(-6, 55), finish='sticker')

block = s.box('돌', 236, 130, 58, (28, 4, -58), edge=1.2, mat='travertine')
bar = s.box('비누', 64, 42, 22, (86, -14, 0), edge=8, mat='soap #D7D3BC')
s.put(bar, turn=16)

# a pine twig: bundles of needles along a bent stalk
rnd, v, f, stalk = random.Random(4), [], [], [(62 + 84 * t, -6 - 22 * t + 10 * math.sin(3 * t), 24.5 + 2.5 * math.sin(4 * t) - 10 * t * t) for t in [i / 12 for i in range(13)]]
for i in range(150):
    t = rnd.random() ** .8
    x, y, z = (a + (b - a) * (t * 12 % 1) for a, b in zip(stalk[min(11, int(t * 12))], stalk[min(11, int(t * 12)) + 1]))
    a, e, L = -.2 + rnd.uniform(-1.1, 1.1), rnd.uniform(-.05, .75), rnd.uniform(30, 48)
    k, w = len(v), .55
    for j in range(7):
        q = j / 6
        px, py, pz = x + math.cos(a) * math.cos(e) * L * q, y + math.sin(a) * math.cos(e) * L * q, z + math.sin(e) * L * q - 9 * q * q
        r = w * (1 - .8 * q ** 3)
        v += [(px - math.sin(a) * r, py + math.cos(a) * r, max(pz, .4)), (px + math.sin(a) * r, py - math.cos(a) * r, max(pz, .4)), (px, py, max(pz, .4) + r)]
    f += [(k + 3 * j + m, k + 3 * j + (m + 1) % 3, k + 3 * j + 3 + (m + 1) % 3, k + 3 * j + 3 + m) for j in range(6) for m in range(3)]
needles = s.mesh('솔잎', v, f, 'plastic matt #58763F')
twig = s.tube('가지', stalk, 3.2, mat='rubber #5B432F')

s.stage('daylight', [bottle, pump], wall='plaster #A9AD98', on=block)
s.camera([bottle, pump, bar], lens=90, up=5, fill=.76, place=(.5, .55), fstop=6.3, focus=bottle)
s.render()
