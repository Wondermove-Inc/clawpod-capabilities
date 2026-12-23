"""용접 철골: 각관 작업대. 부재는 규격 이름으로 만들고, 절단 목록·부재표·구멍 위치까지 한 벌로 낸다."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sckit import Design

d = Design('검사실 작업대', org='태광철구', by='오세훈', no='TK-900', out=sys.argv[1] if len(sys.argv) > 1 else 'out')
L, W, H = d.param('가로', 1500), d.param('세로', 700), d.param('높이', 850)
S, TT, FOOT = 40, 24, 45                                                 # 각관 40×40×2, 상판 24mm, 조절발 45mm(구매품)
PL, LOW = 6, 520                                                         # 발판 두께, 위아래 가로대 사이
SEC, COAT = f'□{S}×{S}×2', '방청 하도 후 분체도장 RAL 7016'
x, y, top, low = L/2 - S/2, W/2 - S/2, H - TT, FOOT + PL
kw = dict(color='#4a4f54', finish=COAT)

leg = d.member('다리', SEC, top - low, (-x, -y, low), 'z', no='TK-900-01', **kw).repeat((2*x, 0, 0), (0, 2*y, 0), (2*x, 2*y, 0))
rail = d.member('상부 가로대', SEC, L - 2*S, (-L/2 + S, -y, top - S/2), 'x', no='TK-900-02', **kw)
side = d.member('세로대', SEC, W - 2*S, (-x, -W/2 + S, top - S/2), 'y', no='TK-900-03', **kw).repeat((2*x, 0, 0), (0, 0, -LOW), (2*x, 0, -LOW))
back = d.member('하부 가로대', SEC, L - 2*S, (-L/2 + S, y, top - S/2 - LOW), 'x', no='TK-900-04', **kw)
mid = d.member('중간 보강대', SEC, W - 2*S, (0, -W/2 + S, top - S/2), 'y', no='TK-900-05', **kw)

SX = (-600, -250, 250, 600)                                              # 상판 고정 나사 자리
rail.hole([(a, -y) for a in SX], 'M5', kind='csk', face='-z', all=True)  # 아래에서 각관 위아래를 뚫고, 나사 머리 자리를 판다(용접 전)
rail.repeat((0, 2*y, 0))

plate = d.part('발판', 'SS275', no='TK-900-06', process='t6 레이저 절단', **kw)
plate.box(70, 70, PL, at=(-x, -y, FOOT), r=6)
plate.hole((-x, -y), 'M10', kind='tap')
plate.repeat((2*x, 0, 0), (0, 2*y, 0), (2*x, 2*y, 0))
foot = d.foot('조절발', (-x, -y, FOOT), height=FOOT, base=50, thread='M10', mass=120, no='구매품').repeat((2*x, 0, 0), (0, 2*y, 0), (2*x, 2*y, 0))

board = d.part('상판', '자작합판', no='TK-900-07', finish='수성 바니시 2회', process='t24, 모서리 R2')
board.box(L + 40, W + 40, TT, at=(0, 0, top), r=8)
board.fillet('>z', 2)
board.hole([(a, b) for a in SX for b in (-y, y)], 3.2, depth=18, face='-z')     # 나사못 길잡이 구멍, 아래에서 18
fix = d.screw('wood_screw', '5', [(a, b, top - S) for a in SX for b in (-y, y)], length=60, way='+z', name='나사못 5×60')
d.check(overhang=False)

frame = [leg, rail, side, back, mid, plate]
cols = [('번호', 'item', 'centre', 11), ('부재', 'name', 'left', 34), ('규격 · 절단 길이', 'description', 'left', 52), ('재질', 'material', 'left', 48), ('수량', 'quantity', 'centre', 12)]
d.explode({board: (0, 0, 260), fix: (0, 0, -160), foot: (0, 0, -120)})
d.assembly(title='검사실 작업대 조립도', views=('front', 'right'), columns=cols, tol='c', notes=['상판은 나사못으로 아래에서 고정한다. 조절발로 수평을 맞춘다(높이는 조절발 가운데 기준).'])
s = d.general(title='용접 틀 제작도', only=frame, tol='c', notes=[
    '지시 없는 이음부는 둘레 전체 필릿 용접, 목 길이는 관 두께(2mm)에 맞춘다.', '용접 비드 중 상판이 닿는 면은 갈아서 평평하게 한다.',
    '용접 후 틀의 대각선 길이 차이는 3mm 이하, 발판 4곳은 한 평면에 맞춘다.', '하중 조건을 받지 않아 강도 계산은 포함하지 않았다.'])
f, r = s.views['front'], s.views['right']
rung = top - S - LOW                                                     # 아래 가로대 밑면
f.dim((-L/2, -W/2, low), (L/2, -W/2, low), 'h', side='bottom')
f.dim((-L/2, -W/2, low), (-L/2 + S, W/2, rung), 'v', side='left')
f.dim((-L/2 + S, W/2, rung), (-L/2 + S, -W/2, top - S), 'v', side='left')
f.callout((-420, -W/2, top - S + 4), SEC)
r.dim((L/2, -W/2, low), (L/2, W/2, low), 'h', side='bottom')
d.cut_list(notes=['길이는 다듬은 치수다. 톱날 여유와 도금·도장 여유는 따로 둔다.'])
r = d.drawing(rail, notes=['나사 구멍은 위아래 벽을 한 번에 뚫고, 머리 자리는 아랫면에만 판다.'])
r.drop('C2')
r.views['section A'].callout((-600 + 5.2, -y, top - S), '4×접시자리파기 Ø10.4×90°\n아랫면만')
d.drawing(plate)
d.drawing(board, notes=['Ø3.2는 아랫면에서 뚫는 길잡이 구멍이다. 관통하지 않는다.', '윗면 둘레 모서리는 R2로 다듬는다.']).drop('R2')
d.save()
d.export()
d.photo('제품사진', turn=32, tilt=16, look='warm')
