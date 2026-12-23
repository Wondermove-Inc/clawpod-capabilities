"""플라스틱 부품: 보스, 리브, 스냅 후크가 있는 배선함 덮개. 살두께, 보스 살, 후크 휨을 숫자로 확인한다."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sckit import Design, rect

d = Design('배선함 덮개', org='미래하우징', by='윤다은', no='MR-77', out=sys.argv[1] if len(sys.argv) > 1 else 'out')
L, W, H, T = d.param('길이', 110), d.param('폭', 70), d.param('높이', 14), d.param('살두께', 2)
RT = d.param('리브두께', 1.2)                                            # 살두께의 60%: 겉면 수축 자국을 줄인다
HL, HT, HW, CATCH = 12, 1.6, 10, 1.2                                     # 후크 길이, 두께, 폭, 걸림

c = d.part('덮개', 'ABS', no='MR-77-01', color='#f1efe8', process='사출 성형', finish='겉면 무광 부식')
c.box(L, W, H, r=8)
c.shell(T, open='-z')                                                    # 아래가 열린 덮개, 겉면이 위
for x in (-30, 0, 30):                                                   # 가로 리브, 높이 6
    c.box(RT, W - 2*T + .2, 6, at=(x, 0, H - T - 6))
c.box(L - 2*T + .2, RT, 6, at=(0, 0, H - T - 6))                         # 세로 리브
for p in ((-42, 0), (42, 0)):                                            # 나사 보스 Ø6, 구멍 Ø2.5
    c.cyl(6, H - T - 2, at=(*p, 2))
c.hole([(-42, 0), (42, 0)], 2.5, depth=8, face='-z', z=2)
for s in (-1, 1):                                                        # 스냅 후크: 긴 벽 안쪽에 두 개씩
    for x in (-15, 15):
        y = s * (W/2 - T - HT/2 - 1.5)
        c.box(HW, HT, HL + 6, at=(x, y, H - T - HL - 6 + 0))
        c.extrude([(y + s*HT/2, H - T - HL - 6), (y + s*(HT/2 + CATCH), H - T - HL - 3.2), (y + s*HT/2, H - T - HL - 3.2)], HW, on='yz', at=x - HW/2)

# 후크가 걸림만큼 휠 때 뿌리의 변형률(외팔보): e = 1.5 × 두께 × 휨 / 길이²
e = 1.5 * HT * CATCH / (HL + 3) ** 2 * 100
print(f'후크 뿌리 변형률 {e:.1f}% (외팔보 식, 자주 여닫는 ABS는 보통 2~3% 이내로 잡는다. 재료 자료로 확인)')
d.check(wall=1.2)

s = d.drawing(c, section={'x': 15}, views=['bottom', 'front'], notes=['빼기 구배는 겉벽 1°, 리브와 보스 0.5°를 기준으로 금형사와 정한다.', '게이트와 밀핀 자국은 안쪽 면에 둔다.'])
s.drop('2.8', '3.2')                                                     # 후크 치수는 상세도에 모은다
v = s.detail('section A', (15, W/2 - 5, -4), 8, (3, 1))
y, z = W/2 - T - HT - 1.5, H - T - HL - 6                                # 후크 뿌리 쪽 면, 후크 끝
v.dim((15, y, z), (15, y + HT, z), 'h', side='bottom')
v.dim((15, y + HT, z + 2.8), (15, y + HT + CATCH, z + 2.8), 'h', side='top')
v.dim((15, y + HT, z), (15, y + HT, z + 2.8), 'v', side='right')
v.dim((15, y + HT, z), (15, W/2, 0), 'v', side='right')
d.save()
d.export(stl=True)
d.photo('안쪽', turn=30, tilt=28, look='warm', flip=True)
