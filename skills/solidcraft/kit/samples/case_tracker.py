"""전자기기 케이스: 화물차용 위치 단말기. 기판 받침, 뚜껑 턱, 나사 4개, 차체 고정 귀, 커넥터 구멍. 3D 프린트용."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sckit import Design, rect, slot

d = Design('화물차 위치 단말기', org='다온로지텍', by='이서연', no='DL-240', out=sys.argv[1] if len(sys.argv) > 1 else 'out')
PL, PW = d.param('기판_길이', 78), d.param('기판_폭', 52)                 # 받은 기판: 78×52×1.6, 구멍은 모서리에서 4mm
T, GAP = d.param('살두께', 2.4), d.param('기판_여유', 1)
SO, HI = d.param('받침_높이', 6), d.param('속_높이', 24)
L, W = PL + (GAP + T) * 2 + 14, PW + (GAP + T) * 2                       # 좌우 7mm는 뚜껑 나사 기둥 자리
H = HI + T
board = [(x * (PL/2 - 4), y * (PW/2 - 4)) for x in (-1, 1) for y in (-1, 1)]
lidpt = [(x * (L/2 - 6), y * (W/2 - 6)) for x in (-1, 1) for y in (-1, 1)]

body = d.part('몸체', 'PC', no='DL-240-01', color='#3b4248', process='3D 프린트', note=['출력 방향: 바닥면을 베드에 놓는다. 서포트 없이 출력한다(벽 구멍의 윗변은 그대로 이어진다).', '나사 자리 Ø2.5는 M3 나사가 직접 물리는 구멍이다.'])
body.box(L, W, H, r=7)
body.shell(T)
for p in lidpt:
    body.cyl(8, HI, at=(*p, T))
for p in board:
    body.cyl(7, SO, at=(*p, T))
body.hole(lidpt, 2.5, depth=12)
body.hole(board, 2.5, depth=SO - 1)
for s in (-1, 1):                                                        # 차체에 붙이는 귀
    body.extrude(rect(13, 30, 5, at=(s * (L/2 + 5.5), 0)), 4)
    body.extrude(slot(12, 5.5, at=(s * (L/2 + 6), 0), vertical=True), 4, cut=True)
body.extrude(rect(13, 8, 1.5, at=(0, T + SO + 1.6 + 3.5)), 12, on='xz', at=-W/2 - 5, cut=True)      # USB-C 플러그가 들어가는 구멍
body.hole([(-26, 15)], 6.6, face='-y')                                    # 안테나 커넥터(SMA)

lid = d.part('뚜껑', 'PC', no='DL-240-02', color='#59636b', process='3D 프린트', note=['출력 방향: 윗면을 베드에 놓는다.'])
lid.box(L, W, 3, at=(0, 0, H), r=7)
lid.extrude(rect(L - 2*T - 18, W - 2*T - .6, 4), -2, at=H, holes=[rect(L - 2*T - 22, W - 2*T - 4.6, 2)])     # 몸체 안으로 들어가는 턱
lid.hole(lidpt, 'M3')
lid.hole([(22, 12), (30, 12)], 3)                                         # 상태 표시 LED
lid.text('DAON', (-18, 0), 7, depth=-.6, z=H + 3, cut=True)

pcb = d.part('기판', 'FR4', no='받은 부품', color='#1f6b4a', process='고객 제공', bought=True)
pcb.box(PL, PW, 1.6, at=(0, 0, T + SO))
pcb.hole(board, 3.2)
pcb.box(9, 7, 3.2, at=(0, -PW/2 + 3.5, T + SO + 1.6))
pcb.box(22, 18, 2.6, at=(-14, 6, T + SO + 1.6))

lid.print_face('+z')
body.print_face('-z')
fix = d.screw('pan_head_screw', 'M3', [(*p, H + 3) for p in lidpt], length=12)
bfix = d.screw('pan_head_screw', 'M3', [(*p, T + SO + 1.6) for p in board], length=6)
d.check(gap=.15)

d.explode({lid: (0, 0, 46), fix: (0, 0, 66), pcb: (0, 0, 16), bfix: (0, 0, 30)})
d.assembly(notes=['뚜껑 나사는 손 드라이버로 조인다. 전동 공구를 쓰면 나사 자리가 뭉개질 수 있다.'])
d.drawing(body)
d.drawing(lid)
d.save()
d.export(mf=True)
d.photo('제품사진', turn=28, tilt=30)
d.photo('분해사진', turn=28, tilt=20, explode=True, look='warm')
