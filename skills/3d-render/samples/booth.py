"""전시 부스 6 x 9 m: 전시 디자인 제안서에 들어가는 한 장 (스틸). LED wall, header, product tables with their own light, a dark hall around it."""
import math
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import *
from spaces import *
from exteriors import boxes
from vehicles import drone

s = Studio('전시 부스', '16:9', unit='m')
ORANGE, INK = '#FF5A1F', '#14171C'
W, D = 9.0, 6.0

# the hall
s.mesh('홀 바닥', [(-40, -30, 0), (40, -30, 0), (40, 40, 0), (-40, 40, 0)], [(0, 1, 2, 3)], 'felt #3A3D42', smooth=0)
boxes(s, '홀', [(-40, 34, 0, 40, 34.3, 13), (-40, -30, 0, -39.7, 34, 13), (39.7, -30, 0, 40, 34, 13), (-40, -30, 13, 40, 34, 13.3)], 'plastic matt #23262C')
trusses = []
for y in (-3, 5, 13):
    for z in (0, .5):
        trusses += [(-28, y + e, 8.4 + z, 28, y + e + .05, 8.45 + z) for e in (0, .45)]
    trusses += [(x, y, 8.4, x + .04, y + .5, 8.95) for x in range(-28, 28)]
boxes(s, '트러스', trusses, 'aluminium satin #8F9296')
for i, (x, y, w, c, m) in enumerate(((-15.5, 7, 9, 4.2, '#D9DEE4'), (14.5, 9, 8, 4.6, '#C9D3DE'), (-3, 16, 12, 4.4, '#E3E5E8'), (-16, -4, 6, 3.4, '#CFD4DA'), (15, -2, 5, 3.2, '#DADDE0'))):   # neighbours, quiet
    s.box('이웃 부스', w, .2, c, (x, y, 0), edge=.01, mat=f'plastic matt {m}'); s.box('이웃 바닥', w, 4, .08, (x, y - 2, 0), edge=.01, mat='plastic matt #B9BEC4')
    s.box('이웃 화면', w * .4, .05, c * .42, (x - w * .2, y - .13, c * .38), edge=.005, mat=f"glow {('#4C74AE', '#5E9C88', '#B07E4A')[i % 3]} x.35")

# platform with a line of light, wall, header
s.box('바닥판', W, D, .10, (0, 0, 0), edge=.006, mat='plastic matt #F1F1EF')
planks(s, '바닥', W - .06, D - .06, (.9, .9), s.mat('plastic matt #EFEFEC', Roughness=.22), (-W / 2 + .03, -D / 2 + .03, .104), 'tiles', gap=.002, vary=.015)
for a, b in (((-W / 2, -D / 2 - .01, .05), (W / 2, -D / 2 - .01, .05)), ((-W / 2 - .01, D / 2, .05), (-W / 2 - .01, -D / 2, .05))):
    strip(s, a, b, 8, '#FFF1E2', w=.02, aim=(0, -1, -.2) if a[0] != b[0] else (-1, 0, -.2))
s.box('뒷벽', W, .35, 3.9, (0, D / 2 - .175, .1), edge=.008, mat=f'plastic matt {INK}')
s.box('옆벽', .30, 3.4, 3.9, (-W / 2 + .15, D / 2 - 2.05, .1), edge=.008, mat=f'plastic matt {ORANGE}')
art = s.art('화면', 5.6, 2.9, '#0B1220', px=2400)                         # what the LED wall shows
for i in range(26):
    y = 1.35 + i * .06
    art.poly([(x / 20, y + (.42 * math.sin(x / 20 * 1.15 + i * .16) + .16 * math.sin(x / 20 * 2.7 + 1)) * (1 - i / 40)) for x in range(113)] + [(x / 20, y + .012 + (.42 * math.sin(x / 20 * 1.15 + i * .16) + .16 * math.sin(x / 20 * 2.7 + 1)) * (1 - i / 40)) for x in range(112, -1, -1)], '#%02X%02X%02X' % (int(255 - i * 7), int(140 - i * 3), int(70 + i * 4)))
art.text('하늘에서 본 현장,\n오늘 저녁 보고서로', .38, .72, .34, '#FFFFFF', 'Bold', leading=1.3).text('산업용 점검 드론 HX-4', .38, 2.60, .13, '#FFFFFF', 'Medium')
led = s.box('LED', 5.6, .06, 2.9, (1.35, D / 2 - .38, .62), edge=.004, mat='plastic matt #0A0B0D')
s.print(led, art, w=5.6, finish='screen')
s.text('하늘새', .52, .07, 'ExtraBold', (-W / 2 + 1.55, D / 2 - .42, 2.55), 'plastic matt #FFFFFF', edge=.006)
s.text('HANEULSAE ROBOTICS', .115, .02, 'SemiBold', (-W / 2 + 1.55, D / 2 - .37, 2.22), 'plastic matt #FFFFFF', track=6, edge=.001)
hz = 4.75
ring = [s.box('헤더', *b, .62, (*p, hz), edge=.01, mat='plastic matt #F6F6F4') for b, p in (((W + .2, .22), (0, -D / 2 + .1)), ((W + .2, .22), (0, D / 2 - .1)), ((.22, D - .24), (-W / 2, 0)), ((.22, D - .24), (W / 2, 0)))]
s.text('HANEULSAE', .36, .03, 'ExtraBold', (-W / 2 + 1.75, -D / 2 - .015, hz + .18), f'plastic matt {INK}', track=3, edge=.003)
s.text('무인 점검의 새 기준', .22, .02, 'SemiBold', (W / 2 - 1.5, -D / 2 - .012, hz + .21), f'plastic matt {ORANGE}', edge=.002)
for a, b in (((-W / 2, -D / 2 + .22, hz + .01), (W / 2, -D / 2 + .22, hz + .01)), ((W / 2, D / 2 - .4, hz + .01), (-W / 2, D / 2 - .4, hz + .01))):
    strip(s, a, b, 26, '#FFF3E6', w=.05, aim=(0, 0, -1))
