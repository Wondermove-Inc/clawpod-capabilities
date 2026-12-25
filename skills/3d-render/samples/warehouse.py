"""물류센터 흐름도: 입고 → 보관 → 분류 → 출고, 끊김 없이 도는 10초 (홈페이지 첫 화면용). Isometric, soft matt colours, goods really move."""
import math
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import *
from industry import *
from exteriors import boxes
from vehicles import truck
from callouts import callout

BLUE, INK = '#2F6BFF', '#1B2A41'
s = Studio('물류 흐름', '16:9', seconds=10, unit='m')
s.samples = 64
W, D = 34, 18.6
base = [s.plate('바닥판', rrect(W, D, 1.2), .5, (0, .5, -.5), 'plastic matt #F4F6F9', .08), s.plate('바닥', rrect(W - 1.2, D - 1.2, .8), .02, (0, .5, 0), 'plastic matt #E3E8EF', .005)]
wall = 'plastic matt #FFFFFF'
HX = 10.6                                                               # the house: back and left wall, cut low so that one sees in
base += [boxes(s, '벽', [(-HX, 9.0, 0, 13.2, 9.3, 3.4)], wall), boxes(s, '벽', [(-HX - .3, y0, 0, -HX, y1, 3.4) for y0, y1 in ((3.2, 9.3), (-3.4, -.2))] + [(-HX - .3, -.2, 2.9, -HX, 3.2, 3.4)], wall)]
base += [boxes(s, '창', [(x, 8.97, 1.3, x + 2.2, 9.0, 2.6) for x in range(-9, 12, 3)], 'plastic gloss #BFD3F2')]
fl = lambda pts, c='#FFFFFF', w=.10: floor_line(s, pts, w, c, z=.024)
fl([(-8, 1.7), (11, 1.7)]); fl([(-8, 3.1), (11, 3.1)])

# racks
for i, y in enumerate((7.9, 5.9, 4.5)):
    rack(s, 6, 3 if i == 0 else 2, (-6.2, y, .02), w=2.7, d=.95, h=1.35, post=INK, beam=BLUE, seed=i + 3, load=.88)

C = ('cardboard #D9B283', 'cardboard #C99C68', f'plastic matt {BLUE}', 'cardboard #E3C49B')
box = lambda i: carton(s, *((.62, .46, .42), (.5, .42, .5), (.56, .44, .34), (.7, .5, .36))[i % 4], mat=C[i % 4], label=False, tape='#F1E3C8')

# in: lorry on the left, belt into the house; out: sorter with three lanes to the lorry on the right
S, TOP = .8, .7
truck(s, (-15.3 + .6, 1.5 - 2.1, .02), 0, color='#FFFFFF', box=BLUE, accent='#FFFFFF', door=True)
conveyor(s, 7.2, .9, TOP, (-12.0, -.6, .02), kind='belt', speed=S, color='#FFFFFF')
stream(s, box, [(-13.6, -.6), (-4.7, -.6)], 1.6, S, TOP + .02)
s.box('검수 게이트', 1.5, 1.7, 1.9, (-4.55, -.6, .02), r=.12, edge=.05, mat='plastic matt #FFFFFF'); s.box('입구', .06, 1.05, .75, (-5.29, -.6, TOP - .02), edge=.01, mat='plastic matt #22304A'); s.box('띠', 1.53, 1.73, .10, (-4.55, -.6, 1.55), r=.12, edge=.01, mat=f'glow {BLUE} x1.4')
conveyor(s, 15.2, .9, TOP, (-3.9, -.6, .02), kind='belt', speed=S, color='#FFFFFF')
s.box('분류기', 1.5, 1.7, 1.9, (2.9, -.6, .02), r=.12, edge=.05, mat='plastic matt #FFFFFF'); s.box('띠', 1.53, 1.73, .10, (2.9, -.6, 1.55), r=.12, edge=.01, mat=f'glow {BLUE} x1.4')
stream(s, box, [(-4.4, -.6), (11.9, -.6)], 1.6, S, TOP + .02)
for i, x in enumerate((5.2, 7.6, 10.0)):
    conveyor(s, 4.4, .9, TOP, (x, -1.1, .02), turn=-90, kind='roller', speed=S, color='#FFFFFF')
    stream(s, lambda k, i=i: box(k * 3 + i), [(x, -.7), (x, -7.1)], 1.6, S, TOP + .02, start=i * .5)
    s.box('적재 카트', 1.3, 1.5, 1.42, (x, -6.6, .02), edge=.03, mat=(f'plastic matt {BLUE}', 'plastic matt #FFB020', 'plastic matt #17B890')[i])
    s.box('카트 속', 1.14, 1.34, .02, (x, -6.6, 1.425), edge=.0, mat='plastic matt #22304A')
