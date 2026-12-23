"""계장 배관도(P&ID): 원수 저장 → 펌프 2대 → 여과 → 가압 공급. 기기표, 배관표. A3 가로"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cadkit import Drawing

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'out')
d = Drawing(OUT / 'pid', project='세진식품 용수 처리 설비', company='동우플랜트', client='세진식품(주)', author='문태식', designer='백승아', date='2026-12-24')
s = d.sheet('P-101', '용수 처리 계장 배관도 (P&ID)')
v = s.view('용수 처리 P&ID', scale='NTS')

# 원수조
v.put('tank_open', 45, 70, w=42, d=40, level=.72)
v.text(45, 66, 'T-101\n원수조', 2.8, bold=True)
v.pipe((0, 105), (36, 105), (36, 86), items=[(10, 'valve_gate', 'HV-101'), (24, 'valve_solenoid', None)], label=None, legend='주 배관')
v.text(-1, 105, '시수\n인입\n50A', 2.2, 'MR')
v.tapping(66, 80, (80, 92), 'LIC', 101, panel=True)
v.text(27, 109, 'SV-101', 2, 'ML')
v.wire((80, 96.2), (80, 116), (24, 116), (24, 110), layer='signal', legend='신호선')

# 펌프 2대 병렬 (1대 예비)
v.pipe((66, 58), (84, 58), (84, 40), (107, 40), items=[(8, 'valve_gate', 'HV-102'), (44, 'strainer', 'ST-101')], layer='pipe', arrow=False)
v.pipe((84, 40), (84, 10), (107, 10), items=[(44, 'strainer', 'ST-102')], arrow=False)
for y, t in ((40, 'P-101A'), (10, 'P-101B')):
    v.put('pump', 112, y)
    v.text(112, y - 10, t, 2.6, bold=True)
    v.pipe((118.5, y + 3.4), (150, y + 3.4), items=[(8, 'valve_check', None), (24, 'valve_gate', None)], arrow=False)
    v.put('gauge', 134, y + 3.4)
v.text(126.5, 46, 'CV-101', 2, 'BC')
v.text(142.5, 46, 'HV-103', 2, 'BC')
v.text(126.5, 16, 'CV-102', 2, 'BC')
v.text(142.5, 16, 'HV-104', 2, 'BC')
v.pipe((150, 13.4), (150, 70), (171, 70))
v.text(149, 29, '65A-STS-W-102', 2, 'BC', rot=90)
v.tapping(150, 58, (138, 66), 'PT', 101)
v.wire((133.8, 66), (112, 66), (112, 45), layer='signal')
v.wire((112, 66), (100, 66), (100, 25), (112, 25), (112, 15), layer='signal')

# 여과기, 활성탄
for x, t, n in ((180, 'F-101', '모래 여과기'), (222, 'F-102', '활성탄 여과기')):
    v.put('filter', x, 62, w=18, d=30)
    v.text(x, 40, f'{t}\n{n}', 2.5, bold=True)
v.pipe((189, 54), (200, 54), (200, 70), (213, 70), items=[(33.5, 'valve_butterfly', 'BV-101')])
v.tapping(200, 62, (192, 88), 'PI', 102)
v.pipe((231, 54), (243, 54), (243, 70), (256, 70), label=None)

# 처리수조와 공급
v.put('tank', 272, 66, w=32, d=44)
v.text(272, 66, 'T-102\n처리수조\n10 m³', 2.8, bold=True)
v.tapping(288, 80, (300, 92), 'LT', 103)
v.pipe((272, 40.2), (272, 24), (300, 24), items=[(32, 'valve_gate', 'HV-105')], label=None)
v.text(302, 24, '공급 펌프로', 2.4, 'ML', bold=True)
v.pipe((288, 50), (300, 50), (300, 40), layer='pipe2', legend='배수·보조 배관')
v.put('drain', 300, 39)
v.tapping(243, 60, (232, 84), 'FIT', 104)

s.table([['T-101', '원수조', 'PE, 8 m³', 1], ['P-101A/B', '이송 펌프', '10 m³/h × 25 m, 1.5 kW', 2], ['F-101', '모래 여과기', 'Ø800, STS304', 1], ['F-102', '활성탄 여과기', 'Ø800, STS304', 1], ['T-102', '처리수조', 'STS304, 10 m³', 1]],
        ['기호', '기기명', '사양', '수량'], '기기표')
s.table([['HV-101', '게이트 밸브', '50A'], ['HV-102~105', '게이트 밸브', '65A'], ['CV-101/102', '체크 밸브', '65A'], ['BV-101', '버터플라이 밸브', '65A'], ['SV-101', '솔레노이드 밸브', '50A, 상시 닫힘'], ['ST-101/102', 'Y형 스트레이너', '65A, 40 mesh']],
        ['기호', '품명', '규격'], '밸브·부속')
s.table([['LIC-101', '수위 지시·조절', '원수조, 제어반'], ['PT-101', '압력 전송', '펌프 토출'], ['PI-102', '압력 지시', '모래 여과기 출구'], ['LT-103', '수위 전송', '처리수조'], ['FIT-104', '유량 지시·전송', '활성탄 여과기 출구']], ['기호', '기능', '위치'], '계기 목록')
s.legend(columns=2)
s.notes(['P-101A/B는 1대 운전, 1대 예비이며 매주 교대 운전한다.', 'LIC-101: 원수조 수위로 SV-101을 여닫는다.', 'PT-101: 토출 압력으로 펌프를 기동·정지한다.', '유량·양정·용량은 계획값이며 수리 계산 후 확정한다.', '인입은 50A, 표기 없는 배관은 STS304 65A이다.'])
d.save()
