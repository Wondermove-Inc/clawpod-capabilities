"""카페 인테리어: 평면도 1/50, 카운터 입면도, 장비표."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cadkit import Drawing

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'out')
d = Drawing(OUT / 'cafe', project='온도커피 연남점 인테리어 공사', company='무이디자인', contact='02-000-0000', client='온도커피', author='김하늘', designer='정우진', date='2026-12-24')
s = d.sheet('I-101', '평면도 및 카운터 입면도')

p = s.view('평면도', north=180, scalebar=True)
p.wall((0, 0), (9600, 0), (9600, 6300), (0, 6300), t=200, kind='block', closed=True, just='out')
p.wall((6900, 0), (6900, 2300), (9600, 2300), t=100)                      # 창고·화장실
p.wall((8200, 0), (8200, 2300), t=100)
p.door(2300, -100, 1800, kind='auto', open='S')
p.window(5000, -100, 2400, kind='fix')
p.window(-100, 3000, 3600, kind='fix')
p.door(7600, 2300, 700, open='S', hinge='W')
p.door(8900, 2300, 800, open='S', hinge='E')

back = [('sink', 5550, dict(w=1100)), ('dishwasher', 4680, {}), ('ice_maker', 4050, {}), ('fridge', 3050, dict(w=1200, d=700))]
for name, y, k in back:
    p.put(name, 9600, y, face='W', **k)
p.rect(7050, 2900, 700, 2900, layer='equip', fill='238,238,238')          # 주문 카운터
p.put('espresso', 7750, 4500, face='W', w=900, d=600)
p.put('grinder', 7750, 5250, face='W')
p.put('grinder', 7750, 5550, face='W')
p.put('checkout', 7750, 3500, face='W', w=700, d=600)

p.put('bench_seat', 3400, 6300, w=6000, d=550)
for x in (1200, 2700, 4200, 5700):
    p.put('table', x, 5350, w=650, d=650)
    p.put('chair', x, 4820, face='N')
for y in (1250, 2450, 3650):
    p.put('cafe_table', 1050, y, face='E')
p.put('cafe_table', 3700, 2700, w=1800, d=800, n=6)
p.put('plant', 350, 350, d=500)
p.put('kiosk', 6840, 1500, face='W')
p.put('plant', 6350, 300, d=450)

p.divide((6900, 2300), (6900, 6300))                                     # 카운터 앞에서 홀과 조리 공간을 나눔
p.room('홀', 3000, 1500, h=3.5)
p.room('조리 공간', 8400, 4000, at=(8380, 2700), h=2.8)
p.room('창고', 7400, 1200)
p.room('화장실', 8600, 1200)
p.put('toilet', 9150, 50, face='N')
p.put('basin', 8300, 900, face='E', w=450, d=380)
p.put('wall_shelf', 7550, 0, face='N', w=1200, d=350)
p.dims('N', [0, 6900, 9600], overall=True)
p.dims('W', [0, 2300, 6300], overall=True)
p.dims('S', [0, 1400, 3200, 3800, 6200, 6900, 8200, 9600])
p.elev_mark(6200, 3900, face='E', name='A')

# 카운터 입면도 (홀에서 본 모습)
e = s.view('카운터 입면도 A', below=True)
e.line((-300, 0), (4000, 0), layer='thick')
e.line((-300, 2700), (4000, 2700), layer='mid')
e.rect(0, 0, 2900, 1050, layer='mid')
e.rect(-30, 1050, 2960, 40, layer='mid', fill='90,90,90')                 # 상판
e.rect(0, 0, 2900, 100, layer='thin')
for i in range(1, 20):
    e.line((i * 145, 100), (i * 145, 1050), layer='thin')
for x in (135, 435):
    e.rect(x, 1090, 230, 560, 30, layer='equip')                          # 그라인더
e.rect(850, 1090, 900, 480, 40, layer='equip')                            # 에스프레소 머신
e.rect(2000, 1090, 600, 90, layer='equip')                                # 계산대
e.rect(2120, 1180, 360, 280, 20, layer='equip')
for x in (700, 1450, 2200):                                               # 펜던트
    e.line((x, 2700), (x, 2250), layer='thin')
    e.poly([(x - 60, 2250), (x + 60, 2250), (x + 150, 2080), (x - 150, 2080)], layer='mid')
e.dims('W', [0, 1090, 2700], overall=True)
e.dims('S', [0, 2900])
e.leader(2850, 1070, '인조대리석 상판 T40', (14, 6))
e.leader(2650, 500, '템바보드 위 우레탄 도장', (13, -3), dot=True)
e.leader(2350, 2100, '펜던트 조명 3개', (24, 5))

s.table([['에스프레소 머신', '2그룹', 1], ['그라인더', '', 2], ['냉장고', '1200×700', 1], ['제빙기', '600×650', 1], ['식기세척기', '600×650', 1], ['싱크대', '1100×600', 1], ['키오스크', '', 1]],
        ['품명', '규격(mm)', '수량'], '장비표')
n = 8 + 6 + 6
s.table(**p.rooms_table())
s.table([['벤치석', 8], ['2인 테이블', 6], ['공용 테이블', 6], ['합계', n]], ['구분', '좌석'], '좌석수', total=True)
s.notes(['면적은 벽 안쪽 기준이며, 홀과 조리 공간은 카운터 앞선에서 나누었다.', '장비 치수는 일반 제품 기준이며 발주 전 확정한다.', '급배수·전기 위치는 장비 확정 후 현장에서 조정한다.', '마감재 색상은 견본 확인 후 정한다.'])
d.save()
