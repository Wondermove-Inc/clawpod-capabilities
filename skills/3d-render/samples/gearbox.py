"""유성 감속기: 분해도 → 맞물림 → 완성품 (11.5초). Exploded view with labels, gears turning in their true ratio, end card."""
import math
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import *
from technical import bearing, bolt, bush, explode, extent, gear, phase, planetary, prism, ring_gear, shaft
from callouts import callout, caption

s = Studio('감속기', '16:9', seconds=11.5, fps=30)
s.samples = 48
ZS, ZP, ZR, M = 18, 27, 72, 1.5                                   # teeth; ratio 1 + 72/18 = 5
body, dark = 'aluminium blasted #C9CDD1', 'aluminium blasted #2E3338'

# motor side
sq = [(-70, -70, 18), (70, -70, 18), (70, 70, 18), (-70, 70, 18)]
flange = s.plate('모터 플랜지', sq, 20, mat=dark, edge=1, holes=[circle(74)] + [circle(9, (x, y)) for x in (-57, 57) for y in (-57, 57)])
lip = bush(s, '단', 74, 118, 8, (0, 0, 20), dark)
motor = s.group('모터 플랜지', flange, lip, at=(0, 0, 0))
# sun
sg = gear(s, '선 기어', ZS, M, 28, at=(0, 0, 30), helix=0)
ss = shaft(s, '입력축', [(16, 9), (20, 34)], (0, 0, 19))
cl = shaft(s, '클램프', [(44, 15)], (0, 0, 4))
clamp = bolt(s, 6, 20, 'socket', (15, 0, 0)); s.put(clamp, at=(15.5, -17, 11), turn=(90, 0, 0))
collar = s.group('클램프', cl, clamp, at=(0, 0, 0))
sun = s.group('선 기어', sg, ss, collar, at=(0, 0, 0))
# ring
ring = ring_gear(s, '링 기어', ZR, M, 40, 140, (0, 0, 27), 'steel satin #77797D', holes=8, hole_d=6.6, hole_r=64)
s.put(ring, turn=10)                                              # two teeth on: holes under the bolts
# carrier with planets
cd = [circle(100, n=160)] + [circle(16, (32 * math.cos(a), 32 * math.sin(a)), 48) for a in (math.pi / 3, math.pi, -math.pi / 3)]
plate_ = prism(s, '캐리어 판', cd[0], 9, cd[1:], (0, 0, 61), chamfer=(.6, .6))
out = shaft(s, '출력축', [(60, 5), (45, 20), (36, 14), (32, 52)], (0, 0, 70), key=(42, 42))
arms = [s.cyl('핀', 11, 34, (33.75 * math.cos(a), 33.75 * math.sin(a), 29), edge=.8, mat='steel') for a in (0, 2 * math.pi / 3, 4 * math.pi / 3)]
carrier = s.group('캐리어', plate_, out, *arms, at=(0, 0, 0))
planets = []
for k in range(3):
    a = 120 * k
    x, y = 33.75 * math.cos(math.radians(a)), 33.75 * math.sin(math.radians(a))
    g = gear(s, '유성 기어', ZP, M, 26, 18, key=False)
    needles = s.ring(s.cyl('니들', 3, 24, (0, 0, 0), edge=.3, mat='chrome'), 13, 7.1)
    for n in needles:
        n.location.z = 1 * s.u
    p = s.group('유성 기어', g, *needles, at=(0, 0, 0))
    s.put(p, (x, y, 31), phase(ZS, 0, ZP, a))
    planets.append(p)
s.deps()
for p in planets:
    w = p.matrix_world.copy(); p.parent = carrier; p.matrix_parent_inverse = carrier.matrix_world.inverted(); p.matrix_world = w
# output side
big = bearing(s, 45, 85, 19, (0, 0, 75), '출력 베어링')
house = s.lathe('출력 하우징', [(42.6, 68), (69.4, 68), (70, 68.6), (70, 80), (69, 81), (56, 81, 4), (52, 100, 5), (45, 102), (44.4, 102.6), (44.4, 107), (43.8, 107.6), (28, 107.6), (28, 99), (34, 99), (34, 95), (42.6, 95), (42.6, 68)], mat=body)
s.cut(house, s.ring(s.cyl('h', 6.8, 30, (0, 0, 60), edge=0), 8, 64, 60, start=10))
seal = bush(s, '오일 실', 36.2, 55.6, 7, (0, 0, 100.4), 'rubber #D9481C', edge=.8)
bolts = s.ring(bolt(s, 6, 45), 8, 64, 81, start=10)
s.spin(bpy.data.objects[big['cage']], 1 * .41)
for o in big.children:
    if '내륜' in o.name: s.spin(o, 1)
unit = s.group('감속기', motor, sun, ring, carrier, big, house, seal, *bolts, at=(0, 0, 0))
planetary(s, sun, planets, carrier, ZS, ZR, turns=10)
s.put(unit, at=(0, 0, 70), turn=(0, 90, 0))
s.deps()
order = [motor, sun, ring, planets, carrier, big, house, seal, bolts]
CUT, CUT2 = 6.6, 9.4
explode(s, order, [19, 34, 19, 19, 19, 19, 19, 19], open=(1.3, 3.8), close=CUT, still=2, overlap=.6)
s.jump(unit, CUT, deg=180)
s.jump(unit, CUT2, deg=-180)
for part in (motor, collar):
    for o in s.tree(part):
        s.follow(o, 'hide_render', lambda t: CUT <= t < CUT2)

wide = extent(s, unit, 5.5)
s.stage('soft', wide, color='#CBCDCF', power=.88)
s.camera(unit, lens=70, turn=40, up=17, fill=.66, time=(0, 3.1), to={'thing': wide, 'fill': .86, 'turn': 31})
s.camera(extent(s, ring, 8), lens=85, turn=52, up=12, fill=.9, place=(.69, .5), time=(CUT, CUT2), to={'turn': 45, 'fill': .98}, ease='even')
s.camera(unit, lens=70, turn=42, up=15, fill=.6, time=(CUT2, 11.5), place=(.62, .5), to={'turn': 38, 'fill': .63}, ease='land')
on = lambda i: (3.7 + i * .14, CUT)
callout(s, (motor, (0, 40, 42)), '모터 플랜지', 'AL6061 · 흑색 아노다이징', (.06, .92), on(0))
callout(s, (sg, (-9, -6, 4)), '선 기어 18T', '입력축 일체형', (.12, .24), on(1))
callout(s, (ring, (0, 0, 66)), '링 기어 72T', 'SCM440 · 질화 열처리', (.30, .92), on(2))
callout(s, planets[0], '유성 기어 27T', '3개로 하중 분산', (.34, .24), on(3))
callout(s, carrier, '캐리어 · 출력축', '일체 가공', (.50, .82), on(4))
callout(s, (house, (0, -45, -50)), '출력 하우징', 'IP65', (.66, .14), on(5))
caption(s, '감속비 5 : 1', (.06, .80), .062, time=(CUT + .3, CUT2))
caption(s, '선 기어가 다섯 번 돌면 출력축이 한 번 돕니다', (.06, .735), .026, font='Medium', time=(CUT + .5, CUT2))
caption(s, '한서정밀', (.07, .55), .03, font='SemiBold', color='#D9481C', track=2, time=(CUT2 + .3, 99))
caption(s, 'HPR-140', (.07, .455), .085, time=(CUT2 + .45, 99))
caption(s, '정밀 유성 감속기 · 정격 토크 210 Nm', (.07, .395), .026, font='Medium', time=(CUT2 + .6, 99))
s.render()
