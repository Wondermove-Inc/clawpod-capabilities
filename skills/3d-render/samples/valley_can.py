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
    a.circle(x, 84, 52, INK)
    a.circle(x, 84, 45.5, YEL)
    for i in range(10):
        m, w = 2 * math.pi * i / 10, .25
        a.poly([(x + 4 * math.cos(m), 84 + 4 * math.sin(m))] + [(x + 20 * math.cos(m + w * k / 6), 84 + 20 * math.sin(m + w * k / 6)) for k in range(-6, 7)], INK)
# a name wider than 80 degrees of a round thing is cut by its edge: 40 of 179 mm
a.text('유자톡', 89.5, 38, 12.5, INK, 'Black Han Sans', 'center')
a.text('제주 유자 탄산수  355 ml', 89.5, 44.5, 2.7, INK, 'Bold', 'center')
can, part = pk.can(s, '캔', art=a)
if L >= 2:                                                                  # 2 the surface: cold drops
    pk.droplets(s, can, 1300, (.3, 5.2), z=(.02, .95), runs=9)
fruit = [s.scan('lemon', at, t, high=h) for at, t, h in (((-66, 6, 0), (88, 8, 25), 54), ((-112, 60, 0), (84, 0, 150), 50), ((66, -26, 0), (90, 4, -40), 52))]
for o in fruit:
    s.recolour(o, hue=-5, saturation=1.1, value=1.5, soft=.2)            # riper and yellower than the scan; light goes a little way into the skin
    s.stage_parts.remove(o)                                                 # these belong to the picture, not to the set
if L <= 2:
    s.stage('soft', can, color='#C9CCCB')
else:                                                                       # 3 the place: a wet rock in a wood, stones round it, boulders and ferns behind
    s.stage('outdoors', can, floor='ph:rock_boulder_dry 620 wet #3A3936')
    s.hdri('ph:mossy_forest', .8 if L == 3 else .24, 200)
    s.strew('namaqualand_stones_01', 34, spread=(420, 360), clear=125, high=(8, 34), seed=9)
    s.strew('rock_moss_set_01', 9, middle=(0, 330, 0), spread=(700, 160), high=(60, 190), seed=6)
    s.scan('fern_02', (-230, 210, 0), 40, high=150, part=0)
    s.remove(*[s.lights.pop(k) for k in list(s.lights)])
    if L == 3:
        s.sun(30, 45, 1.2)
    else:                                                                   # 4 the light: one warm sun from behind in a cold shade
        s.sun(158, 27, 1.55, (1., .72, .42), .5)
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
    s.turn(part['ring'], (2.2, 2.6), (50, 0, 0), ease='windup')
    s.turn(part['ring'], (2.7, 3.0), (-46, 0, 0), ease='heavy')
    fd.burst(s, (4, -12, 150), 2.62, 1500, 360, 28, life=2.4, size=(.25, 1.5), gravity=230, drag=1.1)
    fd.burst(s, (4, -12, 150), 2.70, 1600, 220, 70, life=2.2, size=(.04, .35), gravity=130, seed=5, drag=2.4, mat='spray')
    top = s.mesh('윗부분', [(-22, -20, 134), (22, 20, 176)], [], None, smooth=0)                           # what a detail shows may be an empty box: here the lid and the air the spray needs
    name = s.mesh('이름', [(-24, -30, 84), (24, -26, 122)], [], None, smooth=0)
    # every shot from six places on a sheet (s.takes(…)), the best number taken; each ends with something one did not see at its start
    FILM = [(3, dict(move='crane down', thing=group, seconds=2.4, turn=10, up=4, fill=.88, lens=70, much=50, fstop=3.2, focus=can)),
            (3, dict(move='reveal', thing=can, seconds=2.4, detail=top, turn=-12, up=12, fill=.84, lens=80, much=34, fstop=5, focus=can)),
            (3, dict(move='reveal', thing=group, seconds=2.2, detail=name, turn=14, up=8, fill=.92, lens=85, much=44, fstop=3.2, focus=can)),
            (0, dict(move='arc', thing=can, seconds=1.8, turn=-50, up=3, fill=.84, much=100, lens=80, fstop=2.8, focus=can)),
            (3, dict(move='reveal', thing=group, seconds=2.2, detail=fruit[0], turn=0, up=4, fill=.8, lens=80, much=36, way=-1, fstop=3.2, place=(.30, .5), focus=can))]
    now = t = 0.
    for i, (pick, k) in enumerate(FILM):
        q = s.takes(n=6, draw=False, **k)[pick]
        s.shot(**{**q, 'seconds': k['seconds'] if i < len(FILM) - 1 else None})
        face = (q['turn'] + (q['much'] / 2 * q.get('way', 1) if q['move'] == 'arc' else 0)) * .8                      # the label looks to where the camera ends
        s.jump(can, t, deg=(0, 0, face - now)) if t else s.put(can, turn=face)
        now, t = face, t + k['seconds']
    s.title('톡, 하고 여름', (.76, .62), 8.5, '#FFF3D6', 'Black Han Sans', time=(9.8, 11))
    s.title('유자톡  설탕 0 g 제주 탄산수', (.76, .50), 3.6, '#FFE1A0', 'Bold', time=(10.1, 11))
s.render()
