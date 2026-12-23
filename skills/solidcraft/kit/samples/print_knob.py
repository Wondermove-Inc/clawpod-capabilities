"""3D 프린트 교체 부품: 실측한 치수로 다시 만든 가스레인지 손잡이. D자 축 구멍, 손가락 홈, 출력 방향."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sckit import Design, num
import math

d = Design('가스레인지 손잡이', by='김하람', no='', out=sys.argv[1] if len(sys.argv) > 1 else 'out')
# 버니어 캘리퍼스로 잰 값: 축 지름 6.0, D자 평면까지 4.6, 축 길이 18, 옛 손잡이 바깥지름 42, 높이 26
SHAFT, FLAT, DEEP = d.param('축_지름', 6.0), d.param('축_평면', 4.6), d.param('축_깊이', 17)
OD, H = d.param('바깥지름', 42), d.param('전체_높이', 26)
GAP = d.param('출력_여유', .25)                                          # FDM 구멍은 작게 나온다. 헐거우면 0.15로

k = d.part('손잡이', 'PETG', color='#2b2e31', process='3D 프린트(FDM)', note=['출력 방향: 윗면(표시선 있는 면)을 베드에 놓는다. 서포트 없이 출력한다(손가락 홈 끝의 좁은 턱은 그대로 이어진다).', '적층 0.2, 벽 4줄, 채움 40% 이상.',
           '축 구멍은 축보다 0.25mm 크게 그렸다. 먼저 구멍 부분만 짧게 뽑아 끼워 본다.', '불꽃 가까이에 쓰는 부품이다. PETG는 약 80℃에서 무르므로 옛 부품이 뜨거워졌다면 내열 재료로 바꾼다.'])
k.revolve([(0, 0), (OD/2 - 3, 0), (OD/2, 3), (OD/2, 9), (OD/2 - 5, 15, 3), (OD/2 - 5, H - 1.5), (OD/2 - 6.5, H), (0, H)])
for i in range(12):                                                      # 손가락 홈 12줄
    a = 2 * math.pi * i / 12 + math.pi / 12
    k.cyl(5, H, at=((OD/2 - 3.6) * math.cos(a), (OD/2 - 3.6) * math.sin(a), 15), cut=True)
k.cyl(30, 9, at=(0, 0, 0), cut=True)                                     # 아래쪽 빈 곳
k.cyl(14, 9, at=(0, 0, 0))                                               # 축을 잡는 기둥
r = (SHAFT + GAP) / 2
f = FLAT + GAP - r
half = math.sqrt(float(r)**2 - float(f)**2)
k.cyl(SHAFT + GAP, DEEP, at=(0, 0, 0), cut=True)
k.box(SHAFT + 2, 3, DEEP, at=(0, f + 1.5, 0))                            # 구멍 안에 D자 평면을 세운다
k.box(2, 12, .8, at=(0, 9, H - .8), cut=True)                            # 위치 표시선
k.print_face('+z')
d.check(wall=1.6)
s = d.drawing(k, section={'x': 0}, views=['top', 'bottom', 'front'], tol='c')
s.drop('Ø32.4')
s.views['bottom'].callout((0, f, 0), f'D자 평면: 맞은편에서 {num(FLAT + GAP):g}')
v, t = s.views['front'], s.views['top']
v.dim((OD/2, 0, 0), (OD/2, 0, 9), 'v', side='right')                     # 비탈 시작
v.dim((OD/2, 0, 0), (0, 0, 15), 'v', side='right', text='{value} (홈 시작)')
t.dim((0, 0, H), (-1, 3, H), 'v', side='left')                           # 표시선은 중심에서 3부터 가장자리까지
d.save()
d.export(mf=True, stl=True)
d.photo('제품사진', turn=20, tilt=32)
