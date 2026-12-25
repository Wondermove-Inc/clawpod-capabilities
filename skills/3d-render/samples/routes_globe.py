"""취항 노선: 지구본이 한국에서 출발해 돌고, 노선이 가까운 곳부터 차례로 그려진다. 좌표는 실제 공항, 길은 가장 짧은 길(대권)."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio
from mathutils import Matrix
from callouts import callout, caption
from data3d import arc, globe, on_globe
from effects import along, draw
import math

ICN = (37.46, 126.44)
CITIES = [('도쿄', 35.55, 139.78), ('싱가포르', 1.36, 103.99), ('시드니', -33.95, 151.18), ('밴쿠버', 49.19, -123.18), ('로스앤젤레스', 33.94, -118.41)]
D = 200
LABEL = [(.33, .86), (.80, .58), (.285, .40), (.71, .17), (.85, .82), (.845, .67)]
s = Studio('취항노선', '16:9', seconds=10, fps=24)
g = globe(s, D, sea='#1C4468', land='#EFE8DA', marked='KOR', accent='#FF5A3C')
g.rotation_mode = 'ZYX'
g.rotation_euler = (math.radians(14), 0, math.radians(-138))
s.turn(g, (1.0, 9.4), (0, 0, -30), ease='even')
pins = []
for i, (name, lat, lon) in enumerate([('인천', *ICN), *CITIES]):
    a = i and 1.0 + 1.15 * i
    p = s.ball(name, 4.6 if i else 6., mat='plastic gloss #FF5A3C' if not i else 'plastic gloss #FFFFFF')
    p.data.transform(Matrix.Translation((0, 0, -(2.3 if i else 3.) * s.u)))
    p.parent, p.location = g, on_globe(D, lat, lon, .6) * s.u
    pins.append(p)
    if i:
        way = arc(D, ICN, (lat, lon))
        line = draw(s, name + ' 노선', way, 1.9, 'glow #FF8A5C x1.4', (a - .9, a + .55))
        line.parent = g
        head, f = s.ball(name + ' 머리', 4.4, mat='glow #FFE2C9 x3'), along(way)
        head.parent = g
        k = s._ramp((a - .9, a + .55), 'glide')
        s.follow(head, 'location', lambda t, f=f, k=k: f(k(t)) * s.u)
        s.show(head, a - .9, a + .55)
        s.grow(p, (a + .35, a + .95), ease='springy')
s.subject(g)                                                        # no floor: a globe hangs in the dark
s.world('#0A1422', .9, top='#16263B')
s.softbox('해', -62, 30, 4, (2.4, 2.4), 1.0, 'sun', 'round')
s.softbox('테', 140, 20, 2.2, (.5, 2.4), 1.3, 'cool', 'strip')
s.softbox('뒤', -150, -8, 2.2, (.5, 2.2), .5, 'blue', 'strip')
s.tone('film')
s.camera(g, lens=70, up=10, fill=.79, place=(.62, .5), to={'fill': .84}, ease='even')
for i, p in enumerate(pins):
    t0 = 1.0 + 1.15 * i + .45 if i else .5
    callout(s, p, ['인천', *[c[0] for c in CITIES]][i], at=LABEL[i], time=(t0, 99), color='#FFFFFF', size=.044)
caption(s, '새해, 다섯 도시로', (.06, .56), .078, '#FFFFFF', 'Bold', time=(-.3, 99))
caption(s, '2027년 1월 인천 출발 취항', (.06, .485), .036, '#B9C8DA', 'Medium', time=(0, 99))
caption(s, '노선은 최단 거리(대권) 기준', (.06, .07), .026, '#8397AE', 'Medium')
s.samples = 40
s.render()
