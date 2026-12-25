"""카페 인테리어: 아침 볕에서 저녁 조명까지, 천천히 걸어 들어가는 카메라 (10초). Interior with real daylight that turns into evening."""
import math
import os
import random
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import *
from spaces import *
from exteriors import building, hedge, light_offices, street

s = Studio('카페', '16:9', seconds=10, fps=24, unit='m')
s.samples = 64
W, D, H = 8.4, 11.5, 3.5
R = room(s, W, D, H, floor=planks(s, '바닥', W, D, (1.2, 1.2), s.mat('concrete #C6B59E', Coat_Weight=.35, Coat_Roughness=.18), pattern='tiles', gap=.003, vary=.05),
         walls={'left': 'plaster #E9E2D6', 'right': 'plaster #E9E2D6', 'back': 'plaster microcement #B9AD9C'}, ceiling='plaster #EFEBE4', skirting=None,
         windows=[('left', 1.0, .42, 2.7, 2.65), ('left', 4.4, .42, 2.7, 2.65), ('left', 7.8, .42, 2.7, 2.65)], frame='plastic matt #2A2622')

# the street outside: trees throw their shadow into the room, houses across the road
s.mesh('땅', [(-90, -60, -.21), (-.25, -60, -.21), (-.25, 90, -.21), (-90, 90, -.21)], [(0, 1, 2, 3)], 'concrete #A19E96', smooth=0)
s.put(street(s, 0, 7, 70, 3.2), (-9.2, 14, -.15), 90)
for i, (x, y, h) in enumerate(((-4.6, 2.2, 6.2), (-4.9, 9.4, 6.4), (-4.4, 15.5, 6.4), (-4.7, 21, 6.6))):
    s.put(tree(s, 6.5, seed=2 + i % 2, dense=.6), (x, y, 0), i * 70, h / 6.5 * 1.)
hedge(s, 16, .6, .75, (-1.6, 9, 0), 90)
for i, (y, f, st) in enumerate(((8, 3, 'brick'), (30, 5, 'grid'), (54, 4, 'brick'))):
    building(s, 20, 12, f, 3.6, (-23, y, 0), 90, st, seed=i, lobby=4.2, detail=False)

# bench along the window with small tables
board(s, (.46, 10.3, .05), (.24, 5.75, .40), 'oak', edge=.006)
s.box('벤치 몸', .40, 10.3, .40, (.21, 5.75, 0), edge=.004, mat='plaster #D8CFC0')
rnd = random.Random(4)
for i, y in enumerate((2.0, 3.6, 5.5, 7.1, 8.9)):
    table(s, .62, h=.72, at=(1.02, y, 0), kind='round', mat='marble', legs='steel black satin #26231F', t=.022)
    chair(s, (1.70, y + .05, 0), 90 + rnd.uniform(-14, 10), 'wood', 'walnut')
    if i in (0, 2, 3):
        s.put(cushion(s, '방석', .44, .42, .11, mat=('linen #B0603F', 'linen #C9BFAE', 'linen #7B7F6A')[i % 3], fill=.6, seed=i), (.17, y + .35, .62), (0, 74, 0))
def cup(at, k=1.):
    c = s.lathe(f'잔 {at[1]}', [(0, 0), (.026 * k, 0, .003), (.030 * k, .012, .01), (.042 * k, .062 * k)], at, 'ceramic #F1EDE4', wall=.003)
    c2 = s.lathe('잔받침', [(0, 0), (.04, 0), (.072, .012)], (at[0], at[1], at[2] - .004), 'ceramic #F1EDE4', wall=.003)
    s.fill(c, .046 * k, 'liquid #3A1D0E depth 6')
    return c, c2
cup((1.10, 2.08, .726)); cup((1.0, 5.45, .726)); cup((.93, 7.2, .726))
o, _ = books(s, 3, .21, random.Random(3)); s.put(o, (.92, 3.72, .722 + .0), (0, 90, 20)); o.location.z += .04
vase(s, (.95, 5.72, .722), .16, .08, 'ceramic matt #8E9A8B', 1)

# long table in the middle
s.put(table(s, 3.4, .86, .74, kind='slab', mat='oak', t=.05), (3.45, 5.3, 0), 90)
for i, (x, y) in enumerate((x, y) for y in (4.1, 5.2, 6.4) for x in (2.72, 4.18)):
    chair(s, (x, y, 0), (-90 if x < 3 else 90) + rnd.uniform(-12, 12), 'shell', 'plastic matt #3B3A36' if i in (1, 4) else 'plastic matt #E9E3D8')
