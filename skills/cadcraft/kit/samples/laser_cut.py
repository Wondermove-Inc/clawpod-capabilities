"""레이저 재단: 5T 합판 3단 소품 진열대. 1:1 재단 배치도와, 절단선만 담은 DXF"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cadkit import Drawing

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'out')
T = 5                                                                    # 판 두께 = 홈 폭
d = Drawing(OUT / 'laser_cut', project='매장용 3단 소품 진열대', company='나무결공방', author='신예린', field='mech', date='2026-12-24',
            general=['치수 단위: mm', '재질: 자작합판 5T', '절단 폭(커프) 보정은 가공 업체에서 한다', '적색 CUT: 절단, 청색 ENGRAVE: 각인'])
s = d.sheet('NG-2612-03', '3단 소품 진열대 재단도', extra={'재질': '자작합판 5T', '원판': '900 × 600', '가공': 'CO2 레이저', '제작 수량': '1 SET'})


def tabbed(w, h, at, tab=40):
    """w×h 판의 좌우에 두께만큼 튀어나온 촉. at = 촉 중심의 높이들"""
    right = [p for y in at for p in ((w, y - tab / 2), (w + T, y - tab / 2), (w + T, y + tab / 2), (w, y + tab / 2))]
    left = [p for y in reversed(at) for p in ((0, y + tab / 2), (-T, y + tab / 2), (-T, y - tab / 2), (0, y - tab / 2))]
    return [(0, 0), (w, 0), *right, (w, h), (0, h), *left]


def slot(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


INNER = 230                                                              # 옆판 사이 안쪽 폭
side = [(0, 0), (200, 0), (200, 60), (110, 330, .4142), (90, 350), (0, 350)]
SHELF = (25, 125, 225)                                                   # 선반 높이
BACK = 6                                                                 # 뒤판까지 남기는 살
side_slots = [slot(BACK + T + 10, y, 40, T) for y in SHELF] + [slot(BACK, y - 20, T, 40) for y in (80, 180, 300)]
parts = [('옆판', side, 2, side_slots, [(80, 15, '옆판', 8)]),
         ('뒤판', tabbed(INNER, 330, (60, 160, 280)), 1, [(INNER / 2, 300, 12)], [(INNER / 2, 165, '뒤판', 8)]),
         ('선반', tabbed(INNER, 60, (30,)), 3, [], [(INNER / 2, 30, '선반', 8)])]

v = s.view('재단 배치 (원판 900 × 600)')
info = v.nest(parts, (900, 600), gap=8, margin=10)
v.dims('N', [0, 900])
v.dims('W', [0, 600])

a = s.view('조립 옆모습')
a.poly(side, layer='part')
a.rect(BACK, 20, T, 330, layer='hidden')
for y in SHELF:
    a.rect(BACK + T, y, 60, T, layer='hidden')
a.dims('S', [0, 200])
a.dims('W', [0, *SHELF, 350], overall=True)
a.leader(BACK + T / 2, 320, '뒤판', (-14, 10))
a.leader(60, SHELF[2] + T / 2, '선반 3개', (24, 14))
size = {p[0]: f'{p[3]:g} × {p[4]:g}' for p in info['placed']}
s.table([[i, name, size[name], count] for i, (name, _, count, *_) in enumerate(parts, 1)], ['번호', '부품', '크기(mm)', '수량'], '부품표')
s.table([['절단 길이', f"{info['cut_m']:.2f} m"], ['피어싱', f"{info['pierces']}곳"], ['원판 사용률', f"{info['use']:.0%}"], ['원판 수', f"{info['sheets']}장"]], ['항목', '값'], '가공 정보')
s.notes(['홈 폭은 판 두께 5.0과 같다. 실제 합판 두께를 재서 다르면 T 값을 바꿔 다시 만든다.', '본 가공 전에 자투리로 홈 하나를 시험 절단한다.', '재단용 파일: laser_cut-cut.dxf (1:1, mm).'], width=58)
d.save()
d.cut_file(v)
