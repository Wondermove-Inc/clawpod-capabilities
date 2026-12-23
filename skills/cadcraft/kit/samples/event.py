"""행사장 배치도: 부스 번호, 무대, 좌석, 통로 폭, 부스 배정표. A3 가로"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cadkit import Drawing

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'out')
d = Drawing(OUT / 'event', project='2027 지역상생 소상공인 박람회', company='(주)마당기획', client='예시시 경제진흥과', author='최유진', date='2026-12-24')
s = d.sheet('E-01', '전시홀 배치도')
v = s.view('전시홀 배치도', scalebar=True)
W, H = 48000, 30000
v.box(0, 0, W, H, t=300, kind='rc')
for x in (12000, 24000, 36000):
    v.column(x, 0, 800)
    v.column(x, H, 800)
v.door(9000, -150, 3000, kind='double', open='S')
v.door(39000, -150, 3000, kind='double', open='S')
v.door(48150, 6000, 1800, kind='double', open='E')
v.door(-150, 6000, 1800, kind='double', open='W')
v.door(17000, 30150, 4000, kind='shutter', open='N')

# 부스 4열: 등을 맞댄 두 줄씩
no = 0
for row, (y, face) in enumerate(((5200, 'S'), (8200, 'N'), (14200, 'S'), (17200, 'N'))):
    for i in range(8):
        x = 5500 + i * 3000
        no += 1
        v.put('booth', x, y, face=face)
        v.text(x, y + (-1 if face == 'N' else 1) * 900, f'A{no:02}', 2.6, bold=True, mask=True)

# 무대와 좌석
v.put('stage', 39500, 29550, w=10000, d=3600)
v.put('screen', 39500, 29400, w=6000, d=150)
v.put('lectern', 35500, 26900)
rows, cols = 9, 7
for r in range(rows):
    for c in range(2 * cols):
        x = 39500 + (c - cols + .5) * 600 + (750 if c >= cols else -750)
        v.put('chair', x, 23500 - r * 950, face='N')
seats = rows * 2 * cols

# 운영 시설
v.put('reception', 18500, 1500, face='S', w=4000, seats=3)
v.put('booth', 39500, 9500, counter=False, w=6000, d=3000)
v.text(39500, 9500, '운영본부', 2.8, bold=True)
for x in (32500, 34500):
    v.put('cafe_table', x, 3000, n=4)
v.put('cafe_table', 36500, 3000, n=4)
v.text(34500, 4700, '휴게', 2.6, bold=True)
v.text(18500, 2950, '접수·안내', 2.6, bold=True)
for x, y in ((500, 15000), (47500, 15000), (500, 29000), (30000, 500)):
    v.put('extinguisher', x, y, size=.7)

v.text(16000, 11200, '중앙 통로', 2.8, bold=True, mask=True)
v.text(16000, 24000, '하역·준비 공간', 2.8, bold=True)
v.dim((28700, 9700), (28700, 12700), 5)
v.dims('N', [0, 48000])
v.dims('S', [0, 4000, 28000, 48000])
v.dims('W', [0, 3700, 9700, 12700, 18700, 30000], overall=True)

s.table([['무대', '10.0 × 3.6 m', 1], ['기본 부스', '3 × 3 m', no], ['운영본부', '6 × 3 m', 1], ['관람 좌석', '접이의자', seats], ['소화기', '비치 위치', 4]], ['구분', '규격', '수량'], '시설 수량표')
s.table([['A01–A08', '식품·가공'], ['A09–A16', '공예·생활'], ['A17–A24', '뷰티·패션'], ['A25–A32', '서비스·체험']], ['부스', '업종'], '부스 배정')
s.notes(['부스 사이 주 통로는 3.0 m로 비워 둔다.', '전기는 부스당 1 kW를 가정했으며 추가 신청분은 별도 표로 관리한다.', '무대·트러스 하중과 피난 계획은 행사장 및 관할 소방서와 협의한다.', '홀 치수는 대관처 도면과 대조 후 확정한다.'])
d.save()