plant(s, 'dry', .62, (3.42, 5.75, .74), pot='ceramic matt #6E6A60', seed=6)
cup((3.2, 4.35, .744)); cup((3.7, 5.35, .744))
o, _ = books(s, 2, .27, random.Random(8)); s.put(o, (3.62, 4.05, .756), (0, 90, 74))

# the counter
CX, CY0, CY1 = 6.15, 4.2, 9.6
s.box('카운터', .72, CY1 - CY0, 1.0, (CX, (CY0 + CY1) / 2, .06), r=.10, edge=.004, mat='travertine')
s.box('카운터 발', .62, CY1 - CY0 - .1, .06, (CX + .02, (CY0 + CY1) / 2, 0), mat='plastic matt #1F1C19')
board(s, (.80, CY1 - CY0 + .08, .035), (CX, (CY0 + CY1) / 2, 1.06), 'walnut', edge=.004, r=.10)
foot = strip(s, (CX - .34, CY0 + .1, .045), (CX - .34, CY1 - .1, .045), 16, aim=(-1, 0, -.25), seen=False)
for y in (5.0, 5.75, 6.5):
    chair(s, (5.42, y, 0), 20 * y, 'stool', 'walnut', seat='leather #6E4A33', h=.76)

# espresso machine, grinder, cups, cake under glass, till
st, bk = 'stainless brushed', 'plastic matt #1D1C1B'
m = [s.box('머신', .52, .92, .30, (0, 0, .12), r=.03, edge=.012, mat='steel gloss #ECE8E0'), s.box('머신 밑', .50, .90, .035, (0, 0, .03), edge=.004, mat=st), s.box('머신 뒤', .24, .90, .12, (.10, 0, .04), edge=.004, mat=st),
     s.box('컵 선반', .46, .86, .012, (0, 0, .43), edge=.003, mat=st)]
m += [s.cyl('발', .04, .04, (x, y, 0), mat=bk) for x in (-.2, .2) for y in (-.4, .4)]
for y in (-.22, .22):
    m += [s.cyl('그룹헤드', .075, .07, (-.17, y, .08), mat='chrome'), s.tube('포터필터', [(-.17, y, .085), (-.27, y, .08), (-.36, y, .07)], .026, mat='walnut', smooth=False)]
for i in range(3):
    for j in range(6):
        m.append(s.lathe('컵', [(0, 0), (.024, 0), (.040, .058)], (-.14 + i * .14, -.36 + j * .14, .442), 'ceramic #F1EDE4', wall=.003))
s.put(s.group('에스프레소 머신', *m, at=(0, 0, 0)), (CX + .05, 7.35, 1.095))
g = [s.box('그라인더', .18, .24, .34, r=.02, edge=.008, mat=bk), s.lathe('호퍼', [(.035, .34), (.05, .36), (.095, .52), (.09, .54)], mat='glass smoke'), s.lathe('원두', [(0, .35), (.045, .36), (.08, .46), (0, .47)], mat='felt #2B170C')]
s.put(s.group('그라인더', *g, at=(0, 0, 0)), (CX + .08, 6.55, 1.095))
for y, c in ((4.62, '#B87A3E'), (5.02, '#5A3020')):
    s.lathe('케이크 스탠드', [(0, 0), (.07, 0, .004), (.012, .02), (.012, .09), (.14, .10), (.14, .108), (0, .108)], (CX, y, 1.095), 'ceramic #F1EDE4')
    s.lathe('케이크', [(0, .108), (.105, .108), (.108, .165, .012), (0, .17)], (CX, y, 1.095), f'clay {c}')
    s.lathe('유리 돔', [(.132, .110), (.132, .19), (.118, .235), (.07, .262), (.0001, .272)], (CX, y, 1.095), pane(s))
    s.ball('돔 꼭지', .024, (CX, y, 1.365), 'walnut')
s.box('포스', .03, .26, .19, (CX + .08, 8.75, 1.12), edge=.006, mat=bk).rotation_euler.y = -.25
pastry = plant(s, 'dry', .75, (CX - .02, 9.25, 1.095), pot='ceramic matt #A8643F')

