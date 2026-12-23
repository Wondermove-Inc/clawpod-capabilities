"""사무실 전기 평면도 2장: 전등·스위치, 콘센트. 회로 번호, 분전반으로 가는 화살표, 수량 범례, 회로표. 컬러 A3"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cadkit import Drawing
from electric import load_table

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'out')
d = Drawing(OUT / 'electrical_plan', project='다온회계법인 사무실 전기공사', company='한결전기(주)', client='다온회계법인', author='유지호', designer='유지호', date='2026-12-24', plot='color')


def base(v):
    """바탕: 건축 평면을 흐리게, 분전반은 두 장에 같은 자리"""
    with v.ghost():
        v.box(0, 0, 12600, 7800, t=200, kind='rc')
        v.wall((4200, 7800), (4200, 4600), (0, 4600))
        v.wall((0, 2400), (3000, 2400), (3000, 0))
        v.door(4200, 5200, 900, open='W', hinge='S')
        v.door(3000, 1800, 800, open='W', hinge='N')
        v.door(-100, 3500, 1000, open='E', hinge='S')
        for x in (2100, 6600, 10600):
            v.window(x, 7900, 2400)
        v.put('meeting_table', 2100, 6250, w=2400, d=1100, n=8)
        v.put('kitchen_unit', 1400, 0, face='N', w=2400)
        for x in (6700, 10300):
            for y in (1500, 2900, 4300, 5700):
                v.put('desk', x - 5, y, face='W', w=1400, d=700)
                v.put('desk', x + 5, y, face='E', w=1400, d=700)
    v.dims('N', [0, 4200, 12600], overall=True)
    v.dims('W', [0, 2400, 4600, 7800], overall=True)
    return v.put('board', 1500, 4600 - 50, face='S', tag='LP-1', tag_at='E')


# ------------------------------------------------------------------ 전등
s = d.sheet('E-101', '전등·스위치 평면도')
v = s.view('전등·스위치 평면도', north=0, scalebar=True)
panel = base(v)
CABLE = '전등 배선 HFIX 2.5sq'
SWITCH = '스위치 배선 HFIX 2.5sq'


def row(lamps, legend=CABLE):
    for a, b in zip(lamps, lamps[1:]):
        v.wire(a, b, curve=True, legend=legend)


office = [[v.put('light_panel', x, y, w=1200, d=300) for x in (5300, 7800, 9200, 11700)] for y in (1300, 3500, 5700)]
for lamps in office:
    row(lamps)
row([office[0][0], office[1][0], office[2][0]])
meet = [v.put('light_panel', x, y) for x, y in ((1100, 7000), (3100, 7000), (3100, 5500), (1100, 5500))]
row(meet)
spots = [v.put('light', x, 1300) for x in (900, 2100)]
hall = [v.put('light', x, 3500) for x in (1300, 2900)]
row(spots)
row(hall)
row([hall[1], spots[1]])
exits = [v.put('light_emergency', 900, 2900), v.put('light_emergency', 11700, 4600)]

for lamp, x, y, face, letters in ((office[1][0], 4250, 6000, 'E', 'a'), (meet[2], 4150, 6050, 'W', 'b'), (spots[1], 2950, 1000, 'W', 'c'), (hall[0], 0, 2750, 'E', 'd')):
    sw = v.put('switch', x, y, face=face, n=len(letters), mark=letters)
    v.wire(sw, lamp if letters != 'a' else office[2][0], curve=True, ltype='DASHED', legend=SWITCH)
v.home_run(office[1][0], to='W', name='L-1', ticks=3)
v.home_run(meet[3], to='W', name='L-2', ticks=3)
v.home_run(hall[1], to='N', name='L-2', ticks=3)
for n, x, y in (('업무공간', 8500, 2400), ('회의실', 2100, 7500), ('탕비실', 1500, 2100)):
    v.room(n, x, y, show_area=False, at=(x, y), h=2.8)
n1, n2 = sum(map(len, office)), len(meet + spots + hall)
s.legend(count=True, title='범례 및 수량')
s.table([['L-1', '업무공간', 'a', n1], ['L-2', '회의실·탕비실·현관', 'b, c, d', n2]], ['회로', '구역', '스위치', '등수'], '전등 회로')
s.notes(['스위치 높이는 바닥에서 1,200 mm로 가정했다.', '화살표는 분전반 LP-1로 가는 배선, 빗금 수는 전선 가닥 수이다.', '비상조명등과 유도등의 위치·회로는 소방 설계에서 확정한다.'])

# ------------------------------------------------------------------ 콘센트
q = d.sheet('E-102', '콘센트 평면도')
v = q.view('콘센트 평면도', north=0, scalebar=True)
panel = base(v)
CABLE = '콘센트 배선 HFIX 4sq (바닥·벽 매입)'
floor = {x: [v.put('outlet_floor', x, y, tag=c) for y in (1500, 2900, 4300, 5700)] for x, c in ((6700, 'R-1'), (10300, 'R-2'))}
for x, c in ((6700, 'R-1'), (10300, 'R-2')):
    for a, b in zip(floor[x], floor[x][1:]):
        v.wire(a, b, legend=CABLE)
    v.home_run(floor[x][0], to='S', name=c, ticks=3)
wall = [v.put('outlet', x, y, face=f, tag='R-3', tag_at={'W': 'W', 'S': 'S'}[f]) for x, y, f in ((12600, 1500, 'W'), (12600, 4300, 'W'), (12600, 6900, 'W'), (8600, 7800, 'S'), (4900, 7800, 'S'))]
v.wire(wall[0], (12100, 1500), (12100, 4300), wall[1], legend=CABLE)
v.wire(wall[1], (12100, 4300), (12100, 6900), wall[2], legend=CABLE)
v.wire(wall[2], (12100, 6900), (12100, 7200), (8600, 7200), wall[3], legend=CABLE)
v.wire(wall[3], (8600, 7200), (4900, 7200), wall[4], legend=CABLE)
v.home_run(4900, 7200, 'S', 'R-3', ticks=3)
room = [v.put('outlet', 0, 6250, face='E', tag='R-4', tag_at='E'), v.put('outlet', 0, 5000, face='E', tag='R-4', tag_at='E')]
v.wire(room[0], (500, 6250), (500, 5000), room[1], legend=CABLE)
v.home_run(500, 5000, 'E', 'R-4', ticks=3)
kitchen = [v.put('outlet_wp', 600, 0, face='N', tag='R-5', tag_at='N'), v.put('outlet_gnd', 2700, 0, face='N', tag='R-6', tag_at='N')]
v.home_run(kitchen[0], to='E', name='R-5', ticks=3)
v.home_run(kitchen[1], to='N', name='R-6', ticks=3)
copier = v.put('outlet_gnd', 3050, 700, face='E', tag='R-7')
v.home_run(copier, to='E', name='R-7', ticks=3)
for n, x, y in (('업무공간', 8500, 3600), ('회의실', 2100, 7500), ('탕비실', 1500, 2000)):
    v.room(n, x, y, show_area=False, at=(x, y), h=2.8)

plug = dict(breaker='ELB 2P 30AF/20AT', at=20, sq=4, cable='HFIX 4sq')
t = load_table([dict(no='L-1', load='업무공간 전등', phase='R', kw=round(n1 * .04, 2), m=18, breaker='ELB 2P 30AF/20AT', at=20, sq=2.5, cable='HFIX 2.5sq'),
                dict(no='L-2', load='그 밖의 전등', phase='S', kw=round(n2 * .03, 2), m=14, breaker='ELB 2P 30AF/20AT', at=20, sq=2.5, cable='HFIX 2.5sq'),
                *[dict(no=n, load=u, phase=p, kw=kw, m=m, **plug) for n, u, p, kw, m in (('R-1', '책상 8석', 'T', 2.4, 16), ('R-2', '책상 8석', 'R', 2.4, 20), ('R-3', '업무공간 벽', 'S', 1.5, 28), ('R-4', '회의실', 'T', 1.0, 10),
                                                                                         ('R-5', '탕비실 싱크', 'R', 1.5, 9), ('R-6', '냉장고', 'S', .5, 8), ('R-7', '복합기', 'T', 1.5, 9))]])
q.legend(count=True, title='범례 및 수량')
q.table(t['rows'] + [['', '합계', '', f"{t['kw']:.2f}", '', f"{t['amp']:.1f}", '', '', '', '']], t['header'], 'LP-1 회로표', total=True)
q.notes(['벽 콘센트는 바닥에서 300 mm, 탕비실은 1,100 mm로 가정했다.', '부하는 계획값이고 합계 전류는 부하가 가장 큰 상의 값이다.', '전선 굵기, 차단기, 접지는 전기 설계 책임자가 확정한다.'])
d.save()
