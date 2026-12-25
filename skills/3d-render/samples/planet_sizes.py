"""행성의 크기(교육용): 여덟 행성을 같은 배율로 나란히 세운다. 지름과 자전축 기울기는 실제 값, 거리는 실제와 다르다고 적는다."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio
from callouts import caption
from science import PLANETS, planet, stars

s = Studio('행성크기', '16:9')
K = 1 / 1000                                                        # 1 studio unit = 1,000 km, for every planet
NAMES = ['수성', '금성', '지구', '화성', '목성', '토성', '천왕성', '해왕성']
x, X, all_ = 0, {}, []
for n in NAMES:
    GAP = 27 if n in NAMES[:3] else 16
    r = PLANETS[n][0] * K * (2.27 if n == '토성' else 1)            # 토성 with its rings
    x += r
    X[n] = x
    all_.append(planet(s, n, 2 * PLANETS[n][0] * K, (x, 0, 0)))
    x += r + GAP
sun = planet(s, '태양', 2 * PLANETS['태양'][0] * K, (-PLANETS['태양'][0] * K - 34, 60, 0))
frame = s.box('화면', x + 44, 10, 150, (x / 2 - 22, 0, -75))
s.subject(frame)
s.world('#0F131E', .7)
stars(s, frame, 420, seed=9)
s.sun(-44, 14, 1.5, 'white', .5)                                     # the light comes from the side of the sun
s.tone('film')
s.finish(bloom=.35)
s.camera(frame, lens=120, up=4, turn=0, fill=1.0, place=(.5, .5), fstop=0)
s.remove(frame)
for n, p in zip(NAMES, all_):
    small = n in NAMES[:4]
    u = (X[n] + 44) / (x + 44)
    caption(s, n, (u, .235 if not small else .36), .032, '#FFFFFF', 'Bold', align='center')
    caption(s, f'{2 * PLANETS[n][0]:,.0f} km', (u, .195 if not small else .325), .02, '#A9B6C8', 'Medium', align='center')
caption(s, '행성의 크기', (.07, .87), .07, '#FFFFFF', 'ExtraBold')
caption(s, '지름은 실제 비율, 행성 사이의 거리는 실제와 다름', (.07, .82), .026, '#A9B6C8', 'Medium')
s.samples = 256
s.render()
