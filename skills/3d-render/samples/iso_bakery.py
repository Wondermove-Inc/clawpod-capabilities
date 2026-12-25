"""동네 빵집: 한 덩어리로 잘라낸 방을 비스듬히 내려다보는 아이소메트릭 일러스트. 원근 없는 카메라, 둥근 모서리, 색 다섯 가지."""
import math
import os
import random
import sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio, rrect
from characters import Mascot

s = Studio('동네빵집', '1:1', unit='cm')
CREAM, MINT, WOOD, CORAL, DEEP = 'toy #FBEBD3', 'toy #8CC7B0', 'toy #D49A62', 'toy #EE7B5C', 'toy #2F6B62'
CRUST, GOLD, WHITE = 'toy #C9803F', 'toy #E9B266', 'toy #FFFBF2'
rnd = random.Random(2)

# ---- the room: base, floor of planks, two walls with a skirting
s.box('바닥판', 452, 392, 22, (0, 0, -26), r=22, edge=7, mat='toy #E8B98F')
for i in range(9):
    s.box('마루', 420, 38.6, 4, (0, -160 + i * 40, -4), r=2, edge=1.2, mat=f'toy {["#E3B27C", "#DCA871", "#E8BB88"][i * 7 % 3]}')
win = [[(-44, 78), (44, 78), *[(44 * math.cos(a), 150 + 44 * math.sin(a)) for a in [math.pi * i / 20 for i in range(21)]]]]
back = s.plate('뒷벽', rrect(436, 262, 10, (0, 127)), 14, mat=CREAM, edge=4)
s.put(back, (0, 194, 0), (90, 0, 0))
left = s.plate('옆벽', rrect(384, 262, 10, (0, 127)), 14, mat='toy #F6DDBB', edge=4, holes=win)
s.put(left, (-222, 0, 0), (90, 0, 90))
for w, at, tr in ((420, (0, 178, 0), 0), (370, (-206, 0, 0), 90)):
    s.put(s.box('걸레받이', w, 5, 12, edge=1.5, mat=WHITE), at, tr)
    s.put(s.box('띠', w, 4, 70, edge=1.5, mat=MINT), (at[0] * 1.005, at[1] * 1.005, 0), tr)
# window: frame, bars, sill, flower box
arch = [(0, *p) for p in ((-44, 78), (44, 78), *[(44 * math.cos(a), 150 + 44 * math.sin(a)) for a in [math.pi * i / 20 for i in range(21)]])]
s.tube('창틀', arch, 7, (-211, 0, 0), WHITE, smooth=False, closed=True)
s.box('창살', 5, 4, 114, (-215, 0, 79), mat=WHITE), s.box('창살', 5, 86, 4, (-215, 0, 128), mat=WHITE)
s.box('창턱', 24, 108, 6, (-200, 0, 70), r=2, edge=2, mat=WHITE)
for y in (-32, -10, 14, 34):
    s.lathe('화분', [(0, 0), (6, 0, 1), (8.5, 14, 1.4), (0, 14)], (-198, y, 76), CORAL)
    for k in range(5):
        s.ball('잎', 9, (-198 + rnd.uniform(-5, 5), y + rnd.uniform(-5, 5), 86 + rnd.uniform(0, 9)), 'toy #4E9B6E')


# ---- bread
def loaf(at, k=1., turn=0):
    q = s.box('식빵', 30 * k, 16 * k, 15 * k, r=6 * k, edge=5.5 * k, mat=CRUST)
    t = s.box('식빵 속', 26 * k, 14 * k, 3, (0, 0, 13.4 * k), r=6 * k, edge=1.4, mat=GOLD)
    return s.put(s.group('식빵', q, t, at=(0, 0, 0)), at, turn)


def baguette(at, turn=(0, 0, 0), k=1.):
    q = s.loft('바게트', [(0, 1, 1, 2), (2, 7, 6, 2), (10, 11, 9, 2), (30, 12, 10, 2), (50, 11, 9, 2), (58, 7, 6, 2), (60, 1, 1, 2)], mat=CRUST, smooth=True)
    cuts = [s.put(s.ball('칼집', 1, mat=GOLD), (0, -4.6, z), (38, 0, 0), (7, 2.2, 10)) for z in (13, 26, 39)]
    return s.put(s.group('바게트', q, *cuts, at=(0, 0, 0)), at, turn, k)


def croissant(at, turn=0, k=1.):
    parts = []
    for i, w in enumerate((5, 9, 12.5, 14.5, 12.5, 9, 5)):
        a = math.radians(-66 + 22 * i)
        parts.append(s.put(s.ball('결', 1, mat=GOLD if i % 2 else CRUST), (15 * math.sin(a), 15 * math.cos(a) - 9, 0), (0, 0, -math.degrees(a)), (7.4, w, w * .82)))
    return s.put(s.group('크루아상', *parts, at=(0, 0, 0)), at, turn, k)


