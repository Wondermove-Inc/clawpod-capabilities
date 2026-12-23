"""가구 · 진열대: 끼워 맞춤 합판 진열대. 홈 폭은 실제 판 두께에 맞춘 이름 있는 치수, 판별 도면과 CNC용 DXF."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sckit import Design, rect

d = Design('매장 진열대', org='결가구', by='한지우', no='GG-118', out=sys.argv[1] if len(sys.argv) > 1 else 'out')
W, D, H = d.param('폭', 600), d.param('깊이', 320), d.param('높이', 900)
T, FIT = d.param('판_두께', 15), d.param('끼움_여유', .3)                 # 합판은 실측 두께를 넣고, 홈은 0.3mm 넓게
lvl = [120, 400, 680]                                                    # 선반 밑면 높이
IN = 40                                                                  # 옆판이 선반 끝에서 들어온 거리

sides = []
side = d.part('옆판', '자작합판', no='GG-118-01', finish='수성 바니시 2회', process='CNC 재단', color='#dcbf92')
side.extrude([(-D/2, 0), (-D/2 + 60, 0), (-D/2 + 90, 40, 20), (D/2 - 90, 40, 20), (D/2 - 60, 0), (D/2, 0), (D/2, H, 40), (-D/2 + 70, H, 60), (-D/2, H - 260, 80)],
             T, on='yz', at=-W/2 + IN)
for z in lvl:                                                            # 앞쪽 절반에 선반이 끼워지는 홈
    side.box(T + 4, D/2 + .5, T + FIT, at=(-W/2 + IN + T/2, -D/4, z - FIT/2), cut=True)
side.repeat((W - 2*IN - T, 0, 0))

shelf = d.part('선반', '자작합판', no='GG-118-02', finish='수성 바니시 2회', process='CNC 재단', color='#e6cfa6')
shelf.box(W, D, T, at=(0, 0, lvl[0]), r=12)
for s in (-1, 1):                                                        # 뒤쪽 절반에 옆판이 끼워지는 홈
    shelf.box(T + FIT, D/2 + .5, T + 4, at=(s * (W/2 - IN - T/2), D/4, lvl[0] - 2), cut=True)
shelf.repeat(*[(0, 0, z - lvl[0]) for z in lvl[1:]])

d.explode({side: (0, 0, 0), shelf: (0, -430, 0)})
d.check(overhang=False)
d.assembly(views=('front', 'right'), notes=['조립: 선반을 앞에서 밀어 넣는다. 못과 접착제 없이 분해할 수 있다.', '판 두께를 실측해 홈 폭을 정한다. 홈은 판보다 0.3mm 넓게 가공한다.', '진열 무게는 받지 않았다. 무거운 물건은 뒤판을 추가해 옆으로 흔들리지 않게 한다.'])
d.drawing(side, views=['front', 'right'], section=None, notes=['겉면 결 방향은 높이 방향으로 둔다.', '보이는 모서리는 R1로 사포질한다.'])
d.drawing(shelf, section=None, notes=['겉면 결 방향은 폭 방향으로 둔다.', '보이는 모서리는 R1로 사포질한다.'])
d.cut_dxf(side, face='x')
d.cut_dxf(shelf, face='z')
d.save()
d.export()
d.photo('제품사진', turn=34, tilt=12, look='warm', size=(1200, 1400))
