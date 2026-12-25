"""가입자 100만 돌파: 바닥에 흩어진 구슬 수천 개가 떠올라 숫자를 만든다. 효과 하나가 이야기 하나를 한다: 한 사람 한 사람이 모여 100만."""
import math
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio
from callouts import caption
from effects import swarm
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

s = Studio('백만돌파', '16:9', seconds=7, fps=24)
word = s.text('100만', 150, 20, font='Pretendard Black', at=(0, 0, 0), track=2)
lo, hi = s.bounds(word)
tree = BVHTree.FromObject(word, s.deps())
D, rng = 3.5, np.random.default_rng(3)
# places in the word: close packing, two layers deep
P = []
for k, y in enumerate((-4.6, -1.6)):
    for j, z in enumerate(np.arange(lo[2] + D * .55, hi[2], D * .87)):
        for x in np.arange(lo[0] + D * .55 + (j + k) % 2 * D / 2, hi[0], D):
            hit = tree.find_nearest(Vector((x, 0, z)) * s.u)
            q = word.matrix_world.inverted() @ (Vector((x, -60, z)) * s.u)
            if word.ray_cast(q, (0, 1, 0))[0]:
                P.append((x, y, z))
s.remove(word)
P = np.array(P) + rng.normal(0, .12, (len(P), 3))
n = len(P)
ang, r = rng.random(n) * 2 * math.pi, 40 + 330 * np.sqrt(rng.random(n))
A = np.stack([r * np.cos(ang), 30 + r * np.sin(ang) * .62, np.full(n, D / 2)], 1)      # lying around
near = np.abs(P[:, 0] - lo[0]) / (hi[0] - lo[0])
t0 = .7 + 1.7 * near + .55 * rng.random(n)                          # the word is written from left to right
span = 1.25 + .5 * rng.random(n)
spin = rng.normal(0, 1, (n, 3))


def where(t):
    u = np.clip((t - t0) / span, 0, 1)
    e = u * u * u * (u * (6 * u - 15) + 10)
    e = e + .035 * np.sin(np.pi * np.clip((t - t0 - span) / .4 + 1, 0, 2)) * (u >= 1) * np.exp(-6 * np.clip(t - t0 - span, 0, 9))
    p = A * (1 - e[:, None]) + P * e[:, None]
    lift = np.sin(math.pi * u) ** 1.2
    p[:, 2] += lift * (46 + 30 * near)
    p[:, 1] -= lift * 46
    p[:, 0] += lift * 16 * np.sin(5 * u + ang)
    return p


tones = ['#FF5A36'] * 5 + ['#FF7D4F'] * 3 + ['#FFA488', '#FFB79F']
beads = [s.ball(f'구슬{i}', D * .985, mat=f'plastic gloss {c}') for i, c in enumerate(tones)]
swarm(s, '구슬들', beads, where, pick=rng.integers(0, len(beads), n))
print('·', n, 'beads')
f = s.box('화면', hi[0] - lo[0], 30, hi[2], (0, 0, 0))
s.stage('soft', f, color='#F3E8DF')
s.camera(f, lens=60, up=9, turn=-16, fill=.80, place=(.5, .52), to={'turn': 6, 'fill': .74, 'up': 6}, ease='even', fstop=0)
s.remove(f)
caption(s, '가입자 100만 명, 고맙습니다', (.5, .09), .06, '#2A1C17', 'Bold', time=(4.6, 99), align='center')
s.samples = 40
s.render()
