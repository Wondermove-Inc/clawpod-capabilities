"""향수 (11초): 금빛 액체 위의 유리병. 위에서 내려오면 병, 이름에서 물러나면 병 전체, 옆모습이 정면으로 돌고, 마개에서 물러나면 이름과 카피. Glass and liquid lit by what they mirror: one glowing wall far behind.
Blind judges among real adverts (Dior, Estee Lauder, Chanel, BMW): movement 7.3 (real ones 6.4), picture 6.7 (real 8.1), the last picture as a still 7.2 (real 7.5)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio
import effects as fx
s = Studio('향수', '16:9', seconds=11, fps=24)
CUT = [0, 2.6, 5.0, 7.4, 11]

# 1 the bottle: thick glass is a block with a room cut into it, and the liquid is a hair larger than the room so that no air lies between them
W, D, H = 60, 30, 74
body = s.box('유리', W, D, H, r=5, edge=1.6, mat='glass')
room = s.box('속', W - 8, D - 8, H - 18, (0, 0, 14), r=7, edge=2.4)
s.cut(body, room)
s.paint(body, 'glass')
liq = s.box('액체', W - 7.9, D - 7.9, H - 24, (0, 0, 14.05), r=7, edge=2.4, mat='perfume #DE8A3A depth 34')
neck = s.cyl('목', 20, 5, (0, 0, H - .4), edge=.8, mat='gold satin')
coin = s.lathe('마개', [(0, 15.2), (9, 14.6, 14), (15.2, 12.2, 3), (16.4, 9, 2), (16.4, 4, 1.4), (14.6, 2, 1), (0, 2)], mat='gold polished #F0CE9A')
s.paint(coin, 'gold polished #F0CE9A', Roughness=.16)
rim = s.lathe('마개 테', [(16.5, 2.5), (18.4, 2.5, 1.2), (19.2, 8, 3), (18.4, 13.4, 1.2), (16.5, 13.4)], mat='gold polished #E8BE82')
cap = s.group('마개들', coin, rim, at=(0, 0, 0))
s.put(cap, at=(0, 8, H + 4.4 + 19), turn=(90, 0, 0))
name = s.text('LUMIÈRE', 5.6, .35, 'Playfair Display', (0, -D / 2 - .05, H * .5 - 2), 'plastic gloss #FFF8EA', track=30)
for q in s.parts(name):                                                     # else the name stands three times in the glass
    q.visible_transmission = q.visible_glossy = False
b = s.group('병', body, liq, neck, cap, name, at=(0, 0, 0))
s.put(b, turn=-16)
# it turns to us in the third shot
s.jump(b, CUT[2], deg=(0, 0, -62))
s.turn(b, (CUT[2] - .4, CUT[3] + .3), (0, 0, 62), ease='line')

# 2 what it stands in, and what that mirrors
side = lambda t: -62 + 62 * min(1, max(0, (t - CUT[2] + .4) / (CUT[3] - CUT[2] + .7))) if t >= CUT[2] - 1e-3 else 0
fx.pool(s, '금빛 물', b, 'gold polished #CFA06A', turning=side)
s.subject(b)
s.light_wall('#FFE0AE', 1.35)
# 3 light for the bottle alone (only=b): on the liquid every panel would be a white bar
s.world('#6E5236', .22)
s.softbox('back', 150, 34, 5.0, (6, 5.0), .12, (1., .88, .70), fade='round')
s.softbox('left', -72, 26, 2.2, (.5, 2.0), 1.3, (1., .90, .74), 'strip', only=b)
s.softbox('right', 98, 18, 2.2, (.25, 2.0), 1.3, (1., .86, .66), 'strip', only=b)
s.softbox('key', -24, 48, 2.6, (1.2, 1.2), .5, (1., .92, .80), only=b)
s.softbox('edge', -118, 20, 1.6, (.12, 1.6), 2.2, (1., .97, .92), 'strip', only=b)
s.softbox('card', -8, 12, 2.4, (1.6, 1.6), .7, (1., .84, .62), fade='down', only=b)
s.tone('film', exposure=.05, contrast='AgX - High Contrast')
s.finish(bloom=.16, vignette=.24)

# 4 each shot ends on more than it began with
s.shot('crane down', b, 2.6, turn=4, up=9, fill=.74, lens=85, much=44, fstop=6, focus=b, place=(.46, .54))
s.shot('reveal', b, 2.4, detail=name, turn=8, up=8, fill=.80, lens=100, much=24, fstop=5, focus=b, place=(.5, .54))
s.shot('dolly in', b, 2.4, turn=-4, up=9, fill=.92, much=1.3, lens=100, fstop=6, focus=b, place=(.5, .54))
s.shot('reveal', b, detail=cap, turn=0, up=13, fill=.78, lens=100, much=20, way=-1, fstop=7, focus=b, place=(.35, .56))
s.title('LUMIÈRE', (.70, .52), 12, '#FFFFFF', 'Playfair Display', track=8, time=(8.9, 11), enter='fade')
s.title('빛으로 남는 향', (.70, .41), 5.0, '#FFFFFF', 'Gowun Batang Bold', track=10, time=(9.3, 11), enter='fade')
s.render()
