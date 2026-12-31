"""계곡의 캔 (11초): 실제 바위와 물, 차가운 그늘 속 따뜻한 역광, 고리가 열리며 터지는 물보라, 제목. A campaign film in a real place, built layer by layer.
LAYER=1 … 5 (environment) draws one picture of that layer from the same camera: 1 blocks and print, 2 drops, 3 the place, 4 the light, 5 air and finish. references/workflow.md tells why in this order."""
import math
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio
import packs as pk, food as fd
L = int(os.environ.get('LAYER', 0))
s = Studio(f'계곡의 캔 겹{L}' if L else '계곡의 캔', '16:9', seconds=0 if L else 11, fps=24)
L = L or 5
INK, YEL = '#0F3D24', '#FFC41A'

# 1 the hero: a can with its print
a = s.art('캔', 179, 112, YEL)
for x in (89.5, 89.5 - 179, 89.5 + 179):
    a.circle(x, 84, 66, INK)
    a.circle(x, 84, 58, YEL)
    for i in range(10):
        m, w = 2 * math.pi * i / 10, .25
        a.poly([(x + 5 * math.cos(m), 84 + 5 * math.sin(m))] + [(x + 25.5 * math.cos(m + w * k / 6), 84 + 25.5 * math.sin(m + w * k / 6)) for k in range(-6, 7)], INK)
a.text('유자톡', 89.5, 38, 18.5, INK, 'Black Han Sans', 'center')
a.text('제주 유자 탄산수  355 ml', 89.5, 45.5, 3.4, INK, 'Bold', 'center')
can, part = pk.can(s, '캔', art=a)
if L >= 2:                                                                  # 2 the surface: cold drops
    pk.droplets(s, can, 1500, (.4, 3.8), z=(.02, .95))
fruit = [s.scan('lemon', at, t, high=h) for at, t, h in (((-66, 6, 0), (88, 8, 25), 54), ((-112, 60, 0), (84, 0, 150), 50), ((66, -26, 0), (90, 4, -40), 52))]
for o in fruit:
    s.stage_parts.remove(o)                                                 # these belong to the picture, not to the set
if L <= 2:
    s.stage('soft', can, color='#C9CCCB')
else:                                                                       # 3 the place: a wet rock in a wood, stones round it, boulders and ferns behind
    s.stage('outdoors', can, floor='ph:rock_boulder_dry 620 wet #3A3936')
    s.hdri('ph:mossy_forest', .8 if L == 3 else .16, 200)
    s.strew('namaqualand_stones_01', 34, spread=(420, 360), clear=125, high=(8, 34), seed=9)
    s.strew('rock_moss_set_01', 9, middle=(0, 330, 0), spread=(700, 160), high=(60, 190), seed=6)
    s.scan('fern_02', (-230, 210, 0), 40, high=150, part=0)
    s.remove(*[s.lights.pop(k) for k in list(s.lights)])
    if L == 3:
        s.sun(30, 45, 1.2)
    else:                                                                   # 4 the light: one warm sun from behind in a cold shade
        s.sun(158, 27, 2.1, (1., .72, .42), .5)
        s.softbox('front', -38, 22, 2.4, (1.6, 1.6), .42, (.80, .90, 1.), fade='down')
        s.softbox('edge', 112, 10, 1.9, (.3, 2.2), .8, (1., .78, .52), 'strip')
    if L >= 5:                                                              # 5 air and finish
        s.motes(70)
        s.finish(bloom=.10, vignette=.16)
    s.tone('film', contrast='AgX - High Contrast' if L >= 5 else 'AgX - Medium High Contrast')
group = [can, *fruit]
if not s.seconds:
    s.shot('static', group, turn=10, up=5, fill=.80, lens=75, fstop=3.2, focus=can)
else:                                                                       # 6 movement: from the place to the can, the ring, the can, a fruit, the name
    top = s.mesh('윗부분', [(-37, -20, 112), (37, 20, 168)], [], None, smooth=0)
    s.turn(part['ring'], (2.2, 2.6), (50, 0, 0), ease='windup')
    s.turn(part['ring'], (2.7, 3.0), (-46, 0, 0), ease='heavy')
    fd.burst(s, (4, -12, 150), 2.62, 2400, 430, 24, life=2.4, size=(.05, .55), gravity=240, drag=1.3, mat='spray')
    fd.burst(s, (4, -12, 150), 2.70, 1600, 220, 70, life=2.2, size=(.04, .35), gravity=130, seed=5, drag=2.4, mat='spray')
    s.shot('crane down', group, 2.2, turn=10, up=4, fill=.88, lens=70, fstop=3.2, focus=can)
    s.shot('dolly in', top, 2.6, turn=-14, up=12, fill=.86, much=1.8, lens=100, fstop=4, focus=part['ring'])
    s.shot('dolly in', can, 2.0, turn=12, up=3, fill=.90, much=1.9, lens=85, fstop=2.8, focus=can)
    s.shot('reveal', group, 2.0, detail=fruit[2], turn=14, up=7, much=40, fill=.92, lens=85, fstop=3.2, focus=can)
    s.shot('dolly out', can, turn=0, up=3, fill=.98, much=1.5, lens=80, fstop=3.2, place=(.30, .5), focus=can)
    s.title('톡, 하고 여름', (.68, .84), 10, '#FFF3D6', 'Black Han Sans', time=(9.4, 11))
    s.title('유자톡  설탕 0 g 제주 탄산수', (.68, .74), 3.6, '#FFE1A0', 'Bold', time=(9.7, 11))
s.render()
