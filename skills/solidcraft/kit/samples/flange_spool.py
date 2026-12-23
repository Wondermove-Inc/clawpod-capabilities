"""배관: 냉각수 배관용 플랜지 단관. 회전체, 볼트 구멍 PCD, 용접 개선, 단면도."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sckit import Design
import math

d = Design('냉각수 플랜지 단관', org='한결플랜트', by='서지훈', no='HG-50A', out=sys.argv[1] if len(sys.argv) > 1 else 'out')
# 현장 실측값: 상대 플랜지 바깥지름 155, 볼트 중심원 120, 볼트 구멍 19 네 개, 관 바깥지름 60.5
OD, PCD, T = d.param('플랜지_바깥지름', 155), d.param('볼트_중심원', 120), d.param('플랜지_두께', 16)
PIPE, WALL, LEN = d.param('관_바깥지름', 60.5), d.param('관_두께', 3.9), d.param('관_길이', 140)

f = d.part('플랜지', 'SS275', no='HG-50A-01', finish='외면 방청 도장', process='선삭, 드릴')
f.cyl(OD, T)
f.cyl(96, 2, at=(0, 0, -2))                                              # 가스켓이 닿는 턱
f.cyl(PIPE + 1, T + 4, at=(0, 0, -3), cut=True)
f.hole([(PCD/2 * math.cos(math.pi/4 + i * math.pi/2), PCD/2 * math.sin(math.pi/4 + i * math.pi/2)) for i in range(4)], 19)
f.chamfer(lambda e: abs(e['mid'][2] - 16) < .01 and e['length'] > 400, 1)

d.material('SPP', 7.85, '#8b8f93', .5, .5, 'SPP (배관용 탄소강관)')
p = d.part('관', 'SPP', no='HG-50A-02', process='절단', finish='외면 방청 도장')
p.cyl(PIPE, LEN, at=(0, 0, 3))
p.cyl(PIPE - 2*WALL, LEN + 2, at=(0, 0, 2), cut=True)
f.repeat({'turn': 180, 'axis': 'x', 'about': (0, 0, LEN/2 + 3)})                       # 반대쪽 끝에 뒤집어 한 장 더

d.check()
s = d.general(title='냉각수 플랜지 단관 조립도', views=('right', 'top'), section={'y': 0, 'of': 'top'}, iso='iso', notes=[
    '플랜지 안팎을 둘레 전체 필릿 용접한다. 목 길이 4mm, 안쪽 비드는 가스켓 면보다 튀어나오지 않게 한다.', '두 플랜지의 볼트 구멍은 같은 각도로 맞춘다(어긋남 1° 이하).',
    '가스켓 면은 용접 후 다시 가공하고 도장하지 않는다.', '상대 플랜지는 현장 실측값이다. 압력 등급은 확인하지 않았으므로 발주 전에 배관 사양서와 대조한다.'])
v = s.views['section A']
v.callout((PIPE/2 - WALL, 0, LEN + 3), f'관 Ø{PIPE:g}×{WALL:g}')
v.dim((0, 0, 3), (0, 0, LEN + 3), 'v', side='right', text='관 {value}')
d.drawing(f)
d.save()
d.export()
d.photo('제품사진', turn=35, tilt=22, look='paper')
