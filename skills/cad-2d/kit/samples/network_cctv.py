"""통신·CCTV: 흐린 바탕 평면 위의 배선도, 다음 장에 계통도와 랙 실장도. 컬러, 2장을 PDF 하나로"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cadkit import Drawing

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'out')
d = Drawing(OUT / 'network_cctv', project='늘봄물류 김포센터 통신·CCTV 공사', company='이음네트웍스', client='늘봄물류(주)', author='한지민', designer='서준호', date='2026-12-24', plot='color')
s = d.sheet('T-101', '1층 통신·CCTV 배선도')
v = s.view('1층 통신·CCTV 배선도', scalebar=True, north=0)

with v.ghost():                                                           # 바탕: 건축 평면
    v.box(0, 0, 36000, 21000, t=200, kind='rc')
    v.wall((26000, 0), (26000, 21000), t=150)
    v.wall((26000, 7000), (36000, 7000), t=100)
    v.wall((26000, 14000), (36000, 14000), t=100)
    v.wall((31500, 14000), (31500, 21000), t=100)
    for x in (4000, 12000, 20000):
        v.door(x, -100, 4000, kind='shutter', open='N')
    v.door(26000, 10500, 1800, kind='double', open='E')
    v.door(27200, 14000, 900, open='N', hinge='W')
    v.door(32700, 14000, 900, open='N', hinge='W')
    v.door(27200, 7000, 900, open='S', hinge='W')
    v.door(36100, 10500, 1800, kind='double', open='E')
    for y in (8000, 11500, 15000):
        v.put('gondola', 11500, y, w=16000, d=1200, unit=2000)
    for x in (28500, 31500, 34000):
        for y in (2700, 5200):
            v.put('desk', x, y, face='S', w=1500)
    v.put('meeting_table', 28300, 17000, face='E', w=2800, d=1100, n=8)

# 카메라: 벽에 막히는 범위까지 실제 감시 영역을 계산한다
cams = [(400, 20600, -45, 'C1'), (25500, 400, 135, 'C2'), (400, 400, 45, 'C3'), (25500, 20600, 225, 'C4'), (35600, 7450, 135, 'C5')]
seen = [v.camera(x, y, a, 90, 15000, tag=t, tag_at='W' if t == 'C4' else None) for x, y, a, t in cams]
v.put('cam_dome', 32900, 6300, tag='C6', tag_at='E')
v.put('rack_plan', 34500, 21000, face='S')                              # 통신실 랙
aps = [(6500, 13300, 'AP1'), (17500, 13300, 'AP2'), (6500, 5200, 'AP3'), (17500, 5200, 'AP4'), (31500, 3900, 'AP5'), (28300, 19900, 'AP6')]
for x, y, t in aps:
    v.put('ap', x, y, tag=t, tag_at='E')
lans = [v.put('lan', x, 0, face='N') for x in (28500, 31500, 34200)] + [v.put('lan', 26075, 17700, face='E')]

# 배선: 천장 트레이를 따라 모아서 통신실로
v.line((2000, 18500), (33800, 18500), (33800, 20000), layer='cable', lw=.7, legend='케이블 트레이 W200')
v.line((29900, 18500), (29900, 1700), layer='cable', lw=.7)
U = dict(layer='cable', legend='UTP Cat.6')
C = dict(layer='cctv', legend='CCTV용 UTP Cat.6 (PoE)', ltype='DASHED')
for x, y, _ in aps[:4]:
    v.wire((x, y + 500), (x, 18500), **U)
v.wire((31000, 3900), (29900, 3900), **U)
v.wire((28300, 19400), (28300, 18500), **U)
v.wire(lans[0], (28500, 1700), (34200, 1700), lans[2], **U)
v.wire(lans[1], (31500, 1700), **U)
v.wire(lans[3], (27400, 17700), (27400, 18500), **U)
v.wire((600, 20400), (2000, 18500), **C)
v.wire((600, 700), (2000, 2100), (2000, 18500), **C)
v.wire((25500, 700), (24500, 1700), (24500, 18500), **C)
v.wire((25500, 20400), (24500, 18500), **C)
v.wire((35400, 7600), (29900, 7600), **C)
v.wire((32600, 6300), (29900, 6300), **C)
for x, y, t in ((13000, 19700, '창고') , (33000, 11500, '입출고 홀'), (34300, 3350, '사무실'), (28700, 14800, '회의실'), (33900, 16500, '통신실')):
    v.text(x, y, t, 3, bold=True)
v.dims('N', [0, 26000, 36000], overall=True)
v.dims('W', [0, 21000])

s.legend(count=True, title='범례 및 수량')
s.table([[t, k, h, f'{a:,.0f}'] for (x, y, _, t), a, k, h in zip(cams, seen, ['불릿 4MP'] * 5, [4.5, 4.5, 4.5, 4.5, 3.5])] + [['C6', '돔 4MP', 2.6, '-']], ['번호', '종류', '높이(m)', '감시(㎡)'], '카메라 목록')
s.notes(['감시 면적은 수평 화각 90°, 거리 15 m에서 벽까지의 평면 계산값이며 진열대에 가리는 부분은 빼지 않았다.', '케이블은 구간마다 90 m 이내로 포설하고 양 끝에 번호표를 붙인다.', '설치 높이와 각도는 시운전 화면을 보며 조정한다.', 'CCTV 안내판을 출입구마다 붙인다.'])

# 2장: 계통도와 랙
q = d.sheet('T-201', '통신 계통도 및 랙 실장도')
t = q.view('통신 계통도', scale='NTS', box=(0, 0, .68, 1))
t.put('net_cloud', 95, 178, tag='500M 회선', tag_at='E')
t.put('net_router', 95, 154)
t.put('net_firewall', 95, 130)
t.put('net_core', 95, 106)
for a, b in ((175.8, 157), (151, 133), (127, 109)):
    t.wire((95, a), (95, b), layer='cable')
cols = [(20, 'net_switch', 'SW-1 24P', '업무용 LAN\n8회선', 'Cat.6'), (70, 'net_poe', 'SW-2 PoE 8P', '무선 AP\n6대', 'Cat.6'),
        (120, 'net_poe', 'SW-3 PoE 8P', 'CCTV\n6대', 'Cat.6'), (170, 'net_nvr', 'NVR 16채널', '', 'SFP+ 10G')]
t.wire((95, 103), (95, 92), layer='cable')
t.wire((20, 92), (170, 92), layer='cable')
for x, sym, name, text, cable in cols:
    t.wire((x, 92), (x, 71), layer='cable', label=cable)
    t.put(sym, x, 68)
    t.text(x, 61.5, name, 2.6, bold=True)
    if text:
        t.wire((x, 59), (x, 44), layer='cable', label=None if x == 20 else 'PoE')
        t.text(x, 35, text, 2.6, 'TC')
t.put('lan', 20, 41)
t.put('ap', 70, 40.5)
t.put('cam_bullet', 120, 41.2)
t.put('net_nas', 170, 41)
t.wire((170, 59), (170, 44), layer='cable')
t.text(170, 35, 'NAS 4베이\n녹화본 백업', 2.6, 'TC')
k = q.view('랙 실장도 (19인치 24U)', scale='NTS', box=(.7, 0, 1, 1))
k.rack(0, 0, [(24, 1, '광 패치패널 FDF', 225), (23, 1, '패치패널 24P', 225), (22, 1, '케이블 정리 패널', 250), (21, 1, '방화벽'), (20, 1, '백본 스위치 L3'), (19, 1, 'SW-1 24P'), (18, 1, 'SW-2 PoE 8P'), (17, 1, 'SW-3 PoE 8P'),
              (16, 1, '케이블 정리 패널', 250), (14, 2, 'NVR 16채널', 230), (11, 2, 'NAS 4베이', 230), (4, 1, '멀티탭 PDU', 250), (3, 3, 'UPS 3 kVA', 205)], u=24, name='RACK-1', width=64, step=6)
q.table([['라우터', '통신사 제공', 1], ['방화벽', '1 Gbps급', 1], ['백본 스위치', 'L3 24P, SFP+ 4', 1], ['액세스 스위치', 'L2 24P', 1], ['PoE 스위치', '8P 120W', 2], ['무선 AP', 'Wi-Fi 6', 6], ['NVR', '16채널', 1], ['NAS', '4베이', 1], ['UPS', '3 kVA', 1]], ['품명', '규격', '수량'], '장비 목록')
q.notes(['IP 대역과 VLAN은 발주처 전산 담당과 정한다.', '랙은 바닥에 고정하고 앞뒤 800 mm 이상 비운다.', 'UPS 용량은 실제 소비전력 측정 후 확정한다.'])
d.save()
