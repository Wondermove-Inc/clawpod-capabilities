"""드론 영상에 신축 건물 얹기: 진짜 영상에서 카메라의 움직임을 풀어내고, 잔디밭에 새 건물을 같은 빛과 그림자로 세운다.
영상: Wikimedia Commons, "Drone video of Raadi manor and surroundings in Tartu, Estonia" (CC0)."""
import os
import sys; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'kit'))
from render3d import Studio
from callouts import callout
from footage import shot
from spaces import tree

s = Studio('드론신축', '16:9', seconds=7, fps=30, unit='m')
FILM = os.path.join(HERE, 'media', 'lawn.mp4')
# The drone hovers and tilts down: the horizon is seen at the start, the lawn at 3.5 s. Known length: the near side of the lawn, 63 m (the walker on the path then comes out about 1.7 m tall).
px = lambda x, y: (x / 1920, 1 - y / 1080)
P = shot(s, FILM, known=(px(230, 616), px(998, 572), 63), horizon=(0, 1 - 52 / 1080, 1 - 95 / 1080), at=3.5, origin=px(595, 486), heading=(px(230, 616), px(998, 600)))
sun = P.sun(foot=px(800, 372), top=px(785, 192), tip=px(330, 590))   # the big tree and the end of its shadow

# ---- the new house: glass below, timber above, set across so that there is a covered terrace
WHITE, STONE, TIMBER = 'concrete #D8D0C2', 'concrete #A1937C', 'oak #8E6544'
parts = []
add = lambda t, *obs: parts.append((t, s.group('부분', *obs, at=(0, 0, 0))))
# A gravel terrace that lies in the grass, not on it, and a way that reaches the old path: a slab with a clean edge looks laid on top.
add(1.05, s.plate('마당', [(-21, -10.5), (-6, -10.5), (-4, -12.5), (6, -12.5), (8, -10.5), (21, -10.5), (21, 9.6), (-21, 9.6)], .1, mat=STONE, edge=.03), s.box('길', 3.6, 9, .06, (13, 13.8, 0), edge=.02, mat=STONE))
add(1.35, *[s.box('기둥', .45, .45, 4.1, (x, y, .35), edge=.03, mat=WHITE) for x in range(-18, 19, 6) for y in (-7.6, 7.6)], s.box('코어', 7, 6, 4.1, (9, 1, .35), edge=.03, mat=WHITE))
glass = s.box('유리', 33, 12.4, 4, (0, 0, .4), edge=.02, mat=s.mat('plastic gloss #24323A', Roughness=.04, Subsurface_Weight=0.))
add(1.65, glass, *[s.box('창살', .12, .16, 4, (x, y, .4), edge=.01, mat='metal black') for x in [-16.5 + 1.65 * i for i in range(21)] for y in (-6.24, 6.24)])
add(1.95, s.box('바닥판', 41, 18.4, .55, (0, 0, 4.45), edge=.05, mat=WHITE))
add(2.25, s.box('윗층', 27, 12, 3.9, (-5, .4, 5), edge=.02, mat=s.mat('plastic gloss #2A3338', Roughness=.05, Subsurface_Weight=0.)),
    *[s.box('나무 살', .16, .42, 3.9, (-18.5 + .6 * i, y, 5), edge=.01, mat=TIMBER) for i in range(46) for y in (-5.8, 6.6)],
    *[s.box('나무 살', .42, .16, 3.9, (x, -5.5 + .6 * i, 5), edge=.01, mat=TIMBER) for i in range(20) for x in (-18.6, 8.6)])
add(2.60, s.box('지붕', 28.6, 13.6, .5, (-5, .4, 8.9), edge=.05, mat=WHITE), s.box('지붕 안', 27.4, 12.4, .1, (-5, .4, 9.35), edge=.02, mat='concrete #B9BCBA'),
    *[s.box('천창', 2.6, 2.6, .5, (x, .4, 9.4), edge=.06, mat=s.mat('plastic gloss #55707C', Roughness=.05)) for x in (-13, -5, 3)])
add(2.90, s.box('옥상 정원', 9.6, 15, .5, (14.4, 0, 5), edge=.05, mat=STONE), s.box('풀', 9, 14.4, .15, (14.4, 0, 5.4), edge=.03, mat='felt #6A7A3A'),
    *[s.put(s.ball('나무', 1, mat='felt #707D35'), (12 + 2.4 * (i % 3), -5 + 2.3 * i, 5.5), 0, (1.9, 1.9, 1.7)) for i in range(5)],
    s.box('난간', 10, .05, 1.1, (14.4, -8.6, 5), edge=.01, mat='steel satin'), s.box('난간', .05, 17, 1.1, (19.3, 0, 5), edge=.01, mat='steel satin'))
# Trees and shrubs in the colours of the old ones; their shadows on the lawn tie the house to the ground.
for i, (x, y, h) in enumerate(((-25, -4, 7.5), (-26, 6, 9.), (24.5, -7, 7.), (26, 4, 8.5), (3, -17, 6.), (-15, -15.5, 6.5))):
    add(2.7 + .08 * i, tree(s, h, (x, y, 0), turn=70 * i, leaf='#9DA748', seed=1 + i % 3, dense=1.5))
add(2.6, *[s.put(s.ball('덤불', 1, mat='felt #66722F'), (x, y, -.25), 40 * i, (1.5 + .5 * (i % 3), 1.2, 1.1 + .25 * (i % 2))) for i, (x, y) in enumerate([(-20 + 2.3 * k, -11.3) for k in range(6)] + [(9.5 + 2.3 * k, -11.3) for k in range(5)] + [(-21.8, -9 + 2.6 * k) for k in range(5)])])
for t, g in parts:                                                   # it grows out of the lawn, storey by storey
    s.grow(g, (t, t + .9), frm=(1, 1, .001) if '나무' not in g.children[0].name else .001, ease='land')
    s.show(g, t)
house = s.group('새 건물', *[g for _, g in parts], at=(0, 0, 0))
s.put(house, (-1, 3, 0), 2, .82)
P.light(sun=sun, strength=2.2, soft=.8, color=(1., .84, .64), sky=1., above='#A9BACB', ground='#4A5A20', size=400)
P.push((3.3, 5.6), on=px(560, 520), zoom=1.8)                         # and the picture moves in on it
callout(s, house, '신축 도서관(안)', '지상 2층 · 옥상 정원', at=(.745, .80), time=(4.6, 99), size=.05, color='#FFFFFF', plate='#16211B')
s.samples = 40
s.render()