# back wall: shelves of cups, name, menu
shelf_lights = []
for z in (1.55, 2.05):
    board(s, (2.5, .26, .035), (6.45, D - .13, z), 'walnut')
    shelf_lights.append(strip(s, (5.25, D - .22, z - .004), (7.65, D - .22, z - .004), 14, aim=(0, .5, -1), seen=False))
    x = 5.32
    while x < 7.55:
        k = rnd.random()
        if k < .55:
            for q in range(rnd.randint(1, 3)):
                s.lathe('잔', [(0, 0), (.028, 0), (.040, .075)], (x + .04, D - .13, z + .035 + q * .03), rnd.choice(('ceramic #F1EDE4', 'ceramic matt #7E857A', 'ceramic matt #B0603F')), wall=.003)
            x += .115
        elif k < .8:
            s.cyl('원두 봉투', .10, .20, (x + .06, D - .13, z + .035), edge=.004, mat=rnd.choice(('paper kraft', 'paper #E9E2D4', 'paper #2B2926'))); x += .15
        else:
            vase(s, (x + .07, D - .13, z + .035), rnd.uniform(.18, .28), .11, 'ceramic matt #D3C7B4', rnd.randint(0, 1)); x += .2
s.box('뒤 작업대', 2.6, .60, .90, (6.45, D - .30, 0), mat='walnut'); s.box('뒤 상판', 2.64, .62, .04, (6.45, D - .30, .90), edge=.004, mat='travertine')
s.text('온도', .46, .03, 'Gowun Batang Bold', (2.75, D - .035, 1.98), 'plastic matt #2A211A', edge=.002)
s.text('ONDO COFFEE ROASTERS', .085, .012, 'SemiBold', (2.75, D - .02, 1.74), 'plastic matt #2A211A', track=16, edge=.0008)
wash = [downlight(s, (x, D - .75, H), 60, aim=(x, D, 1.7), cone=60) for x in (2.1, 3.4)]

# right wall: beans for sale
s.box('진열 뒤판', .03, 4.6, 1.5, (W - .015, 7.1, 1.05), edge=.003, mat='walnut')
for z in (1.1, 1.58, 2.06):
    board(s, (.28, 4.6, .03), (W - .16, 7.1, z), 'walnut')
    shelf_lights.append(strip(s, (W - .26, 4.9, z + .42), (W - .26, 9.3, z + .42), 7, aim=(.4, 0, -1), seen=False))
    for i in range(26):
        if rnd.random() < .86:
            c = ('paper kraft', 'paper #E9E2D4', 'paper #2B2926', 'paper #B0603F')[(i // 5 + int(z * 9)) % 4]
            s.loft('원두 봉투', [(0, .12, .075, 6), (.02, .125, .08, 6), (.19, .12, .06, 5), (.235, .12, .012, 6), (.25, .12, .008, 6)], (W - .17, 4.98 + i * .17, z + .03), c, seg=48).rotation_euler.z = math.pi / 2 + rnd.uniform(-.06, .06)

# ceiling: slats over the counter, lamps
for i in range(25):
    board(s, (.045, 6.6, .11), (5.3 + i * .125, 7.6, H - .13), 'walnut', edge=.002)
lamps = [pendant(s, (CX - .1, y, H - .13), 1.38, 'dome', .34, 'plastic matt #2A2622', 46) for y in (4.9, 6.3, 7.7, 9.1)]
lamps += [pendant(s, (1.05, y, H), 1.55, 'globe', .22, power=24) for y in (2.0, 3.6, 5.5, 7.1, 8.9)]
spots = [downlight(s, (x, y, H), 26) for x in (2.8, 4.1) for y in (2.2, 4.6, 7., 9.4)]

plant(s, 'olive', 2.3, (4.35, 10.3, 0), pot='ceramic matt #CFC3AF', seed=5)
plant(s, 'rubber', 1.5, (7.8, 3.2, 0), pot='plaster #CFC3AF', seed=8)
plant(s, 'fern', .55, (.24, 9.95, .45), pot='ceramic matt #8E9A8B')

sun = daylight(s, -62, 38, sun=1.1, sky=.6, garden=False)
view(s, (2.6, -1.1, 1.48), (4.1, D, 1.26), 25, path=[((2.45, .7, 1.45), (4.1, D, 1.30))], ease='even')
day_to_night(s, sun, [lamps, spots, wash, shelf_lights, foot], (.8, 8.6), lift=1.1)
light_offices(s, (3.6, 8.6))
expose(s, .56)
s.render()
