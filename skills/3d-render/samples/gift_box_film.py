"""크림 언박싱 (8초): 금박 상자가 열리고 단지가 떠오른다. Unboxing with foil print, lid opens, jar rises."""
import math
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio
import packs as pk
s = Studio('모란 크림', '4:5', seconds=8)
DEEP, GOLD = '#7A1230', '#F0C98A'

def flower(a, x, y, r, color):                                # a peony as line art: three rings of petals
    for n, k, off in ((9, 1., 0), (7, .70, .3), (5, .42, .1)):
        for i in range(n):
            m = 2 * math.pi * i / n + off
            c = (x + r * k * .62 * math.cos(m), y + r * k * .62 * math.sin(m))
            a.circle(*c, r * k * .80, color, r * k * .80 - .9)
    return a.circle(x, y, r * .16, color)

W, D, H = 86, 86, 74
front = s.art('상자 앞', W, H, None).text('모란', W / 2, 38, 19, '#FFFFFF', 'Gowun Batang Bold', 'center', 4).text('MORAN  RICH CREAM', W / 2, 47, 3.4, '#FFFFFF', 'SemiBold', 'center', 14)
top = flower(s.art('상자 위', W, D, None), W / 2, D / 2, 34, '#FFFFFF')
box, bp = pk.carton(s, '상자', size=(W, D, H), mat=f'paper {DEEP}')
s.print(bp['front'], front, w=W, side='top', finish='foil gold'); s.print(bp['lid'].children[0], top, w=W, side='top', finish='foil gold')
tray = s.box('받침', W - 3, D - 3, 14, (0, 0, 1), edge=1, mat='felt #E9C7B5')

jl = s.art('단지', 40, 18, None).text('모란', 20, 10, 9, DEEP, 'Gowun Batang Bold', 'center', 4).text('영양 크림 50 ml', 20, 15.5, 2.6, DEEP, 'SemiBold', 'center')
jar, jp = pk.jar(s, '크림', (0, 0, 15), d=66, h=46, art=jl, mat='ceramic #F8E2DA', lid='gold satin')
s.stage('soft', box, color='#F2C6C0')

s.turn(box, (-.3, 1.3), frm=-75, ease='land'); s.drop(box, (-.3, .8), 120, ease='land'); s.drop(tray, (-.3, .8), 120, ease='land'); s.turn(tray, (-.3, 1.3), frm=-75, ease='land'); s.drop(jar, (-.3, .8), 120, ease='land')
s.turn(bp['lid'], (1.5, 2.6), (-118, 0, 0), ease='heavy')
s.move(jar, (2.5, 4.0), by=(0, 0, 118), ease='windup'); s.turn(jar, (2.5, 4.4), frm=-200, ease='land'); s.hover(jar, up=2.2, cycles=2)
s.move(jp['lid'], (4.6, 5.5), by=(0, 0, 30), ease='heavy'); s.turn(jp['lid'], (4.5, 5.8), 140, ease='land')
s.camera(box, lens=85, turn=-24, up=22, fill=.62, place=(.5, .42), fstop=11, time=(0, 2.4), to={'turn': -10, 'fill': .56, 'place': (.5, .34)}, ease='even')
full = [box, s.mesh('oben', [(0, 0, 215)], [], None, smooth=0)]
s.camera(full, lens=85, turn=-10, up=20, fill=.80, place=(.5, .44), fstop=11, time=(2.4, 4.5), to={'turn': 6, 'up': 12}, ease='even')
s.jump(jar, 4.5, by=(0, 0, 0))
s.camera([s.mesh('nah', [(-36, 0, 128), (36, 0, 220)], [], None, smooth=0)], lens=100, turn=-4, up=10, fill=.82, place=(.5, .44), fstop=11, focus=jp['body'], time=(4.5, 8), to={'turn': 8, 'fill': .74, 'place': (.5, .40)}, ease='land')
s.title('모란처럼, 천천히 깊게', (.5, .87), 5, DEEP, 'Gowun Batang Bold', time=(5.6, 8), track=2)
s.render()
