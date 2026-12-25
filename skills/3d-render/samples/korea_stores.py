"""전국 매장 현황: 납작한 시·도 지도 위에 매장 수만큼 정확히 비례하는 기둥이 올라온다. 기둥 굵기가 모두 같아서 넓은 도가 커 보이는 착시가 없다."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio
from callouts import caption
from data3d import base, regions, rise, scale, tag

STORES = {'경기': 214, '서울': 187, '부산': 68, '경남': 57, '인천': 52, '전남광주': 49, '경북': 41, '대구': 40, '충남': 34, '강원': 29, '전북': 28, '대전': 27, '충북': 25, '제주': 22, '울산': 18, '세종': 9}
TOTAL = sum(STORES.values())
UP, MAP = 56, 6

s = Studio('전국매장', '16:9', seconds=5.5, fps=24)
land = base(s, 400, h=3, mat='plastic matt #3F6B73')
area = regions(s, 400, h=MAP, gap=1.3, edge=.9, mat='plastic matt #F4EFE4', islands=.03)
height = scale(STORES, 128)
# Feet are placed by hand so that every one is seen: a column whose foot is hidden cannot be compared.
shift = {'경기': (17, 0), '서울': (0, 0), '인천': (-14, -10), '강원': (16, 0), '충남': (-14, -4), '세종': (-6, 4), '대전': (4, -8), '충북': (20, -8), '경북': (16, 14), '대구': (-6, 0),
         '전북': (0, -2), '경남': (-14, -2), '전남광주': (-4, 0), '부산': (-4, -6), '울산': (6, 12)}
aside = {'울산': (20, -14), '부산': (-20, -30)}                                            # label beside the column where the place above is taken
cols, words = {}, []
for i, (name, n) in enumerate(STORES.items()):                      # the largest first
    x, y, _ = area[name].location / s.u
    x, y = x + shift.get(name, (0, 0))[0], y + shift.get(name, (0, 0))[1]
    if name == '경기':                                               # beside 서울 on one line, so that the eye can compare the two
        y = area['서울'].location.y / s.u
    hot, t = i < 2, .4 + i * .11
    cols[name] = s.cyl(name + ' 기둥', 9.5, height(n), (x, y, MAP), edge=1.4, mat='plastic matt #F0523D' if hot else 'plastic matt #12806F')
    x, y = x + aside.get(name, (0, 0))[0], y + aside.get(name, (0, 0))[1]
    words += [tag(s, f'{n}', (x, y, MAP + height(n) + 9), 17, 'flat #10201F', tilt=UP, font='ExtraBold', time=t + .9),
              tag(s, name, (x, y + 13, MAP + height(n) + 18), 13, 'flat #10201F', tilt=UP, font='SemiBold', time=t + .9)]
rise(s, cols, (.4, 1.7), .11)
s.stage('soft', [land, *cols.values()], color='#6E9EA5', side='left', power=.6)              # seen from above: flat ground gets more light than a front
s.camera([land, *cols.values(), *words], lens=110, up=UP, fill=.93, place=(.665, .5), to={'fill': .955}, ease='even')
ink = '#14252A'
caption(s, '전국 매장', (.055, .775), .038, '#23403F', 'SemiBold')
caption(s, f'{TOTAL}곳', (.055, .66), .12, ink, 'ExtraBold', time=(1.8, 99))
caption(s, f'서울·경기에 {100 * (STORES["서울"] + STORES["경기"]) / TOTAL:.0f}%', (.055, .585), .042, '#B32A17', 'Bold', time=(2.4, 99))
caption(s, '별빛커피(가상) 2026년 9월 말 기준, 단위 곳', (.055, .085), .022, '#23403F', 'Medium')
caption(s, '행정구역 2026년 10월 1일 기준 · 지도: 통계청 SGIS, vuski/admdongkor (CC BY 4.0)', (.055, .052), .022, '#23403F', 'Medium')
s.samples = 40
s.render()
