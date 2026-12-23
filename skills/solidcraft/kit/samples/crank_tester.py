"""움직이는 조립품: 크랭크로 왕복하는 스위치 수명 시험기. 관절, 전 구간 충돌 확인, 행정 검산, 동작 GIF."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sckit import Design, rect, circle, slot

d = Design('스위치 수명 시험기', org='노바랩', by='정하늘', no='NL-31', out=sys.argv[1] if len(sys.argv) > 1 else 'out')
R, ROD = d.param('크랭크_반지름', 15), d.param('연결봉_길이', 70)          # 왕복 거리 = 2 × 15 = 30mm
C = -70                                                                  # 크랭크 축의 x, 슬라이더는 y = 0 위를 움직인다

base = d.part('받침판', 'AL6061', no='NL-31-01', finish='흑색 아노다이징', color='#3a3f45', process='밀링 가공')
base.box(230, 90, 12, at=(0, 0, 0), r=8)
base.hole([(x, y) for x in (-105, 105) for y in (-35, 35)], 'M6', kind='cbore')
base.cyl(24, 10, at=(C, 0, 12))
base.hole((C, 0), 10)
for y in (-17, 17):                                                      # 슬라이더 안내 레일
    base.box(90, 10, 22, at=(45, y, 12))
base.hole([(x, y) for x in (15, 75) for y in (-17, 17)], 'M4', kind='tap', depth=12)

crank = d.part('크랭크', 'SM45C', no='NL-31-02', color='#aeb3b7', process='선삭 후 밀링')
crank.cyl(48, 8, at=(C, 0, 22.5))
crank.cyl(9.95, 22.5, at=(C, 0, 0))
crank.cyl(8, 9, at=(C + R, 0, 30.5))                                     # 핀

rod = d.part('연결봉', 'AL5052', no='NL-31-03', color='#d1763b', process='레이저 절단', finish='없음')
rod.extrude(slot(ROD + 18, 18, (C + R + ROD/2, 0)), 6, at=31, holes=[circle(8.1, (C + R, 0)), circle(8.1, (C + R + ROD, 0))])

X = C + R + ROD
slide = d.part('슬라이더', 'POM', no='NL-31-04', color='#f0efe9', process='밀링 가공')
slide.box(44, 23.8, 18.5, at=(X, 0, 12.2))
slide.cyl(8, 6.8, at=(X, 0, 30.7))
slide.cyl(10, 34, at=(X + 22, 0, 21), axis='x')                          # 스위치를 누르는 봉

cover = d.part('레일 덮개', 'PMMA', no='NL-31-05', color='#a9c6d3', process='레이저 절단', qty=2)
cover.extrude(rect(90, 14, 2, (45, 19)), 3, at=34, holes=[circle(4.5, (x, 17)) for x in (15, 75)])
cover.repeat({'move': (0, 0, 0), 'turn': 180, 'about': (45, 0, 0)})
fix = d.screw('socket_head_cap_screw', 'M4', [(x, y, 37) for x in (15, 75) for y in (-17, 17)], length=10)

d.joint('revolute', base, crank, (C, 0, 20), name='크랭크 축')
d.joint('revolute', crank, rod, (C + R, 0, 33), name='크랭크 핀')
d.joint('slider', base, slide, (X, 0, 20), axis='x', name='안내 레일')
d.joint('revolute', slide, rod, (X, 0, 33), name='슬라이더 핀')
d.motion('한 바퀴', '크랭크 축', [(0, 0), (60, 360)])
d.check_motion('한 바퀴', touching=[(base, crank), (crank, rod), (slide, rod), (base, slide)])
xs = [p[0] for p in d.path_of('한 바퀴', slide, (X, 0, 30.7))]
print(f'왕복 거리 {max(xs) - min(xs):.2f} mm (계산값 {2 * R:g})')
d.check(overhang=False)

d.explode({crank: (0, 0, 40), rod: (0, 0, 75), slide: (0, 0, 32), cover: (0, 0, 58), fix: (0, 0, 80)})
s = d.assembly(views=('top', 'front'), notes=[f'왕복 거리는 크랭크 반지름의 2배인 {2 * R:g}mm다.', '크랭크 축, 핀, 레일에 그리스를 바르고 손으로 한 바퀴 돌려 걸림이 없는지 본다.'])
s.views['top'].dim((C, 0, 30.5), (C + R, 0, 39.5), 'h', side='top', text='R{value}')
d.drawing(base)
d.drawing(rod)
d.drawing(crank)
d.drawing(slide)
d.drawing(cover)
d.save()
d.export()
d.photo('제품사진', turn=-28, tilt=34)
d.motion_gif('한 바퀴', '동작', turn=-28, tilt=38)
