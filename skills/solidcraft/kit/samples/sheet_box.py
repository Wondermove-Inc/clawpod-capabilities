"""판금: 벽걸이 통신함 몸체. 네 면 절곡, 환기 구멍, 벽 고정 열쇠구멍, 뚜껑 고정 날개. 전개도와 레이저용 DXF."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sckit import Design, rect, circle, slot

d = Design('벽걸이 통신함', org='우진테크', by='최민석', no='WJ-52', out=sys.argv[1] if len(sys.argv) > 1 else 'out')
A, B, H = d.param('가로', 260), d.param('세로', 180), d.param('깊이', 60)
t = d.param('판두께', 1.2)

b = d.part('몸체', 'SECC', no='WJ-52-01', finish='분체도장 RAL 7035, 반광', color='#cfd2cd', process='레이저 절단, 절곡')
b.sheet(rect(A, B), t, r=1.2, holes=[circle(5.5, (x, -62)) for x in (-90, 90)] + [slot(60, 4, (0, y)) for y in range(-24, 25, 12)])
for x in (-90, 90):                                                      # 나사 머리는 큰 구멍으로 넣고, 목은 긴 구멍에 걸린다
    b.extrude(circle(9, (x, 58)), t, cut=True)
    b.extrude(rect(4.5, 12, 0, (x, 64)), t, cut=True)
for p in ((0, -B/2, t), (0, B/2, t), (-A/2, 0, t), (A/2, 0, t)):          # 네 벽: 윗면 모서리를 고르면 위로 접힌다
    b.bend(p, H)
b.bend((0, -B/2 + t, H), 18, start=2, end=2)                             # 뚜껑 고정 날개: 안쪽 모서리를 고르면 안으로 접힌다
b.bend((0, B/2 - t, H), 18, start=2, end=2)
b.hole([(x, y) for x in (-100, 100) for y in (-B/2 + 10, B/2 - 10)], 5.4)      # M4 클린치 너트 자리: 얇은 판에는 탭을 내지 않는다
b.hole([(x, 32) for x in (-60, -30, 0, 30, 60)], 20.5, face='-y')         # 케이블 그랜드

s = d.drawing(b, notes=['도장 전에 너트 나사산을 막고, 접지 자리(내부 바닥 Ø5.5 주위)는 도장하지 않는다.'])
s.drop('2×R4.5', '4×Ø5.4')
s.views['top'].callout((100 + 2.7, 80, H), '4×Ø5.4 관통\nM4 클린치 너트 압입')
s.views['top'].callout((90 + 2.25, 68, 0), '2×열쇠구멍 Ø9, 목 폭 4.5\n원 중심에서 목 끝까지 12')
d.flat(b)
d.save()
d.export()
d.photo('제품사진', turn=30, tilt=34)