for x in (-W / 2, 0, W / 2):
    for y in (-D / 2 + .1, D / 2 - .1):
        s.cyl('와이어', .012, 9 - hz, (x, y, hz + .6), edge=0, mat='steel satin')

# product tables, each with a drone and its light
def stand(x, y, w=1.15, d=.85, h=.88, k=.62, turn=-35, col='#E9EAEB'):
    s.box('전시대', w, d, h, (x, y, .104), r=.03, edge=.005, mat='plastic matt #FFFFFF'); s.box('상판', w + .004, d + .004, .03, (x, y, .104 + h - .03), r=.03, edge=.003, mat=f'plastic matt {INK}'); s.box('띠', w + .002, d + .002, .05, (x, y, .104 + h - .16), r=.03, edge=.001, mat=f'plastic matt {ORANGE}')
    q = drone(s, color=col, size=k)
    lo = s.bounds(q)[0][2]
    s.put(q, (x, y, .104 + h - lo), turn)
    card = s.box('설명', .20, .008, .14, (x + w / 2 - .18, y - d / 2 + .10, .104 + h + .03), edge=.001, mat='plastic matt #FFFFFF'); card.rotation_euler.x = -.5
    a = s.art(f'카드 {x}', .20, .14, '#FFFFFF').text('HX-4', .02, .055, .035, INK, 'Bold').text('비행 48분 · 방수 IP55', .02, .085, .014, INK, 'Medium').rect(.02, .105, .05, .008, ORANGE)
    s.print(card, a, w=.20)
    s.spot(f'전시 {x}', (x + .6, y - 1.4, hz), (x, y, 1.05), 1., 26, 'white', .7).data.energy = 210
stand(-1.35, -.95, turn=-40, k=.52); stand(1.05, -.75, turn=-20, col='#2B2E33', k=.48); stand(3.25, -1.05, turn=28, k=.50)
hang = drone(s, color='#E9EAEB', size=.85); s.put(hang, (3.35, .5, 3.35), (10, 6, -28))
for dx, dy in ((-.35, 0), (.35, .1)):
    s.cyl('줄', .004, hz - 3.42, (3.35 + dx, .5 + dy, 3.42), edge=0, mat='steel satin')

# reception and a place to talk
s.box('안내대', 2.0, .6, 1.02, (-2.95, .75, .104), r=.10, edge=.006, mat=f'plastic matt {ORANGE}'); board(s, (2.06, .66, .04), (-2.95, .75, 1.124), 'oak', r=.10, edge=.004)
s.text('하늘새', .20, .012, 'ExtraBold', (-2.95, .437, .52), 'plastic matt #FFFFFF', edge=.001)
scr = s.art('모니터', .52, .29, '#101826').text('방문 등록', .04, .10, .05, '#FFFFFF', 'Bold').rect(.04, .15, .20, .05, ORANGE, .01)
screen(s, .52, (-2.45, .80, 1.30), 200, scr, stand=True)
vase(s, (-3.6, .78, 1.164), .20, .13, 'ceramic matt #F1EFEA'); plant(s, 'dry', .7, (-3.6, .78, 1.164), pot='ceramic matt #F1EFEA')
table(s, .7, h=.74, at=(3.25, 1.35, .104), kind='round', mat='plastic matt #FFFFFF', legs='steel black satin #1C1E21')
for a, x, y in ((-60, 2.65, 1.05), (70, 3.85, 1.25), (180, 3.25, 2.0)):
    chair(s, (x, y, .104), a, 'shell', 'plastic matt #F1F0EC')
plant(s, 'olive', 2.2, (4.05, 2.35, .104), pot='plastic matt #14171C'); plant(s, 'rubber', 1.35, (-4.0, -2.45, .104), pot='plastic matt #14171C', seed=9)

# light: header, spots on the walls, the screen lights the floor in front of it
for x in (-3.4, -1.6):
    s.spot(f'벽 {x}', (x, -.4, hz), (x, D / 2 - .35, 2.4), 1, 46, 'white', .9).data.energy = 190
for x in (-3.2, 0, 3.2):
    panel(s, f'천장 {x}', (x, -.6, hz + .5), (x, -.6, 0), (2.4, 3.2), 62)
for x in (-3, 3):                                                         # up on the header, so that the name reads
    panel(s, f'헤더 빛 {x}', (x, -D / 2 - 1.6, hz + 2.2), (x, -D / 2, hz + .2), (3, .3), 34)
panel(s, '화면 빛', (1.35, D / 2 - .46, 2.05), (1.35, -9, 1.4), (5.4, 2.7), 46, '#FFCBA8', mirror=False)
for L in s.lights.values():                                            # strong lamps, short exposure: the screen keeps its black
    L.data.energy *= 4
s.world('#9FB2CC', .15)
s.tone('true').finish(bloom=.12)
view(s, (5.6, -11.4, 1.62), (-.25, .3, 3.15), 26)
expose(s, .24)
s.render()
