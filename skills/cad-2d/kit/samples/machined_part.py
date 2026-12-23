"""기계 부품도: 베어링 하우징. 정면도와 단면도, 끼워맞춤·기하공차·표면거칠기. A3 척도 1:1"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cadkit import Drawing

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'out')
d = Drawing(OUT / 'machined_part', project='컨베이어 구동부', company='한결정밀', author='배수민', designer='강도윤', field='mech', date='2026-12-24',
            general=['치수 단위: mm', '지시 없는 치수 허용차: ±0.1', '지시 없는 모서리: C0.5', '날카로운 모서리를 없앨 것', '도면에서 치수를 재지 말 것'])
s = d.sheet('HG-2612-01', '베어링 하우징', extra={'재질': 'AL6061-T6', '수량': '4 EA', '표면처리': '백색 아노다이징', '대상 베어링': '6206 (Ø62×16)'})
v = s.view('', scale=1)

# 정면도(베어링이 들어가는 쪽), 중심 0,0
R, BOSS, BORE, SHAFT, SPIGOT = 65, 45, 31, 22, 40
for r in (R, BOSS, BORE, SHAFT):
    v.circle(0, 0, r, layer='part')
v.circle(0, 0, BORE + 1, layer='part', lw=.25)                            # 입구 모따기
v.circle(0, 0, BOSS - 1, layer='part', lw=.25)
v.axis((-R, 0), (R, 0))
v.bolt_circle(0, 0, 110, 6, 9)
v.bolt_circle(0, 0, 76, 4, 5, start=45, thread=6)
v.section_mark((0, 78), (0, -78), 'A', look='W')
v.leader(55 * .866 + 4.5 * .6, 27.5 + 4.5 * .8, '6×Ø9 관통, PCD 110 등분', (16, 34))
v.leader(26.87 + 2.4, -26.87 - 1.6, '4×M6 깊이 12, PCD 76 등분', (30, -34))
v.gdt(55 * .866 + 4.4, -27.5 - 1, '위치도', .1, 'AB', to=(18, -8), dia=True)

# 단면 A-A: 왼쪽이 정면(보스 끝), 오른쪽이 플랜지 뒷면
with v.shift(165, 0):
    for sg in (1, -1):
        q = lambda *p, sg=sg: [(x, y * sg, *(b * sg for b in rest)) for x, y, *rest in p]
        body = q((0, BORE + 1), (0, BOSS - 1), (1, BOSS), (23, BOSS, .4142), (26, BOSS + 3), (26, 50.5), (38, 50.5), (38, SPIGOT), (42, SPIGOT), (42, SHAFT), (16, SHAFT), (16, BORE), (1, BORE))
        rim = q((26, 59.5), (26, R), (38, R), (38, 59.5))
        v.section(body)
        v.section(rim)
        v.poly(body, layer='part')
        v.poly(rim, layer='part')
        for x in (26, 38):                                                # 단면 뒤로 보이는 구멍 가장자리
            v.line((x, 50.5 * sg), (x, 59.5 * sg), layer='part')
        v.axis((26, 55 * sg), (38, 55 * sg))
    for x, r in ((0, BORE + 1), (1, BORE), (16, BORE), (42, SHAFT)):
        v.line((x, -r), (x, r), layer='part')
    v.axis((0, 0), (42, 0), over=6)
    v.text(21, 84, '단면 A-A', 3.5, bold=True)
    # 지름은 왼쪽(베어링 쪽)과 오른쪽(축·끼움 쪽)에 나누어 적는다
    v.dim((1, -BORE), (1, BORE), 10, text='%%c<> H7')
    v.dim((42, -SHAFT), (42, SHAFT), -10, text='%%c<>')
    v.dim((42, -SPIGOT), (42, SPIGOT), -20, text='%%c<> h7')
    v.dim((38, -R), (38, R), -34, text='%%c<>')
    v.dim((1, -BOSS), (1, BOSS), 21, text='%%c<>')
    v.dim((0, -R), (16, -R), -11)
    v.dim((26, -R), (38, -R), -11)
    v.dim((38, -R), (42, -R), -11)
    v.datum(38, 62, 'A', to='E', off=5)
    v.datum(53, SPIGOT, 'B', to='N', off=5)
    v.dim((0, -R), (42, -R), -19, rot=0)
    v.finish(2.4, -BORE, 'Ra 1.6')
    v.finish(33, R, 'Ra 3.2')
    v.leader(24.2, BOSS + .9, 'R3', (-10, 12))
s.notes(['베어링 자리 Ø62 H7과 끼움부 Ø80 h7의 동심도 0.03 이내.', '끼움 공차와 기하공차는 6206 베어링 외륜 고정 조건을 가정한 값이므로 조립 조건에 맞춰 확인한다.', '아노다이징 후 Ø62 H7, Ø80 h7 치수를 만족할 것.', '탭 구멍은 버를 없애고 M6 게이지로 검사한다.'], width=62)
s.table([['Ø62 H7', '+0.030 / 0'], ['Ø80 h7', '0 / -0.030']], ['끼워맞춤', '허용차(mm)'], '치수 허용차')
d.save()
