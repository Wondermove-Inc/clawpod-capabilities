"""절삭 가공품: 이송축 베어링 블록. 끼워맞춤 공차, 자리파기, 탭, 모따기가 있는 알루미늄 부품."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sckit import Design, num

d = Design('이송축 베어링 블록', org='세림오토메이션', by='박준호', no='SR-1107', rev='A', out=sys.argv[1] if len(sys.argv) > 1 else 'out')
L, W, H = d.param('길이', 96), d.param('폭', 40), d.param('높이', 62)
BASE, AXIS = d.param('밑판_두께', 14), d.param('축_높이', 36)             # 축 중심은 바닥에서 36mm
BORE, BW = d.param('베어링_바깥지름', 32), d.param('베어링_폭', 9)      # 6002 베어링: 15×32×9
STEP, SHAFT = d.param('턱_안지름', 26), d.param('축_지름', 15)

b = d.part('베어링 블록', 'AL6061', no='SR-1107-01', finish='백색 아노다이징', process='밀링 가공')
b.extrude([(-L/2, 0), (L/2, 0), (L/2, BASE), (26, BASE, 6), (26, H, 8), (-26, H, 8), (-26, BASE, 6), (-L/2, BASE)], W, on='xz', at=-W/2)
b.cyl(BORE, BW, at=(0, -W/2, AXIS), axis='y', cut=True)                   # 앞쪽 베어링 자리
b.cyl(BORE, BW, at=(0, W/2 - BW, AXIS), axis='y', cut=True)                # 뒤쪽 베어링 자리
b.cyl(STEP, W, at=(0, -W/2, AXIS), axis='y', cut=True)                     # 관통부, 베어링 턱을 남긴다
b.hole([(x, y) for x in (-(L/2 - 11), L/2 - 11) for y in (-(W/2 - 9), W/2 - 9)], 'M6', kind='cbore')
b.hole([(x, z) for x in (-19, 19) for z in (AXIS - 17, AXIS + 17)], 'M4', kind='tap', depth=10, face='-y')     # 앞 커버용
b.hole((0, 0), 'M5', kind='tap')                                         # 위쪽 그리스 니플
b.chamfer(lambda e: abs(abs(e['mid'][0]) - num(L)/2) < .01 and abs(e['mid'][1]) < .01, 1)

bush = d.part('축', 'SM45C', no='SR-1107-02', process='선삭', finish='고주파 열처리', color='#8d9196')
bush.cyl(SHAFT, 120, at=(0, -60, AXIS), axis='y')
bush.chamfer(lambda e: e['mid'][1] < -59 or e['mid'][1] > 59, 1)

s = d.drawing(b, section={'x': 0}, views=['top', 'front'], notes=['지시 없는 모서리는 C0.3으로 제거한다.', '베어링 자리 두 곳은 한 번 고정한 상태에서 가공한다.', '공차가 붙은 치수는 표면처리 후 기준이다.'])
v = s.views['section A']
v.dim((0, -W/2, AXIS - BORE/2), (0, -W/2, AXIS + BORE/2), 'v', side='left', text='2×Ø{value}', tol='H7')
v.dim((0, -W/2, AXIS + BORE/2), (0, -W/2 + BW, AXIS + BORE/2), 'h', side='top', tol='+0.1')       # 깊이는 +0.1/0: 베어링이 튀어나오지 않게
v.dim((0, 0, 0), (0, 0, AXIS), 'v', side='right', tol='±0.02')
s.drop(f'Ø{STEP:g} 관통')
s.views['front'].callout((STEP/2, -W/2 + BW, AXIS), f'Ø{STEP:g} 관통\n양쪽 Ø{BORE:g} H7 깊이 {BW:g}')
k = d.drawing(bush, views=['front', 'right'], section=None)
k.views['right'].dim((0, -59, AXIS - SHAFT/2), (0, -59, AXIS + SHAFT/2), 'v', side='left', text='Ø{value}', tol='h6')
d.check()
d.save()
d.export()
d.photo('제품사진', turn=32, tilt=24)
