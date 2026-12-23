"""사무실 평면도: 가구 배치, 실별 면적표, 창호표. A3 가로 1/100"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cadkit import Drawing

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'out')
d = Drawing(OUT / 'office_plan', project='한빛소프트웨어 본사 이전 공사', company='가온공간디자인', contact='서울시 성동구 (예시)', client='한빛소프트웨어(주)',
            author='박서연', designer='이도현', date='2026-12-24')
s = d.sheet('A-101', '3층 평면도')
v = s.view('3층 평면도', north=0, scalebar=True)

# 외벽(콘크리트 200)과 기둥, 안쪽 치수 21,600 × 12,400
v.box(0, 0, 21600, 12400, t=200, kind='rc')
for x in (0, 7200, 14400, 21600):
    for y in (0, 12400):
        v.column(x, y, 600)
v.dims('N', [0, 4200, 8400, 12600, 17400, 21600])
v.dims('W', [0, 8000, 12400])
v.dims('E', [0, 4000, 8600, 12400])
v.dims('S', [0, 1200, 6000, 8400, 13200, 21600])
v.grid({'X1': 0, 'X2': 7200, 'X3': 14400, 'X4': 21600}, {'Y1': 0, 'Y2': 12400})

# 경량 칸막이 100
v.wall((0, 8000), (12600, 8000))
v.wall((4200, 8000), (4200, 12400))
v.wall((8400, 8000), (8400, 12400))
v.wall((12600, 8000), (12600, 12400), kind='glass', t=60)
v.wall((17400, 12400), (17400, 8600), (21600, 8600))
v.wall((17400, 0), (17400, 4000), (21600, 4000))

# 문과 창
v.door(20000, 8600, 900, open='N', hinge='E', tag='D1')
v.door(3300, 8000, 900, open='N', hinge='E', tag='D1')
v.door(7500, 8000, 900, open='N', hinge='E', tag='D1')
v.door(11700, 8000, 900, open='N', hinge='E', tag='D1')
v.door(18300, 4000, 900, open='S', hinge='W', tag='D1')
v.door(21700, 6300, 1800, kind='double', open='W', tag='D2')
for x in (3600, 10800):
    v.window(x, -100, 4800, tag='W1')
for x in (2100, 5600, 10700):
    v.window(x, 12500, 2400, tag='W2')
v.window(-100, 4000, 3000, tag='W3')

# 업무공간: 마주 보는 책상 3열
for i in range(3):
    x = 2900 + i * 3900
    for y in (1500, 3100, 4700):
        v.put('desk', x - 5, y, face='W', w=1500)
        v.put('desk', x + 5, y, face='E', w=1500)

# 대표실, 회의실
v.put('desk', 2000, 10500, face='N', w=1800, d=800)
v.put('bookshelf', 4150, 9900, face='W', w=1600)
v.put('meeting_table', 6400, 10700, w=2400, d=1100, n=8)
v.put('meeting_table', 10600, 10700, w=2400, d=1100, n=8)
v.put('screen', 4250, 10700, face='E', w=1500)
v.put('screen', 8450, 10700, face='E', w=1500)
# 라운지
v.put('sofa', 16000, 12400, w=2200)
v.put('table', 16000, 11000, w=1100, d=500)
v.put('cafe_table', 13700, 9100)
v.put('cafe_table', 15900, 9100)
v.put('plant', 13100, 11900, d=600)
# 탕비실·서버실
v.put('sink', 18400, 12400, w=1500)
v.put('fridge', 20100, 12400, w=900, d=750)
v.put('rack_plan', 19000, 0, face='N')
v.put('rack_plan', 19700, 0, face='N')
v.put('cabinet', 21600, 1500, face='W', w=1800)
v.put('printer', 17000, 1500, face='W')

v.room('업무공간', 8000, 6500, no='301')
v.room('대표실', 1000, 9000, no='302')
v.room('회의실 1', 5000, 9000, no='303')
v.room('회의실 2', 9000, 9000, no='304')
v.room('탕비실', 19000, 10000, no='305')
v.room('서버실', 19500, 3000, no='306')

s.table(**v.rooms_table())
s.table(v.openings_table(), ['번호', '종류', '폭(mm)', '수량'], '창호표')
s.legend()
s.notes(['치수는 mm이며 칸막이는 벽 중심, 외벽은 안쪽 면 기준이다. 시공 전 현장을 실측한다.', '면적은 벽 안쪽 기준이며 건축물대장의 바닥면적(벽 중심 기준)과 다르다.', '가구는 배치 검토용이고 품번은 별도 협의한다.'])
d.save()
