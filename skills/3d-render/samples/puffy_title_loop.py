"""풍선 글자 (3초 반복): 글자가 차례로 뛴다. Inflated letters, a loop without a jump."""
import math
import os
import random
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio
s = Studio('몽글빵집', '1:1', seconds=3)                       # loops: first and last frame meet

C = ['#FF5C8A', '#FFC93C', '#FF8A3D', '#7ED957']
top = s.text('몽글몽글', 100, font='Jua', puffy=.36, at=(0, 0, 118), letters=True, track=4)
for o, c in zip(top, C): s.paint(o, 'plastic gloss ' + c)
low = s.text('빵집', 168, font='Jua', puffy=.36, at=(0, -20, -52), letters=True, mat='plastic gloss #FFF3DC', track=2)

# a wave runs through the letters once per loop: squash first, then the hop, then it settles
def hop(o, k, h=26):
    e = lambda t, w=.95: ((t - k) % 3) / w
    def up(t):
        u = e(t)
        return 0 if u >= 1 else h * math.sin(math.pi * min(1, max(0, (u - .16) / .5))) if u < .66 else -h * .10 * math.sin(math.pi * (u - .66) / .34)
    def sq(t):
        u = e(t)
        return 1 - .16 * math.sin(math.pi * u / .16) if u < .16 else 1 + .10 * math.sin(math.pi * (u - .16) / .5) if u < .66 else 1 - .10 * math.sin(math.pi * (u - .66) / .34) if u < 1 else 1
    z, base = o.location.z, o.location.copy()
    half = s.size(o)[2] / 2
    s.follow(o, 'scale', lambda t: (2 - sq(t), 2 - sq(t), sq(t)))
    s.follow(o, 'location', lambda t: (base.x, base.y, base.z + (up(t) - half * (1 - sq(t))) * s.u))
for i, o in enumerate(top): hop(o, .1 + .16 * i)
for i, o in enumerate(low): hop(o, 1.0 + .2 * i, 34)

# buns and sugar balls around, floating
rnd = random.Random(3)
for i in range(26):
    a, r = i * 2.4, rnd.uniform(245, 350)
    d = rnd.uniform(16, 58)
    b = s.ball(f'방울 {i}', d, (r * math.cos(a), rnd.uniform(70, 230), 70 + r * .92 * math.sin(a) - d / 2), 'plastic gloss ' + (C + ['#FFF3DC'])[i % 5])
    s.hover(b, up=rnd.uniform(5, 14), cycles=1, phase=rnd.random())
word = s.group('글자', *top, *low, at=(0, 0, 0))
s.hover(word, tilt=2.4)

s.stage('colour', word, color='#3E5CF0', floor='backdrop #3E5CF0', wall='backdrop #3E5CF0')
s.remove(s.stage_parts.pop(0))                              # no floor: the letters float before the wall
s.camera(word, lens=70, up=2, fill=.80, fstop=5.6, focus=low)
s.render()
