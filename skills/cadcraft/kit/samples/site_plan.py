"""대지 배치도: 대지경계, 건물, 이격거리, 주차, 조경. 면적은 도형에서 계산. A3 1/200"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cadkit import Drawing

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'out')
from canvas import area

d = Drawing(OUT / 'site_plan', project='파주 문발동 근린생활시설 신축', company='들녘건축사사무소', client='김예시', author='윤서아', designer='노승우', date='2026-12-24')
s = d.sheet('A-011', '배치도')
v = s.view('배치도', north=12, scalebar=True)

site = [(0, 0), (46000, 0), (46000, 33500), (4500, 36000), (0, 30000)]
v.poly(site, layer='property', legend='대지경계선')
# 도로
v.line((-6000, -8000), (52000, -8000), layer='road')
v.line((-6000, 0), (0, 0), layer='road')
v.line((46000, 0), (52000, 0), layer='road')
v.line((-6000, -4000), (52000, -4000), layer='center')
v.text(8000, -2100, '8 m 도로', 3, bold=True)
# 건물
B = (6000, 18000, 24000, 12000)
v.rect(*B, layer='building')
v.fill([(B[0], B[1]), (B[0] + B[2], B[1]), (B[0] + B[2], B[1] + B[3]), (B[0], B[1] + B[3])], pattern='ANSI31', size=1.5)
v.label(18000, 24600, '근린생활시설', 4, bold=True)
v.label(18000, 22800, '지상 3층 / FL+0.15', 2.6)
v.poly([(17200, 18000), (18800, 18000), (18000, 16800)], layer='thin', fill='60,60,60')
v.text(18000, 16300, '주출입구', 2.4)
# 주차: 도로 쪽 1열, 오른쪽 1열
v.parking(29600, 1800, 7, '확장형', face='N', start=1, car=(2, 5))
v.parking(33100, 1800, 1, '장애인', face='N', start=8)
v.parking(44200, 24500, 5, '일반형', face='W', start=9, car=(10,))
v.line((36500, 0), (36500, 7000), layer='road')
v.line((43500, 0), (43500, 7000), layer='road')
v.text(40000, 1300, '차량 출입구', 2.4)
# 조경
for x in (3000, 7500, 12000, 16500, 21000, 25500):
    v.put('tree', x + 3500, 32900, d=2500)
for y in (6000, 11000, 16000, 21000, 26000):
    v.put('conifer', 2400, y, d=2600)
for x in range(8):
    v.put('shrub', 33500 + x * 1300, 32000, d=1100)
v.put('bench', 36000, 29500)
v.put('bench', 40000, 29500)
v.text(38000, 28000, '휴게 마당', 2.6, bold=True)
v.put('bike', 9000, 17400, n=6)
v.put('manhole', 25500, 13500)
v.put('lamp', 31000, 15000)
v.put('lamp', 7000, 8500)

v.dims('S', [0, 36500, 43500, 46000], at=-8000)
v.dims('E', [0, 33500], at=46000)
v.dim((0, 18500), (6000, 18500), 0)
v.dim((4500, 36000), (46000, 33500), 5)
v.dim((0, 30000), (4500, 36000), 5)
v.dim((6000, 30000), (30000, 30000), 2.4)
v.dim((30000, 18000), (30000, 30000), -5)
v.dims('W', [0, 1800, 7000, 18000, 30000], at=0)

A, b = area(site) / 1e6, B[2] * B[3] / 1e6
gfa = b * 3
s.table([['대지면적', f'{A:,.2f} ㎡', '경계 좌표 계산'], ['건축면적', f'{b:,.2f} ㎡', '24.0 × 12.0 m'], ['연면적', f'{gfa:,.2f} ㎡', '지상 3층'], ['건폐율', f'{b / A:.2%}', ''], ['용적률', f'{gfa / A:.2%}', '']], ['구분', '값', '산출'], '면적 개요')
s.table(**v.parking_table())
s.legend(extra=[('tree', '낙엽 교목'), ('conifer', '상록 교목'), ('shrub', '관목'), ('lamp', '보안등'), ('manhole', '우수 맨홀')])
s.notes(['대지 경계는 받은 치수로 그린 것이며 지적측량 성과로 확정한다.', '용도지역별 건폐율·용적률 한도, 법정 주차대수, 조경 면적은 건축사가 검토한다.', '레벨은 전면 도로 중심을 ±0으로 가정했다.'])
d.save()
