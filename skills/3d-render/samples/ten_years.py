"""창립 10주년: 천에 덮인 숫자. 천이 위로 걷히면 금빛 10이 드러난다. 덮인 모습에서 이미 숫자가 짐작되고, 천은 진짜로 계산된 움직임이다."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio
from callouts import caption
from effects import cloth, sheet

s = Studio('창립10주년', '16:9', seconds=6.8, fps=24)
foot = s.box('좌대', 430, 190, 34, r=60, edge=5, mat='granite polished #2A2024')
ten = s.text('10', 270, 78, font='Pretendard Black', at=(0, 39, 34), mat='gold satin', edge=7, track=-2)
lo, hi = s.bounds(ten)
ten.location.x -= (lo[0] + hi[0]) / 2 * s.u
veil = sheet(s, '천', 740, 640, (0, 20, 322), s.mat('silk #6E0A1E', Roughness=.48, Specular_IOR_Level=.22), parts=105)
# Two hands behind the plinth hold the back hem; from 1.2 s they draw it up and away over the back.
hold = lambda x, y, z: y > 330 and min(abs(x - c) for c in (-190, 190)) < 26


def pull(t, p):
    u = min(1.4, max(0., (t - 1.2) / 1.9))                              # goes on until the cloth has left the picture
    k = u * u * (1.6 - .6 * u)
    q = p.copy()
    q[:, 1] = 190 + 700 * k
    q[:, 2] = 20 + 900 * k ** .8
    return q


cloth(s, veil, [ten, foot], 'silk', like=1.8, settle=2., pin=hold, pull=pull, floor=0, thick=.8)
s.show(veil, 0, 3.6)
s.stage('dark', [ten, foot], color='#3A0D16')
for name in ('edge', 'edge 2'):
    s.lights[name].data.energy *= .35
s.softbox('정면', -34, 26, 2.4, (1.8, 1.8), .62, 'sun', 'left')
s.light_move('정면', (1.2, 5), turn=(-52, -20))
s.camera([ten, foot], lens=75, up=8, turn=-20, fill=.60, place=(.5, .46), to={'turn': 6, 'fill': .72, 'place': (.5, .54)}, ease='even')
caption(s, '함께 걸어온 10년, 고맙습니다', (.5, .115), .055, '#F3DFC0', 'Nanum Myeongjo ExtraBold', time=(3.7, 99), align='center')
caption(s, '한결건설(가상) 창립 10주년', (.5, .055), .028, '#C9A98C', 'Medium', time=(4.0, 99), align='center')
s.samples = 40
s.render()
