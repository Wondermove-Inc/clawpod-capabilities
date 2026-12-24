"""분전반 단선결선도와 부하표: 전류, 상별 부하, 차단기와 전선 허용전류, 전압강하를 계산해 표로 만든다. A3 가로"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cadkit import Drawing
from electric import ampacity, load_table

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'out')
d = Drawing(OUT / 'single_line', project='한빛소프트웨어 본사 전기공사', company='대성전기(주)', client='한빛소프트웨어(주)', author='오민석', designer='오민석', date='2026-12-24')

# at = 차단기 정격전류(A), sq = 전선 굵기, m = 편도 길이
light = dict(breaker='ELB 2P 30AF/20AT', at=20, sq=2.5, cable='HFIX 2.5sq')
plug = dict(breaker='ELB 2P 30AF/20AT', at=20, sq=4, cable='HFIX 4sq')
three = dict(breaker='MCCB 4P 50AF/30AT', at=30, sq=6, cable='F-CV 4C×6sq', phase='RST')
loads = [dict(no=1, load='전등 1', phase='R', kw=1.8, m=25, **light), dict(no=2, load='전등 2', phase='S', kw=1.6, m=32, **light),
         dict(no=3, load='전열 업무공간', phase='T', kw=3.0, m=28, **plug), dict(no=4, load='전열 회의실', phase='R', kw=2.4, m=18, **plug), dict(no=5, load='전열 탕비실', phase='S', kw=3.3, m=22, **plug),
         dict(no=6, load='서버실 UPS', kw=8.1, pf=.9, m=20, **three), dict(no=7, load='냉난방기 1', kw=9.4, pf=.85, m=30, **three), dict(no=8, load='냉난방기 2', kw=9.4, pf=.85, m=36, **three),
         dict(no=9, load='환기팬', kw=1.9, pf=.85, m=15, breaker='MCCB 3P 30AF/20AT', at=20, sq=2.5, cable='F-CV 4C×2.5sq', then=['sld_mc', 'sld_thr'], end='sld_motor'),
         dict(no=10, load='예비', breaker='MCCB 4P 50AF/30AT')]
t = load_table(loads)
demand = .8                                                              # 수용률: 가정값, 설계자 확정
amp = t['amp'] * demand                                                   # 부하가 가장 큰 상의 전류

s = d.sheet('E-301', '분전반 LP-3 단선결선도')
v = s.view('LP-3 단선결선도', scale='NTS')
v.panel_diagram(t['feeders'], main='MCCB 4P 100AF/100AT', source='지하 1층 배전반 LV-1에서  F-CV 4C×35sq + E 16sq', name='LP-3 (3층 EPS)')

s.table(t['rows'] + [['', '합계', '', f"{t['kw']:.1f}", f"{t['kw'] / t['kva']:.2f}", f"{t['amp']:.1f}", '', '', '', '']], t['header'], '부하표', total=True)
s.table([[f'{p}상', f'{kva:.1f}'] for p, kva in t['phase'].items()] + [['설비용량', f"{t['kva']:.1f}"], [f'수용률 {demand:.0%}', f"{t['kva'] * demand:.1f}"], ['설계전류', f'{amp:.1f} A'], ['간선 허용', f'{ampacity(35):.0f} A']], ['구분', 'kVA'], '상별 부하')
s.legend()
s.notes(['단상 220 V, 3상 380 V. 부하와 역률은 계획값이다.', '허용전류는 동 도체 90℃, 전선관(B2), 30℃, 1회로 기준의 참고값이다(HFIX도 다심 케이블 표로 낮춰 적용). 여러 회로를 묶으면 줄어든다.', f'수용률 {demand:.0%}는 가정값이다. 합계 전류는 부하가 가장 큰 상의 값이고, kVA는 벡터 합이다.', '차단기 정격, 전선 굵기, 차단용량, 보호 협조는 전기 설계 책임자가 확정한다.'])
d.save()
