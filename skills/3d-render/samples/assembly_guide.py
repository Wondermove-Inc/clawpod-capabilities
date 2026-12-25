"""조립 설명서 한 쪽: 선으로만 그린 분해도, 번호, 방향 화살표, 부품표 (스틸, A4). line_look() turns any model into a drawing."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import *
from technical import bolt, line_look, washer
from callouts import arrow, caption, number

s = Studio('조립 설명서', (1240, 1754), unit='mm')
INK, ACCENT = '#17191C', '#E8501E'
W, D, H, T = 560, 290, 940, 18
rows = (0, 300, 600, H - T)

left = s.box('왼쪽 판', T, D, H, (-W / 2 - T / 2, 0, 0), edge=1)
right = s.box('오른쪽 판', T, D, H, (W / 2 + T / 2, 0, 0), edge=1)
shelves = [s.box('선반', W, D - 10, T, (0, 5, z), edge=1) for z in rows]
back = s.box('뒤판', W + 2 * T - 8, 5, H - 8, (0, D / 2 + 2.5, 4), edge=.5)
holes = [(y, z + T / 2) for z in rows for y in (-95, 95)]
for y, z in holes:                                                       # holes in the side that comes now
    h = s.cyl('구멍', 9, 60, edge=0)
    s.cut(right, s.put(h, (W / 2 - 20, y, z), (0, 90, 0)))
    s.cut(shelves[rows.index(z - T / 2)], s.put(s.cyl('구멍', 7, 40, edge=0), (W / 2 - 38, y + 0, z), (0, 90, 0)))
OUT = 190
right.location.x += OUT * s.u
back.location.y += 260 * s.u
screws, rings = [], []
for y, z in holes:
    screws.append(s.put(bolt(s, 11, 58, 'button', thread=False), (W / 2 + OUT + T + 120, y, z), (0, 90, 0)))
    rings.append(s.put(washer(s, 11), (W / 2 + OUT + T + 62, y, z), (0, 90, 0)))

all_ = [left, right, back, *shelves, *screws, *rings]
s.camera(all_, turn=34, up=24, fill=.70, place=(.5, .47), flat=True)
line_look(s, all_, line=INK, accent={right: '#FFE3D6'}, shade=.10, width=.0011)

# the drawing explains itself: dashes where a screw goes, arrows for the parts
for (y, z), w in zip(holes, screws):
    arrow(s, (W / 2 + OUT + T + 56, y, z), (W / 2 + 14, y, z), color=INK, width=.0011, head=.0001, dash=.006)
arrow(s, (W / 2 + OUT - 10, -D / 2 - 40, 455), (W / 2 + 30, -D / 2 - 40, 455), width=.006, head=.026, color=ACCENT)
arrow(s, (-60, D / 2 + 250, H + 60), (-60, D / 2 + 50, H + 60), width=.006, head=.026, color=ACCENT)
for n, thing, at in ((1, (left, (20, -40, 150)), None), (2, shelves[2], None), (3, right, None), (4, (back, (150, 0, 330)), None), (5, screws[7], (.885, .745))):
    number(s, thing, n, at, size=.017)

caption(s, '3', (.075, .888), .080, INK, 'ExtraBold')
caption(s, '오른쪽 판과 뒤판 끼우기', (.155, .919), .026, INK, 'Bold')
caption(s, '오른쪽 판을 선반 네 장의 구멍에 맞추고 볼트 8개를 손으로 먼저 조입니다.', (.155, .892), .0165, INK, 'Medium', track=0)
caption(s, '뒤판을 홈에 밀어 넣어 직각을 잡은 뒤 육각 렌치로 끝까지 조이세요.', (.155, .870), .0165, INK, 'Medium', track=0)

for i, (n, name, q) in enumerate(((1, '왼쪽 판', '1개'), (2, '선반', '4개'), (3, '오른쪽 판', '1개'), (4, '뒤판', '1개'), (5, '볼트 M6 × 50, 와셔', '8개'))):
    x = (.075, .235, .365, .535, .665)[i]
    caption(s, str(n), (x, .072), .020, ACCENT, 'Bold'); caption(s, name, (x, .046), .0155, INK, 'SemiBold', track=0); caption(s, q, (x, .025), .0145, INK, 'Medium', track=0)
s.render()
