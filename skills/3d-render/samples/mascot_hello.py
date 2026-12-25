"""마스코트 인사: 걸어 들어와 손을 흔들고, 뛰어오르고, 제목을 가리킨다. 한 번에 한 동작, 사이에는 잠깐 멈춘다."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio
from callouts import caption
from characters import Mascot
import math

s = Studio('마스코트', '16:9', seconds=9, fps=24)
m = Mascot(s, '모아', 100, body='#F4A052', belly='#FFF1DC', accent='#F0635A', ears='bear', at=(-190, 0, 0))
scarf = s.tube('목도리', [(15.5 * math.cos(a), 13.5 * math.sin(a), 1.2 * math.sin(2 * a)) for a in [math.pi * i / 8 for i in range(16)]], 0, mat='knit #2F7F86', closed=True, flat=(5, 8))
tail = s.box('목도리 끝', 8, 3.4, 20, r=1.6, edge=1.4, mat='knit #2F7F86')
m.wear(scarf, 'torso', (0, 0, 33.5))
m.wear(tail, 'torso', (9, -16.5, 13))
tail.rotation_euler = (math.radians(-10), math.radians(-8), 0)
m.idle()
m.walk((-.7, 1.9), (-62, 0))
m.wave((2.1, 4.1))
m.jump(4.4, 34)
m.point((6.2, 8.7), 'right', up=88)

# a soft little world: hill, trees, clouds
floor = [s.cyl('무대', 300, 8, (0, 40, -8), edge=3, mat='toy #9CCFB9'), s.cyl('무대', 470, 8, (0, 40, -16), edge=3, mat='toy #7DBBA6')]
for x, y, k in ((-118, 92, 1.), (-84, 128, .72), (122, 118, .9), (152, 82, .6)):
    t = s.cyl('줄기', 7 * k, 30 * k, (x, y, 0), mat='toy #B8805A')
    c = s.loft('나무', [(0, 6, 6, 2), (4, 34, 34, 2), (22, 46, 46, 2), (46, 34, 34, 2), (62, 10, 10, 2), (65, 1, 1, 2)], (x, y, 18 * k), 'toy #2F8F72', smooth=True)
    c.scale = (k,) * 3
for i, (x, y, z, k) in enumerate(((-150, 150, 112, 1.), (138, 170, 128, .8), (30, 210, 142, .6))):
    c = s.group('구름', *[s.ball('솜', d * k, (x + dx * k, y, z + dz * k), 'toy #FFFFFF') for d, dx, dz in ((34, 0, 0), (26, 20, 1), (24, -20, 1), (18, 36, 3), (16, -35, 3))])
    s.move(c, (0, 9), by=(16, 0, 0), ease='line')
s.stage('soft', [m.root, *floor], color='#F7D9B4', power=.88)
s._subject = floor[0]
s.sun(-42, 46, .26, 'sun', 5)
box = s.box('화면', 260, 60, 118, (0, 0, 0))
s.camera(box, lens=70, up=7, turn=0, fill=.84, place=(.5, .44), to={'fill': .90}, ease='even', fstop=9, focus=box)
s.remove(box)
caption(s, '안녕하세요,', (.50, .60), .065, '#2B3A3A', 'Bold', time=(6.5, 99))
caption(s, '모아예요', (.497, .42), .165, '#E4523F', 'Jua', time=(6.7, 99))
s.samples = 40
s.render()
