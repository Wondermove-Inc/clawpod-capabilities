"""무선 스피커 (10초): 다이얼, 천과 이름, 옆면, 전체와 카피. Dark premium film, close details first."""
import math
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio, rrect
s = Studio('스피커', '16:9', seconds=10)

# a portable speaker: 196 x 62 x 104 mm, fabric front in an aluminium frame, one knurled dial, leather strap
W, H, D = 196, 104, 58
frame = s.plate('프레임', rrect(W, H, 30), D, mat='aluminium satin #6E7075', edge=2.2, holes=[rrect(W - 7, H - 7, 26.6)])
core = s.plate('몸통', rrect(W - 7.4, H - 7.4, 26.4), D - 3, (0, 0, 1.5), mat='soft-touch plastic #26282C', edge=.8)
cloth = s.plate('그릴', rrect(W - 9, H - 9, 25.6), 3.4, (0, 0, D - 3.2), mat='fabric #5B5F66', edge=1.6)
logo = s.text('OREUM', 9.5, 1.0, 'SemiBold', (-62, -35, D + .1), 'plastic matt #E9E9E7', upright=False, track=18, edge=.15)
body = s.group('본체', frame, core, cloth, logo, at=(0, 0, 0))
s.put(body, at=(0, D / 2, H / 2), turn=(90, 0, 0))

def knurl(d, h, n=90, depth=.45):
    prof = [(1.6, d), (2.2, d)]
    v, f = [], []
    rows = [(0, .94), (.5, 1), (h - 1.2, 1), (h - .35, .97), (h, .9)]
    for z, k in rows:
        for i in range(n * 4):
            a = 2 * math.pi * i / (n * 4)
            r = d / 2 * k - (depth if i % 4 in (2, 3) and .4 < z < h - 1 else 0)
            v.append((r * math.cos(a), r * math.sin(a), z))
    m = n * 4
    for j in range(len(rows) - 1):
        f += [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for i in range(m)]
    f.append(tuple(range((len(rows) - 1) * m, len(rows) * m)))
    return v, f
dial = s.mesh('다이얼', *knurl(27, 11), mat='aluminium satin #B9BABD', at=(58, D / 2, H + 1.4), smooth=25)
face = s.lathe('다이얼 윗면', [(0, 0), (11.2, 0), (11.2, .8, .3), (10, .5, .2), (0, .5)], (58, D / 2, H + 12.4), 'aluminium spun')
mark = s.box('표시', .9, 5, .5, (58, D / 2 - 7, H + 12.7), mat='glow #FF6A2B x3')
ring = s.lathe('다이얼 링', [(13.6, 0), (15.8, 0, .4), (15.8, 1.6, .5), (13.6, 1.6, .4), (13.6, 0)], (58, D / 2, H - .2), 'black metal polished')
knob = s.group('노브', dial, face, mark, at=(58, D / 2, H + 1.4))
btns = [s.cyl(f'버튼{i}', 8, 1.6, (x, D / 2, H - .4), edge=.6, mat='rubber #2A2B2E') for i, x in enumerate((-8, 8, 24))]
strap = s.tube('스트랩', [(-W / 2 - 1, D / 2, 74), (-W / 2 - 10, D / 2, 84), (-W / 2 - 13, D / 2 - 6, 60), (-W / 2 - 12, D / 2 - 14, 30), (-W / 2 - 14, D / 2 - 22, 8), (-W / 2 - 22, D / 2 - 34, 1.6), (-W / 2 - 40, D / 2 - 48, 1.4)], 0, flat=(11, 2.2), mat='leather #8A5A34')
pin = s.cyl('핀', 9, 5, (0, 0, 0), mat='aluminium satin #B9BABD'); s.put(pin, at=(-W / 2 - 4, D / 2, 76), turn=(0, 90, 0))
sp = s.group('스피커', body, knob, ring, *btns, strap, pin, at=(0, D / 2, 0))

s.stage('dark', sp)
s.lights['glow'].data.energy *= 2
s.softbox('front', -14, 30, 2.6, (2.4, 1.2), .5, fade='down')

# 1 the dial clicks round, light runs over the knurls  2 cloth and name  3 along the side  4 the whole thing
s.turn(knob, (.5, 1.25), -62, ease='heavy'); s.turn(knob, (1.4, 2.1), -46, ease='heavy')
s.light_move('edge', (0, 2.4), turn=(-165, -105)); s.light_move('front', (6.4, 8.8), turn=(-70, -14), power=(.2, 1))
s.camera(knob, lens=100, turn=-24, up=24, fill=.52, place=(.56, .5), fstop=5.6, time=(0, 2.4), to={'turn': -6, 'fill': .6}, ease='even')
s.camera(logo, lens=100, turn=-30, up=8, fill=.42, place=(.40, .42), fstop=5.6, time=(2.4, 4.4), to={'turn': -12, 'place': (.6, .42)}, ease='even')
s.camera([strap, pin], lens=90, turn=-62, up=12, fill=.8, place=(.36, .5), fstop=5.6, time=(4.4, 6.4), to={'turn': -46}, ease='even')
s.camera(sp, lens=70, turn=-34, up=7, fill=.95, place=(.54, .52), fstop=11, time=(6.4, 10), to={'turn': -22, 'fill': .62, 'place': (.5, .58)}, ease='land')
s.title('작은 방을 다 채우는 소리', (.5, .125), 5.2, font='SemiBold', time=(7.6, 10))
s.title('오름 원  무선 스피커', (.5, .07), 2.6, '#A9ADB5', 'Medium', time=(7.8, 10))
s.render()
