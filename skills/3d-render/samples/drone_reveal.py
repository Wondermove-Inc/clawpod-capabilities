"""드론 공개 영상: 어둠 속 윤곽 → 이륙 → 제원 (9초). Dark set, long strip lights, propellers that blur, a take-off with weight."""
import math
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import *
from technical import extent
from vehicles import drone
from callouts import caption

s = Studio('드론 공개', '16:9', seconds=9, fps=24, unit='m')
s.samples = 64
d = drone(s, color='#8E9398', dark='#1B1D20')
lo = s.bounds(d)[0][2]
s.put(d, (0, 0, -lo))
C1, C2 = 2.7, 6.0

# propellers: still, then up to speed; the drone leans, lifts, overshoots a little and hangs in the air
def angle(t, top=.41):                                                  # turns a frame at full speed: blurred, never a wheel that stands still
    a, b = C1 + .1, C1 + 1.1
    w = top * s.fps
    k = min(1, max(0, (t - a) / (b - a)))
    return w * ((b - a) * k ** 3 / 3 + max(0, t - b)) * 2 * math.pi
for i, n in enumerate(d['props']):
    p = bpy.data.objects[n]
    base, sg = p.rotation_euler.z, 1 if i % 2 else -1
    s.follow(p, 'rotation_euler', lambda t, base=base, sg=sg: (0, 0, base + sg * angle(t)))
    for o in s.parts(p):
        o.cycles.use_motion_blur, o.cycles.motion_steps = True, 5
s.move(d, (C1 + .85, C1 + 2.7), by=(0, 0, .30), ease='heavy')
s.turn(d, (C1 + .85, C1 + 1.5), deg=(7, -3, 0), ease='even'); s.turn(d, (C1 + 1.4, C1 + 2.9), deg=(-7, 3, 0), ease='settle')
s.hover(d, .006, 1.1, cycles=4)
g = bpy.data.objects[d['gimbal']]
s.turn(g, (.4, 1.9), deg=(-16, 0, 14), ease='windup'); s.turn(g, (C1 + 1.0, C1 + 2.2), deg=(16, 0, -14), ease='glide')

s.stage('dark', [d, *extent(s, d, 6.5)], color='#0A0B0D', floor=s.mat('plastic matt #101114', Roughness=.5, Specular_IOR_Level=.16, bump=0))
s.softbox('스윕', -60, 30, 1.6, (.25, 2.2), 1.5, fade='strip')              # a strip of light that travels over the body in the first shot
s.light_move('스윕', (.1, 2.6), turn=(-150, 60), ease='even')
s.show(s.lights['스윕'], 0, C1)
s.light_move('key', (.9, 2.6), power=(.12, 1.0), ease='even')
s.light_move('top', (.7, 2.6), power=(.15, 1.0), ease='even')
s.camera(d, lens=85, turn=-34, up=11, fill=1.25, place=(.58, .47), time=(0, C1), to={'turn': -22, 'up': 13, 'fill': 1.32}, ease='even', fstop=5.6, focus=g)
s.camera(extent(s, d, 4.6), lens=50, turn=28, up=5, fill=.58, place=(.5, .46), time=(C1, C2), to={'turn': 6, 'up': 7, 'thing': extent(s, d, 6.2), 'fill': .60}, ease='even', fstop=8)
s.camera(extent(s, d, 7), lens=70, turn=-30, up=18, fill=.60, place=(.66, .53), time=(C2, 9), to={'turn': -24, 'fill': .63}, ease='land', fstop=11)
W = '#F2F4F6'
caption(s, 'HX-4', (.06, .56), .13, W, 'ExtraBold', time=(C2 + .35, 99))
caption(s, '산업 현장 점검 드론', (.063, .49), .036, W, 'Medium', time=(C2 + .5, 99))
for i, (a, b) in enumerate((('48분', '비행 시간'), ('IP55', '비와 먼지'), ('3 cm', '영상 해상도 @ 60 m'))):
    caption(s, a, (.063 + i * .115, .355), .046, '#FF6A33', 'Bold', time=(C2 + .8 + .14 * i, 99)); caption(s, b, (.063 + i * .115, .318), .02, W, 'Medium', time=(C2 + .85 + .14 * i, 99))
s.render()
