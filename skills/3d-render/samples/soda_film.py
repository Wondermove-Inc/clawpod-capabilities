"""탄산수 세 가지 맛 (8.4초, 세로): 박자마다 색이 바뀌고 고리가 톡. Fast cuts, cold drops, spray."""
import math
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio, shader, lin
import packs as pk, food as fd
s = Studio('유자톡', '9:16', seconds=8.4)

# three flavours: name, can colour, ink, set colour, fruit
SORT = [('유자', '#FFCB1F', '#14532D', '#0E8F6E', 'yuzu'), ('청귤', '#1F9D55', '#FDF6D8', '#FFD43B', 'cheonggyul'), ('자몽', '#FF6B4A', '#FFF4E6', '#FFC2D1', 'grapefruit')]

def label(name, ground, ink):
    a = s.art('캔 ' + name, 179, 112, ground)
    for x in (89.5, 89.5 - 179, 89.5 + 179):
        a.circle(x, 84, 66, ink)
        a.circle(x, 84, 58, ground)
        for i in range(10):                                         # a slice of fruit as a drawing
            m, w = 2 * math.pi * i / 10, .25
            a.poly([(x + 5 * math.cos(m), 84 + 5 * math.sin(m))] + [(x + 25.5 * math.cos(m + w * k / 6), 84 + 25.5 * math.sin(m + w * k / 6)) for k in range(-6, 7)], ink)
    a.text(name + '톡', 89.5, 38, 18.5, ink, 'Black Han Sans', 'center')
    a.text('제주 ' + name + ' 탄산수  355 ml', 89.5, 45.5, 3.4, ink, 'Bold', 'center')
    a.text('설탕 0 g\n열량 0 kcal', 8, 60, 5, ink, 'Bold')
    a.text('설탕 0 g\n열량 0 kcal', 150, 60, 5, ink, 'Bold')
    return a

cans = []
for i, (name, ground, ink, bg, fruit) in enumerate(SORT):
    c, p = pk.can(s, '캔 ' + name, art=label(name, ground, ink))
    pk.droplets(s, c, 1100, (.4, 3.6), z=(.02, .93), seed=i)
    cans.append(c)
    if i == 0:
        parts0 = p

s.stage('colour', cans[0], color=SORT[0][3])
ground = s.stage_parts[0]
wall = shader(ground.active_material).inputs['Base Color']
s.key(wall, 'default_value', [(0, lin(SORT[0][3])), (1.2, lin(SORT[1][3]), 'cut'), (2.4, lin(SORT[2][3]), 'cut'), (3.6, lin(SORT[0][3]), 'cut'), (5.4, lin('#CDEFE1'), 'cut')])

# 1-3: each can drops in on the beat, turning, with its fruit
fruits = []
for i, c in enumerate(cans):
    t = 1.2 * i
    half, sl = fd.citrus(s, SORT[i][0] + ' 반쪽', SORT[i][4], 70, 'half', seed=i), fd.citrus(s, SORT[i][0] + ' 조각', SORT[i][4], 60, 'slice', seed=i + 5)
    s.put(half, at=(-50, 34, 34), turn=(66, 0, -14)); s.put(sl, at=(44, -30, 3.5), turn=20)
    fruits += [half, sl]
    s.put(c, turn=-12 + 12 * i)
    s.drop(c, (t - .50, t + .67), 330, squash=.05)
    s.turn(c, (t - .50, t + .67), frm=-210, ease='land')
    s.drop(half, (t - .38, t + .77), 300); s.drop(sl, (t - .30, t + .87), 300)
    s.turn(sl, (t - .30, t + .82), frm=(60, 30, 90), ease='land')
    s.show(half, t, t + 1.2); s.show(sl, t, t + 1.2)
    s.camera(c, lens=70, turn=-12 + 12 * i, up=9, fill=.60, place=(.5, .47), fstop=8, time=(t, t + 1.2), to={'fill': .66}, ease='line')
s.show(cans[0], [(0, 1.2), (3.6, 5.4)])
s.show(cans[1], 1.2, 2.4); s.show(cans[2], 2.4, 3.6)

# 4: the ring lifts, and it goes "tok"
c0 = cans[0]

s.turn(parts0['ring'], (3.9, 4.35), (50, 0, 0), ease='windup'); s.turn(parts0['ring'], (4.5, 4.9), (-46, 0, 0), ease='heavy')
fd.burst(s, (4, -12, 144), 4.32, 260, 460, 40, life=1.2)
s.camera(c0, lens=100, turn=-20, up=32, fill=1.25, place=(.5, .16), fstop=8, focus=parts0['ring'], time=(3.6, 5.4), to={'fill': 1.35, 'turn': -8}, ease='even')

# 5: all three, one after the other
trio = []
for i, x in enumerate((-66, 0, 66)):
    o = s.copy(cans[[1, 0, 2][i]], at=(x, 0, 0), turn=(8, 0, -8)[i]); trio.append(o)
    s.show(o, 5.4); t = 5.05 + [.16, 0, .32][i]
    s.drop(o, (t, t + 1.0), 330, squash=.05); s.turn(o, (t, t + 1.0), frm=160, ease='land')
s.camera(trio, lens=70, up=7, fill=.80, place=(.5, .44), fstop=11, time=(5.4, 8.4), to={'fill': .86}, ease='land')
s.title('톡, 하고 여름', (.5, .79), 9.4, '#14532D', 'Black Han Sans', time=(5.9, 8.4), speed=.5)
s.title('유자톡  설탕 0 g 제주 탄산수', (.5, .74), 2.7, '#14532D', 'Bold', time=(6.1, 8.4), speed=.5)
s.render()
