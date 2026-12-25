"""시공 순서: 건축 모형처럼 받침 위에서 한 층씩 올라간다 (10초). Every storey is frame first, then its skin; the crane lifts for each of them. No surroundings to fake: a model on a table looks right."""
import math
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import *
from spaces import board, tree
from exteriors import *
from vehicles import car, truck
from callouts import caption

s = Studio('시공 순서', '16:9', seconds=10, fps=24, unit=.01)               # a model 1:100: one metre is one centimetre, so wood grain and depth of field are a model's
s.samples = 48
N, INK, ACCENT = 6, '#1D2126', '#E8642A'
T0, STEP = 1.1, .62                                                      # first storey, seconds per storey
b = building(s, 30, 16, N, at=(0, 2, 0), style='grid', slab='concrete #D2CFC9')
for k, f in enumerate(b['floors']):
    t = T0 + k * STEP
    for o, (dt, h) in zip(f['frame'].children, ((0, 0), (.28, 7), (.05, 0))):      # columns and core grow, the slab comes down on them
        s.show(o, t + dt)
        s.move(o, (t + dt, t + dt + .6), frm=(0, 0, h), ease='heavy') if h else s.grow(o, (t + dt, t + dt + .5), frm=(1, 1, .02), ease='land')
    t2 = T0 + 2.2 + k * .56                                             # the skin follows three storeys behind
    for i, o in enumerate(f['skin'].children):
        s.show(o, t2 + .04 * i)
        s.move(o, (t2 + .04 * i, t2 + .04 * i + .7), frm=(0, -2.2, 0), ease='land')
TOP = T0 + 2.2 + N * .56
s.show(b['roof'], TOP - .1); s.move(b['roof'], (TOP - .1, TOP + .7), frm=(0, 0, 5), ease='heavy')
END = TOP + .6

# the base of the model: a slab of wood with the ground on it
base = [board(s, (62, 44, 2.0), (0, -2, -2.6), 'oak', edge=.12), s.box('땅', 61, 43, .6, (0, -2, -.6), edge=.08, mat='plaster #E9E5DD')]
pit = s.box('터', 40, 25, .02, (0, 2, .01), edge=0, mat='limestone #B98F64'); s.show(pit, 0, END - .6)
found = s.box('기초', 32, 18, .05, (0, 2, .035), edge=.01, mat='concrete #C9C6C0'); s.grow(found, (.2, 1.1), frm=(.02, 1, 1), ease='heavy')
base += [s.box('차도', 61, 8, .03, (0, -17.5, 0), edge=0, mat='asphalt #6A6B6E'), boxes(s, '선', [(x, -17.57, .03, x + 3, -17.43, .036) for x in range(-29, 28, 6)], 'plastic matt #F2F0EA')]
floor_ = paving(s, 52, 7.4, (0, -9.6, .05), mat='granite #CBC6BC'); s.show(floor_, END - .7)

# the garden comes at the end, piece after piece
late = [s.put(tree(s, 6.5, seed=1 + i % 3, dense=.6, leaf='#7C9455'), (x, y, 0), i * 71, .85 + .1 * (i % 3)) for i, (x, y) in enumerate(((-24, -10), (-13, -11), (13, -11), (24, -10), (-25, 2), (25, 1), (-24, 13), (24, 13), (-12, 16), (0, 16.5), (12, 16)))]
late += [hedge(s, 7, .9, .7, (x, -8.2, 0), seed=3) for x in (-6.5, 6.5)] + [s.box('잔디', 9, 24, .12, (x, 5, 0), edge=.05, mat='felt #8FA065') for x in (-24.5, 24.5)]
late += [s.group('벤치', board(s, (2.0, .45, .07), (x, -10.6, .42), 'walnut', edge=.006), s.box('다리', 1.6, .36, .42, (x, -10.6, 0), edge=.01, mat='granite #8C8983')) for x in (-3.2, 0, 3.2)]
late += [s.put(car(s, paint=c), (x, y, .03), a) for x, y, a, c in ((-17, -15.6, 180, 'car #F0EEEA'), (8, -19.4, 0, f'car {ACCENT}'), (19, -15.6, 180, 'car #3A3D40'))]
for i, o in enumerate(late):
    s.show(o, END - .7 + i * .04); s.grow(o, (END - .7 + i * .04, END + .4 + i * .04), frm=.02, ease='settle')

# the site: crane, scaffold, fence, lorry; gone when the skin is closed
c = crane(s, 31, 26, (20.5, 12, 0), color=ACCENT)
top, hook = bpy.data.objects[c['top']], bpy.data.objects[c['hook']]
top.rotation_euler.z = math.radians(196)
for k in range(N):
    t = T0 + k * STEP
    s.turn(top, (t - .36, t + .26), deg=(-34 if k % 2 else 34), ease='glide')
s.move(hook, (T0, T0 + N * STEP), by=(-4, 0, 8), ease='even')
sc = scaffold(s, 30, 20, (0, 11.6, 0)); s.grow(sc, (T0 + .8, T0 + N * STEP), frm=(1, 1, .02), ease='even'); s.show(sc, T0 + .8, END - .9)     # climbs with the storeys
site = [c, truck(s, (-17, -9.6, 0), 180, box='#F4F3F0', accent=ACCENT)]
site += [s.box('자재', 2.4, 1.2, .9, (-23, -2 + i * 2.2, 0), edge=.02, mat=m) for i, m in enumerate(('plywood', 'steel satin #8D9094', 'plastic matt #D8DADC'))]
site += [s.box('펜스', 1.95, .08, 1.9, (x, -12.9, 0), edge=.01, mat='plastic matt #FFFFFF') for x in range(-24, 25, 2)] + [s.box('띠', 1.95, .09, .3, (x, -12.9, 1.3), edge=.005, mat=f'plastic matt {ACCENT}') for x in range(-24, 25, 2)]
for o in site:
    s.show(o, 0, END - .9)

whole = [*base, b['roof']]
s.stage('soft', whole, color='#D5CEC3', power=.9)
s.camera([*whole, c], lens=75, turn=-38, up=22, fill=.93, place=(.56, .47), fstop=11, to={'thing': whole, 'turn': -24, 'up': 15, 'fill': .90}, ease='even')
for i, (w, sub, t0, t1) in enumerate((('01 기초', '2월 – 4월', .3, 1.4), ('02 골조', '4월 – 9월', 1.6, 4.0), ('03 외장', '7월 – 12월', 4.2, END - .6), ('04 준공', '2월, 착공 12개월 만에', END - .3, 99))):
    caption(s, w, (.055, .86), .062, INK, time=(t0, t1)); caption(s, sub, (.055, .805), .03, INK, 'Medium', time=(t0 + .15, t1))
s.render()