def donut(at, col, k=1.):
    ring = [(6 * math.cos(a), 6 * math.sin(a), 4) for a in [2 * math.pi * i / 24 for i in range(24)]]
    q = s.tube('도넛', ring, 7.6, mat=GOLD, smooth=False, closed=True)
    t = s.tube('도넛 위', [(x, y, 5.1) for x, y, _ in ring], 7.0, mat=col, smooth=False, closed=True)
    return s.put(s.group('도넛', q, t, at=(0, 0, 0)), at, 0, k)


def cake(at, col, k=1.):
    p = [s.cyl('접시', 34, 2, edge=.8, mat=WHITE), s.cyl('시트', 26, 13, (0, 0, 2), edge=2.5, mat=col), s.cyl('크림', 27, 4, (0, 0, 14), edge=1.9, mat=WHITE)]
    p += [s.ball('딸기', 5.4, (8.6 * math.cos(a), 8.6 * math.sin(a), 17.4), 'toy #E2483C') for a in [2 * math.pi * i / 7 for i in range(7)]]
    return s.put(s.group('케이크', *p, at=(0, 0, 0)), at, 0, k)


# ---- shelves on the back wall
for z in (104, 154):
    s.box('선반', 214, 30, 5, (84, 166, z), r=3, edge=1.6, mat=WOOD)
    for x in (-6, 174):
        s.box('받침', 5, 22, 12, (x, 168, z - 12), edge=1.5, mat=WOOD)
for i in range(5):
    loaf((2 + i * 40, 164, 109), .98, 90)
basket = [s.lathe('바구니', [(0, 0), (15, 0, 3), (19, 24, 2)], (x, 164, 159), 'toy #B97C46', wall=2) for x in (14, 152)]
for x in (14, 152):
    for j in range(5):
        a = 2 * math.pi * j / 5
        baguette((x + 7 * math.cos(a), 164 + 7 * math.sin(a), 163), (8 * math.sin(a), 8 * math.cos(a), rnd.uniform(0, 90)), .74)
for x, y in ((62, 164), (84, 160), (106, 166)):
    croissant((x, y, 163.5), rnd.uniform(-20, 20), .82)
s.box('간판', 142, 6, 40, (84, 180, 201), r=10, edge=2, mat=DEEP)
s.text('빵굽는집', 27, 1.6, font='Jua', at=(84, 176.4, 211), mat='flat #FFF6E4', edge=.1, track=4)

# ---- brick oven in the corner
s.box('화덕', 104, 84, 84, (-146, 134, 0), r=12, edge=6, mat='toy #E9A07F')
s.lathe('돔', [(0, 0), (50, 0, 3), (47, 22), (34, 42), (16, 52), (0, 54)], (-146, 134, 84), CREAM, smooth=True)
s.cyl('굴뚝', 24, 110, (-146, 142, 130), edge=3, mat=CREAM)
mouth = [(-26, 0), (26, 0), *[(26 * math.cos(a), 14 + 26 * math.sin(a)) for a in [math.pi * i / 16 for i in range(17)]]]
s.put(s.plate('입구 테', [(x * 1.28, z * 1.22) for x, z in mouth], 9, edge=3, mat=CORAL), (-146, 95, 26), (90, 0, 0))
s.put(s.plate('불', mouth, 9.8, edge=2, mat='glow #F2701D x1.6'), (-146, 95, 26), (90, 0, 0))
s.put(s.box('화덕 선반', 66, 16, 5, edge=1.6, mat=WOOD), (-146, 84, 17))

# ---- counter with a glass case
s.box('카운터', 196, 62, 74, (66, 26, 0), r=10, edge=4, mat=CORAL)
for i in range(9):
    s.box('골', 13, 4, 54, (-14 + i * 20, -6.5, 10), r=2, edge=1.8, mat='toy #F39A7E')
s.box('상판', 208, 72, 7, (66, 26, 74), r=10, edge=2.4, mat=WOOD)
case = s.box('진열장', 122, 46, 40, (28, 26, 81), r=7, edge=1.6, mat=s.mat('glass', IOR=1.12))
s.box('진열장 뚜껑', 126, 50, 5, (28, 26, 120.5), r=8, edge=2, mat=WHITE)
cake((-10, 24, 82), 'toy #F6C3B5', .92), cake((66, 24, 82), 'toy #8A5638', .92)
for i, c in enumerate(('toy #F28FA0', WHITE, 'toy #7A4A30')):
    donut((17 + 11 * (i % 2) , 13 + 13 * i, 82), c, .88)
s.box('계산대', 34, 26, 20, (134, 30, 81), r=5, edge=3, mat=DEEP), s.put(s.box('화면', 34, 5, 24, r=4, edge=1.8, mat=WHITE), (134, 38, 99), (-14, 0, 0))

