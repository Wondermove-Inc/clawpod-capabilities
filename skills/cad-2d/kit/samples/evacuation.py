"""피난안내도: 벽에 붙이는 컬러 안내판. 현재 위치, 피난 경로, 소화기·비상구. A3 가로"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cadkit import Drawing

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'out')
d = Drawing(OUT / 'evacuation', date='2026-12-24', plot='color')
s = d.sheet('피난안내도', '5층 피난안내도', block='poster', subtitle='한빛빌딩   |   Evacuation Plan 5F',
            extra={'화재 신고': '119', '건물 방재실': '내선 0119 (예시)', '집결지': '건물 앞 광장', '작성일': '2026-12-24'})
v = s.view()

v.box(0, 0, 30000, 15000, t=300, kind='rc')
v.wall((0, 6000), (30000, 6000), t=150)
v.wall((0, 8400), (30000, 8400), t=150)
for x in (6000, 12000, 18000, 24000):
    v.wall((x, 0), (x, 6000), t=120)
for x in (4500, 12000, 19000, 25500):
    v.wall((x, 8400), (x, 15000), t=120)
rooms = [('501호', 3000, 3000), ('502호', 9000, 3000), ('503호', 15000, 3000), ('504호', 21000, 3000), ('505호', 27000, 3000), ('회의실', 8000, 12000), ('엘리베이터 홀', 15500, 12000), ('화장실', 22000, 12000)]
for x in (3000, 9000, 15000, 21000, 27000):
    v.door(x, 6000, 1000, open='S', hinge='W')
for x in (8000, 22000):
    v.door(x, 8400, 1000, open='N', hinge='W')
v.door(15500, 8400, 3000, kind='pass')
v.door(2250, 8400, 1100, open='N', hinge='W')
v.door(27750, 8400, 1100, open='N', hinge='E')
for n, x, y in rooms:
    v.tint(v.room(n, x, y, show_area=False, h=3.6, at=(x, 2600 if y < 5000 else 11400)), '#f1f3f5')
v.tint(v.room('복도', 15000, 7200, show_area=False, h=3, at=(11900, 6750)), '#e3f3ea')
for x, _ in ((2250, 'N'), (27750, 'N')):
    r = v.room('피난계단 ' + ('A' if x < 9000 else 'B'), x, 11000, show_area=False, h=3.2, at=(x, 14200))
    v.tint(r, '#bfe5cf')
    v.stair(x, 13380, w=2400, n=11, tread=280, to='S', up=False)
for x in (14300, 16700):
    v.put('elevator', x, 14950, w=1700, d=1500)

# 피난 경로: 각 실 → 복도 → 가까운 계단
v.route((14800, 7200), (2250, 7200), (2250, 9400))
v.route((16000, 7200), (27750, 7200), (27750, 9400))
for x in (3000, 9000, 15000, 21000, 27000):
    v.route((x, 4300), (x, 6500), step=9)

v.put('stairs_exit', 3700, 9200, size=1.2)
v.put('stairs_exit', 26300, 9200, size=1.2)
for x in (6100, 11000, 19200, 24100):
    v.put('extinguisher', x, 7950, size=1.2)
v.put('hydrant', 13200, 9000, size=1.2)
v.put('call_point', 17800, 9000, size=1.2)
v.put('descender', 600, 500, size=1.2)
v.put('descender', 29400, 500, size=1.2)
v.put('aed', 12700, 11500, size=1.2)
v.put('here', 15400, 7200, size=1.25)
v.text(15400, 9100, '현재 위치', 4.5, bold=True, color='#d22626')
v.text(15500, 12650, '화재 시 승강기 사용 금지', 2.8, bold=True, color='#d22626')
s.legend(title='', columns=4)
d.save()