truck(s, (14.9, -4.2, .02), 90, color='#FFFFFF', box='#FFFFFF', accent=BLUE, logo=None)

# packing tables, stacks that wait, robots at their chargers
for i, x in enumerate((-8.6, -5.6, -2.6, .4)):
    s.box('포장대', 2.1, .95, .06, (x, -4.3, .80), edge=.015, mat='plastic matt #FFFFFF'); boxes(s, '다리', [(x + a, -4.3 + b, .02, x + a + .07, -4.3 + b + .07, .80) for a in (-.98, .91) for b in (-.42, .35)], f'plastic matt {INK}')
    s.box('선반', 2.1, .3, .05, (x, -3.97, 1.45), edge=.01, mat='plastic matt #FFFFFF'); boxes(s, '선반 대', [(x + a, -3.9, .86, x + a + .05, -3.85, 1.7) for a in (-1.0, .95)], f'plastic matt {INK}')
    for k in range(3):
        s.put(box(i + k), (x - .62 + k * .66, -4.42, .86), (4, -7, 3)[k])
    s.put(carton(s, .3, .24, .22, mat=C[i % 4], label=False), (x + (-.5, .3, -.1, .5)[i], -3.97, 1.50))
for x in (-12.6, -10.9, 1.6):
    pallet(s, (x, -7.0, .02), 0)
    for k in range(8 if x < 0 else 4):
        s.put(carton(s, .5, .5, .42, mat=C[(k + int(x)) % 4], label=False), (x + (k % 2 - .5) * .52, -7.0 + (k // 2 % 2 - .5) * .52, .17 + (k // 4) * .425))
for x in (-6.8, -5.0, -3.2):
    s.box('충전기', .5, .25, .9, (x, -7.75, .02), edge=.04, mat='plastic matt #FFFFFF'); s.box('충전 표시', .22, .01, .08, (x, -7.88 + .0, .70), edge=.003, mat='glow #17B890 x2')
    s.put(amr(s, color='#FFFFFF', accent=BLUE, w=1.25, d=.95, h=.32), (x, -6.8, .024), 90)

# robots carry pallets round the aisle, one every 5 seconds
loop = [(-7.6, 2.4), (11.4, 2.4), (11.4, 1.15), (-7.6, 1.15), (-7.6, 2.4)]
P = [Vector(p) for p in run([(*p, 0) for p in [(0, 2.4)] + loop[1:] + [(0, 2.4)]], .6)]
way = np.concatenate([[0], np.cumsum([(b - a).length for a, b in zip(P, P[1:])])])
for i in range(4):
    a = amr(s, color='#FFFFFF', accent=BLUE, w=1.25, d=.95, h=.32)
    if i % 2 == 0:
        q = pallet(s, (0, 0, .32), w=1.0, d=.9); q.parent = a
        for k in range(4):
            c = s.put(carton(s, .46, .41, .40, mat=C[(k + i) % 4], label=False), ((k % 2 - .5) * .48, (k // 2 - .5) * .43, .466)); c.parent = a
    at_ = lambda t, i=i: ((t / 10 + i / 4) % 1) * way[-1]
    pos = lambda u: Vector([np.interp(u % way[-1], way, [p[k] for p in P]) for k in range(3)])
    s.follow(a, 'location', lambda t, at_=at_: pos(at_(t)) + Vector((0, 0, .024)))
    def yaw(t, at_=at_):
        d = pos(at_(t) + .05) - pos(at_(t) - .05)
        r = math.atan2(d.y, d.x)
        return (0, 0, r if r > -2.5 else r + 2 * math.pi)
    s.follow(a, 'rotation_euler', yaw)

s.stage('colour', base, color='#DCE6F5')
s.camera(base, turn=38, up=33, fill=.93, place=(.5, .47), flat=True)
for w, sub, at, to in (('입고', '하차 후 바로 검수', (.10, .905), (-14.9, -.6, 3.3)), ('보관', '랙 60칸 자동 배정', (.60, .925), (-.8, 7.9, 4.2)), ('분류', '권역별 3개 라인', (.50, .10), (7.6, -5.9, 1.46)), ('출고', '당일 18시 마감', (.86, .70), (14.9, -3.4, 3.3))):
    callout(s, to, w, sub, at, size=.036, color=INK, accent=BLUE)
s.render()