# ---- the baker
m = Mascot(s, '빵 고양이', 112, body='#F7F2EA', belly='#FFFFFF', accent='#F2A08E', ears='cat', at=(-92, 28, 0), turn=30)
hat = [s.cyl('모자 띠', 30, 11, edge=2, mat=WHITE), *[s.ball('모자', d, (x, y, 6), WHITE) for d, x, y in ((22, 0, 0), (18, 9, 4), (18, -9, 4), (17, 4, -8), (17, -6, -7), (17, 0, 9))]]
m.wear(s.group('모자', *hat, at=(0, 0, 0)), 'head', (0, 0, 48))
apron = s.loft('앞치마', [(0, 40, 4, 3), (18, 38, 4, 3), (27, 20, 3, 3), (30, 18, 3, 3)], mat=CORAL, smooth=True)
m.wear(apron, 'torso', (0, -17.5, 3))
tray = s.group('쟁반', s.cyl('쟁반', 36, 2.4, edge=1, mat=WOOD), croissant((-7, 2, 5), 10, .62), croissant((8, -3, 5), -30, .62), at=(0, 0, 0))
m.wear(tray, 'torso', (0, -34, 27))
m.arm_r.rotation_euler = (math.radians(-74), 0, math.radians(16))
m.arm_l.rotation_euler = (math.radians(-74), 0, math.radians(-16))

# ---- table for two
s.lathe('탁자', [(0, 0), (22, 0, 2), (20, 4, 2), (5, 8, 3), (4.5, 58, 2), (12, 64, 2), (44, 64, 2), (44, 70, 2), (0, 70)], (124, -108, 0), WHITE)
for x, y in ((62, -128), (176, -66)):
    s.cyl('방석', 40, 8, (x, y, 40), edge=3.6, mat=MINT)
    for a in (45, 135, 225, 315):
        s.tube('다리', [(x + 13 * math.cos(math.radians(a)), y + 13 * math.sin(math.radians(a)), 41), (x + 19 * math.cos(math.radians(a)), y + 19 * math.sin(math.radians(a)), 1)], 4.4, mat=WOOD, smooth=False)
for x, y in ((108, -114), (142, -98)):
    s.cyl('받침 접시', 21, 2, (x, y, 70), edge=.8, mat=CORAL)
    s.lathe('잔', [(0, 0), (5, 0, 1.5), (7.5, 11, 1)], (x, y, 72), WHITE, wall=1.1)
    s.cyl('커피', 12.6, 1, (x, y, 80), edge=.2, mat='toy #6B3F26')
    s.tube('손잡이', [(x + 6.5, y, 81), (x + 11.5, y, 80), (x + 11, y, 75.5), (x + 6, y, 75)], 1.7, mat=WHITE)
croissant((126, -126, 73), 20, .9)

# ---- plant, sack of flour, lamps, rug
s.cyl('러그', 150, 2, (116, -100, 0), edge=.9, mat='toy #F5CDA0'), s.cyl('러그 안', 124, 2.6, (116, -100, 0), edge=.9, mat=MINT)
s.lathe('큰 화분', [(0, 0), (17, 0, 3), (23, 34, 3), (0, 34)], (-172, -140, 0), DEEP)
for i in range(11):
    a, up = 2.399 * i, 50 + 5.4 * i
    r = 25 - i * 1.4
    q = s.ball('잎', 1, mat='toy #4E9B6E' if i % 2 else 'toy #63B081')
    s.put(q, (-172 + r * .55 * math.cos(a), -140 + r * .55 * math.sin(a), up - 10), (0, 58, math.degrees(a)), (13, 19, 34 - i))
for x, y, k in ((-160, -52, 1.), (-128, -34, .82)):
    s.loft('밀가루', [(0, 30 * k, 24 * k, 3), (6, 40 * k, 31 * k, 3), (26 * k, 42 * k, 32 * k, 3), (42 * k, 34 * k, 24 * k, 2.6), (48 * k, 16 * k, 12 * k, 2), (52 * k, 24 * k, 16 * k, 2), (56 * k, 26 * k, 14 * k, 2.4)], (x, y, 0), 'toy #EAD7B7', smooth=True)
s.box('칠판', 54, 5, 66, (-62, 180, 104), r=4, edge=1.6, mat=WOOD), s.box('칠판 속', 46, 5, 58, (-62, 178, 108), r=2, edge=1, mat='toy #35504A')
for i, (word, z) in enumerate((('식빵 4,800', 149), ('바게트 3,900', 134), ('도넛 2,500', 119))):
    s.text(word, 8.4, .5, font='Jua', at=(-62, 175.2, z), mat='flat #F6E9CF', edge=.05)

everything = s._own()
s.stage('soft', everything, color='#F9D9C0', side='left', power=.8)
s.sun(-24, 44, .75, 'sun', 3)                                       # a clear direction, so that every form has a light and a dark side
s.camera(everything, flat=True, turn=38, up=30, fill=.93, fstop=0)
s.samples = 256
s.render()
