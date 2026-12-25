"""경제 코너 오프닝 (7초): 숫자 드럼이 오늘 지수로 멈춘다. Rolling figure, title, rising bars."""
import math
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio
import broadcast as bc
s = Studio('경제 오프닝', '16:9', seconds=7)

# the figure of the day rolls in on drums, then the title plate closes over it
od = bc.odometer(s, '2,847.31', 150, (.0, 3.0), start='1,906.58')
s.stage('dark', od, color='#0A1A3A')
s.lights['key'].data.energy *= 1.8
for k in ('edge', 'edge 2'): s.lights[k].data.energy *= .45
bars = []
for i in range(34):                                            # a chart made of light bars stands behind
    h = 160 + 15 * i + 70 * math.sin(i * .9) + 40 * math.sin(i * 2.3)
    b = s.box(f'막대 {i}', 30, 30, h, (-1130 + i * 66, 900, 0), edge=3, mat='plastic gloss #123A8C' if i < 33 else 'glow #FF8A3D x3')
    s.grow(b, (.3 + i * .045, 1.3 + i * .045), frm=(1, 1, .02), ease='heavy'); bars.append(b)
s.camera(od, lens=50, turn=-26, up=4, fill=.98, fstop=4, time=(0, 2.2), to={'turn': -8, 'fill': .9}, ease='even')
s.camera(od, lens=40, turn=16, up=10, fill=.58, place=(.5, .62), fstop=8, time=(2.2, 7), to={'turn': 0, 'fill': .52}, ease='land')
s.title('경제 한 장', (.5, .19), 13, '#FFFFFF', 'ExtraBold', time=(3.3, 7), track=1)
s.title('12월 25일 금요일  오늘의 숫자로 읽는 시장', (.5, .11), 4, '#FFB37A', 'SemiBold', time=(3.55, 7))
s.render()
