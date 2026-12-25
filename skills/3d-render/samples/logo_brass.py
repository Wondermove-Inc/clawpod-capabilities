"""건설사 로고 (6초): 보 네 개가 모여 가운데를 만든다. Brass letters on stone, light runs across."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio
s = Studio('한복판건설 로고', '16:9', seconds=6)

# 한복판 = right in the middle: four beams close to a square, a ball settles in its centre
wall = s.box('벽', 6000, 60, 3600, (0, 60, -1800), mat='basalt #34373C', edge=.5)
A, T, B = 250, 44, 'brass satin'
beams = []
for i in range(4):
    b = s.plate(f'보 {i}', [(-A / 2, A / 2 - T), (A / 2 - T - 5, A / 2 - T), (A / 2 - T - 5, A / 2), (-A / 2, A / 2)], 40, mat=B, edge=2)
    beams.append(s.put(b, at=(0, 28, 150), turn=(90, -90 * i, 0)))
ball = s.ball('구', 92, mat=B); s.put(ball, at=(0, -4, 104))
L = s.text('한복판건설', 112, 26, 'ExtraBold', (0, 28, -118), B, letters=True, edge=1.6, track=5)
sub = s.text('사람이 모이는 한가운데를 짓습니다', 34, 5, 'SemiBold', (0, 28, -182), B, edge=.5, track=3)
G = s.group('로고', *beams, ball, *L, sub, at=(0, 0, 0))

s.subject(G)
s.world('#8FA3C0', .05)
s.softbox('wash', -24, 62, 1.7, (2.6, .6), .9, 'sun', 'strip')
s.softbox('run', -75, 10, 1.7, (.5, 2.2), 1.5, 'sun', 'strip')
s.softbox('low', 68, -20, 2., (1.4, .5), .35, 'cool')
s.softbox('face', 0, 34, 2.6, (3., .9), .5, fade='down')
s.tone('film'); s.finish(bloom=.10)

for i, (b, d) in enumerate(zip(beams, ((-1, 0), (0, 1), (1, 0), (0, -1)))):      # each beam slides along the wall into the corner of the last
    s.move(b, (.05 + .17 * i, 1.35 + .17 * i), frm=(d[0] * 900, 0, d[1] * 700), ease='heavy')
s.move(ball, (1.25, 2.35), frm=(0, -420, 0), ease='heavy'); s.grow(ball, (1.25, 1.9), ease='land')
s.one_by_one(L, 1.75, .08, 1.0, s.move, frm=(0, -40, -30), ease='heavy')
s.one_by_one(L, 1.75, .08, 1.0, s.turn, frm=(80, 0, 0), ease='heavy')
for i, o in enumerate(L): s.show(o, 1.75 + .08 * i)
s.show(sub, 2.7); s.grow(sub, (2.7, 3.5), frm=(.94, 1, .94), ease='land')
s.light_move('run', (.2, 4.4), turn=(-80, 34), power=(1, .75), ease='even')
s.camera(G, lens=60, turn=-20, up=-5, fill=.80, fstop=0, time=(0, 6), to={'turn': 0, 'up': 0, 'fill': .66}, ease='land')
s.render()
